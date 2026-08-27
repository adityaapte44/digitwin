import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.models.org import Organization, Project
from digitwin.db.models.sensor import SensorReading, SensorStream, SensorType
from digitwin.db.models.twin import TwinObject
from digitwin.schemas.sensor import IngestBatch
from digitwin.schemas.twin import TwinObjectCreate, TwinObjectUpdate
from digitwin.services.connection_manager import manager


async def list_projects(db: AsyncSession) -> list[Project]:
    result = await db.execute(select(Project))
    return list(result.scalars().all())


async def get_project(db: AsyncSession, project_id: uuid.UUID) -> Project:
    project = await db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


async def list_twin_objects(db: AsyncSession, project_id: uuid.UUID) -> list[TwinObject]:
    result = await db.execute(select(TwinObject).where(TwinObject.project_id == project_id))
    return list(result.scalars().all())


async def get_twin_object(db: AsyncSession, twin_object_id: uuid.UUID) -> TwinObject:
    obj = await db.get(TwinObject, twin_object_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Twin object not found")
    return obj


async def create_twin_object(db: AsyncSession, project_id: uuid.UUID, payload: TwinObjectCreate) -> TwinObject:
    await get_project(db, project_id)
    obj = TwinObject(
        project_id=project_id,
        type=payload.type,
        name=payload.name,
        pose=payload.pose.model_dump(),
        state=payload.state,
    )
    db.add(obj)
    await db.flush()
    from digitwin.db.models.kg import KnowledgeGraphNode

    db.add(KnowledgeGraphNode(twin_object_id=obj.id, node_type=payload.type.value))
    await db.commit()
    await db.refresh(obj)
    return obj


async def update_twin_object(db: AsyncSession, twin_object_id: uuid.UUID, payload: TwinObjectUpdate) -> TwinObject:
    obj = await get_twin_object(db, twin_object_id)
    data = payload.model_dump(exclude_unset=True)
    if "pose" in data and data["pose"] is not None:
        obj.pose = data["pose"]
    for field in ("name", "state", "health_score", "risk_score"):
        if field in data and data[field] is not None:
            setattr(obj, field, data[field])
    await db.commit()
    await db.refresh(obj)
    return obj


async def ingest_readings(db: AsyncSession, batch: IngestBatch) -> int:
    """Validates each reading's stream exists, persists it, updates the
    parent twin object's cached pose when the reading came from an encoder
    stream (odometry), and publishes a live event for connected dashboards.
    This is the function an MQTT subscriber would call directly later —
    HTTP POST from the simulator is just today's transport.
    """
    written = 0
    touched_objects: dict[uuid.UUID, dict] = {}
    sensor_events: list[dict] = []

    for reading in batch.readings:
        stream = await db.get(SensorStream, reading.stream_id)
        if stream is None:
            raise HTTPException(status_code=404, detail=f"Unknown sensor stream {reading.stream_id}")

        ts = reading.ts or datetime.now(timezone.utc)
        db.add(
            SensorReading(
                stream_id=reading.stream_id,
                ts=ts,
                value=reading.value,
                value_json=reading.value_json,
            )
        )
        written += 1

        if stream.sensor_type == SensorType.encoder and reading.value_json:
            touched_objects[stream.twin_object_id] = reading.value_json
        else:
            sensor_events.append(
                {
                    "twin_object_id": str(stream.twin_object_id),
                    "sensor_type": stream.sensor_type.value,
                    "value": reading.value,
                }
            )

    for twin_object_id, pose in touched_objects.items():
        obj = await db.get(TwinObject, twin_object_id)
        if obj is not None:
            obj.pose = pose

    await db.commit()

    for twin_object_id, pose in touched_objects.items():
        await manager.publish(
            str(batch.project_id),
            {"type": "pose_update", "twin_object_id": str(twin_object_id), "pose": pose},
        )

    if sensor_events:
        await manager.publish(str(batch.project_id), {"type": "sensor_update", "readings": sensor_events})

    return written


async def list_sensor_streams(db: AsyncSession, twin_object_id: uuid.UUID) -> list[SensorStream]:
    result = await db.execute(select(SensorStream).where(SensorStream.twin_object_id == twin_object_id))
    return list(result.scalars().all())


async def get_readings_summary(db: AsyncSession, twin_object_id: uuid.UUID, window: timedelta = timedelta(minutes=2)) -> str:
    """Latest value per sensor type for a twin object, as a short string
    (e.g. "battery=42.1%, motor_current=8.3A"), for feeding into AI prompts.
    Shared by the /ai/* routes and the agent graph's sensor/prediction
    nodes so both reason over identically-derived context.
    """
    since = datetime.now(timezone.utc) - window
    result = await db.execute(
        select(SensorStream.sensor_type, SensorStream.unit, SensorReading.value)
        .join(SensorReading, SensorReading.stream_id == SensorStream.id)
        .where(SensorStream.twin_object_id == twin_object_id, SensorReading.ts >= since)
        .order_by(SensorReading.ts.desc())
    )
    seen: dict[str, str] = {}
    for sensor_type, unit, value in result.all():
        key = sensor_type.value
        if key not in seen:
            seen[key] = f"{key}={value:.1f}{unit}"
    return ", ".join(seen.values()) or "no recent readings"


async def get_latest_reading(db: AsyncSession, twin_object_id: uuid.UUID, sensor_type: SensorType) -> SensorReading | None:
    result = await db.execute(
        select(SensorReading)
        .join(SensorStream, SensorStream.id == SensorReading.stream_id)
        .where(SensorStream.twin_object_id == twin_object_id, SensorStream.sensor_type == sensor_type)
        .order_by(SensorReading.ts.desc())
        .limit(1)
    )
    return result.scalars().first()


async def get_pose_timeline(
    db: AsyncSession, twin_object_id: uuid.UUID, start: datetime, end: datetime
) -> list[dict]:
    result = await db.execute(
        select(SensorReading.ts, SensorReading.value_json)
        .join(SensorStream, SensorStream.id == SensorReading.stream_id)
        .where(
            SensorStream.twin_object_id == twin_object_id,
            SensorStream.sensor_type == SensorType.encoder,
            SensorReading.ts >= start,
            SensorReading.ts <= end,
        )
        .order_by(SensorReading.ts)
    )
    return [{"ts": ts, "pose": pose} for ts, pose in result.all() if pose]
