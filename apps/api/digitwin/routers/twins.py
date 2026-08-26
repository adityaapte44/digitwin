import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.session import get_db
from digitwin.schemas.sensor import SensorStreamRead
from digitwin.schemas.twin import TimelinePoint, TwinObjectRead, TwinObjectUpdate
from digitwin.services import twin_service

router = APIRouter(prefix="/api/v1/twins", tags=["twins"])


@router.get("/{twin_id}", response_model=TwinObjectRead)
async def get_twin(twin_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> TwinObjectRead:
    return await twin_service.get_twin_object(db, twin_id)


@router.get("/{twin_id}/streams", response_model=list[SensorStreamRead])
async def list_streams(twin_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> list[SensorStreamRead]:
    return await twin_service.list_sensor_streams(db, twin_id)


@router.patch("/{twin_id}", response_model=TwinObjectRead)
async def update_twin(
    twin_id: uuid.UUID, payload: TwinObjectUpdate, db: AsyncSession = Depends(get_db)
) -> TwinObjectRead:
    return await twin_service.update_twin_object(db, twin_id, payload)


@router.get("/{twin_id}/timeline", response_model=list[TimelinePoint])
async def get_timeline(
    twin_id: uuid.UUID,
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[TimelinePoint]:
    end = end or datetime.now(timezone.utc)
    start = start or end - timedelta(hours=1)
    points = await twin_service.get_pose_timeline(db, twin_id, start, end)
    return [TimelinePoint(ts=p["ts"], pose=p["pose"]) for p in points]
