import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from digitwin.db.models.alert import Alert, AlertSeverity, AlertStatus
from digitwin.db.models.org import Project
from digitwin.db.models.sensor import SensorReading, SensorStream, SensorType
from digitwin.db.models.twin import TwinObject
from digitwin.db.session import async_session_factory
from digitwin.services.ai.adapter import get_ai_adapter
from digitwin.services.connection_manager import manager
from digitwin.services.health_score import BANDS, broadcast_score_changes, recompute_project_twin_scores
from digitwin.worker.celery_app import celery_app

logger = logging.getLogger(__name__)

ANOMALY_COOLDOWN = timedelta(minutes=3)


@celery_app.task(name="recompute_health_scores")
def recompute_health_scores() -> None:
    asyncio.run(_recompute_health_scores())


async def _recompute_health_scores() -> None:
    async with async_session_factory() as db:
        projects = (await db.execute(select(Project))).scalars().all()
        for project in projects:
            twin_ids = [
                row[0]
                for row in (
                    await db.execute(select(TwinObject.id).where(TwinObject.project_id == project.id))
                ).all()
            ]
            if not twin_ids:
                continue
            changed = await recompute_project_twin_scores(db, twin_ids)
            if changed:
                await broadcast_score_changes(project.id, db, changed)


@celery_app.task(name="sweep_anomalies")
def sweep_anomalies() -> None:
    asyncio.run(_sweep_anomalies())


async def _sweep_anomalies() -> None:
    """Simple threshold rule engine: for each sensor stream with a defined
    danger band, look at the latest reading in the last 90s; if it's past
    the danger threshold and there's no recent open alert for the same
    object+category, create one and ask the AI adapter to explain it.
    """
    since = datetime.now(timezone.utc) - timedelta(seconds=90)
    async with async_session_factory() as db:
        rows = (
            await db.execute(
                select(SensorStream, SensorReading)
                .join(SensorReading, SensorReading.stream_id == SensorStream.id)
                .where(SensorReading.ts >= since, SensorStream.sensor_type.in_(list(BANDS.keys())))
            )
        ).all()

        latest_by_stream: dict = {}
        for stream, reading in rows:
            existing = latest_by_stream.get(stream.id)
            if existing is None or reading.ts > existing[1].ts:
                latest_by_stream[stream.id] = (stream, reading)

        if not latest_by_stream:
            return

        ai = get_ai_adapter()

        for stream, reading in latest_by_stream.values():
            nominal, danger = BANDS[stream.sensor_type]
            is_anomalous = (
                reading.value <= danger if stream.sensor_type == SensorType.battery else reading.value >= danger
            )
            if not is_anomalous:
                continue

            recent = (
                await db.execute(
                    select(Alert).where(
                        Alert.twin_object_id == stream.twin_object_id,
                        Alert.category == stream.sensor_type.value,
                        Alert.status != AlertStatus.resolved,
                        Alert.created_at >= datetime.now(timezone.utc) - ANOMALY_COOLDOWN,
                    )
                )
            ).scalars().first()
            if recent is not None:
                continue

            twin_object = await db.get(TwinObject, stream.twin_object_id)
            if twin_object is None:
                continue

            readings_summary = (
                f"{stream.sensor_type.value}={reading.value:.1f}{stream.unit} (danger threshold {danger})"
            )
            severity = AlertSeverity.warning if stream.sensor_type == SensorType.battery else AlertSeverity.critical
            alert = Alert(
                project_id=twin_object.project_id,
                twin_object_id=twin_object.id,
                severity=severity,
                category=stream.sensor_type.value,
                title=f"{stream.sensor_type.value.replace('_', ' ').title()} anomaly on {twin_object.name}",
                description=readings_summary,
            )
            db.add(alert)
            await db.flush()

            alert.ai_explanation = await ai.explain_alert(alert, twin_object, readings_summary)
            await db.commit()

            await manager.publish(
                str(twin_object.project_id),
                {
                    "type": "alert",
                    "alert": {
                        "id": str(alert.id),
                        "twin_object_id": str(twin_object.id),
                        "severity": alert.severity.value,
                        "category": alert.category,
                        "title": alert.title,
                        "description": alert.description,
                        "ai_explanation": alert.ai_explanation,
                    },
                },
            )


@celery_app.task(name="generate_daily_report")
def generate_daily_report() -> str:
    """STUB. Real plan: aggregate the day's alerts and health trends per
    project, render a PDF via the exports pipeline (routers/exports.py),
    and store it in S3/MinIO for download from the dashboard. Registered
    and scheduled today so the wiring is real; body is a placeholder.
    """
    logger.info("generate_daily_report stub invoked — PDF generation not yet implemented")
    return "not_implemented"
