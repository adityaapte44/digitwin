"""Deterministic health/risk scoring — no ML, just interpretable thresholds
over the most recent readings per sensor stream. Runs on a schedule via the
`recompute_health_scores` Celery task (see worker/tasks.py).
"""
import statistics
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from digitwin.db.models.sensor import SensorReading, SensorStream, SensorType
from digitwin.db.models.twin import TwinObject
from digitwin.services.connection_manager import manager

LOOKBACK = timedelta(minutes=2)

# (nominal, danger) bands per sensor type — health degrades linearly past nominal, hits 0 at danger.
BANDS: dict[SensorType, tuple[float, float]] = {
    SensorType.battery: (25.0, 8.0),  # percent; low battery is bad, inverted below
    SensorType.motor_current: (6.0, 15.0),  # amps
    SensorType.temperature: (55.0, 85.0),  # celsius
}


def _score_battery(values: list[float]) -> float:
    latest = values[-1]
    nominal, danger = BANDS[SensorType.battery]
    if latest >= nominal:
        return 100.0
    return max(0.0, 100.0 * (latest - danger) / (nominal - danger))


def _score_upper_band(values: list[float], sensor_type: SensorType) -> float:
    nominal, danger = BANDS[sensor_type]
    latest = values[-1]
    if latest <= nominal:
        return 100.0
    return max(0.0, 100.0 * (danger - latest) / (danger - nominal))


def compute_health_and_risk(readings_by_type: dict[SensorType, list[float]]) -> tuple[float, float]:
    scores = []
    if SensorType.battery in readings_by_type and readings_by_type[SensorType.battery]:
        scores.append(_score_battery(readings_by_type[SensorType.battery]))
    if SensorType.motor_current in readings_by_type and readings_by_type[SensorType.motor_current]:
        scores.append(_score_upper_band(readings_by_type[SensorType.motor_current], SensorType.motor_current))
    if SensorType.temperature in readings_by_type and readings_by_type[SensorType.temperature]:
        scores.append(_score_upper_band(readings_by_type[SensorType.temperature], SensorType.temperature))

    if not scores:
        return 100.0, 0.0

    health = round(statistics.mean(scores), 1)
    volatility_penalty = 0.0
    for values in readings_by_type.values():
        if len(values) >= 3:
            volatility_penalty += min(10.0, statistics.pstdev(values))
    risk = round(max(0.0, min(100.0, (100.0 - health) + volatility_penalty)), 1)
    return health, risk


async def recompute_project_twin_scores(db: AsyncSession, twin_object_ids: list[uuid.UUID]) -> list[uuid.UUID]:
    """Recomputes health/risk for the given twin objects, updates rows, and
    returns the ids whose score changed enough to be worth broadcasting.
    """
    since = datetime.now(timezone.utc) - LOOKBACK
    changed: list[uuid.UUID] = []

    for twin_object_id in twin_object_ids:
        obj = await db.get(TwinObject, twin_object_id)
        if obj is None:
            continue

        result = await db.execute(
            select(SensorStream.sensor_type, SensorReading.value)
            .join(SensorReading, SensorReading.stream_id == SensorStream.id)
            .where(SensorStream.twin_object_id == twin_object_id, SensorReading.ts >= since)
            .order_by(SensorReading.ts)
        )
        readings_by_type: dict[SensorType, list[float]] = {}
        for sensor_type, value in result.all():
            readings_by_type.setdefault(sensor_type, []).append(value)

        health, risk = compute_health_and_risk(readings_by_type)
        if abs(health - obj.health_score) > 0.5 or abs(risk - obj.risk_score) > 0.5:
            obj.health_score = health
            obj.risk_score = risk
            changed.append(twin_object_id)

    await db.commit()
    return changed


async def broadcast_score_changes(project_id: uuid.UUID, db: AsyncSession, changed_ids: list[uuid.UUID]) -> None:
    for twin_object_id in changed_ids:
        obj = await db.get(TwinObject, twin_object_id)
        if obj is None:
            continue
        await manager.publish(
            str(project_id),
            {
                "type": "health_update",
                "twin_object_id": str(twin_object_id),
                "health_score": obj.health_score,
                "risk_score": obj.risk_score,
            },
        )
