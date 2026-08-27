import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from digitwin.config import get_settings
from digitwin.db.models.alert import Alert, AlertSeverity, AlertStatus
from digitwin.db.models.org import Project
from digitwin.db.models.sensor import SensorReading, SensorStream, SensorType
from digitwin.db.models.twin import TwinObject
from digitwin.services.ai.adapter import get_ai_adapter
from digitwin.services.connection_manager import manager
from digitwin.services.exports.pdf import generate_report_pdf
from digitwin.services.exports.storage import upload_bytes
from digitwin.services.health_score import BANDS, broadcast_score_changes, recompute_project_twin_scores
from digitwin.worker.celery_app import celery_app

logger = logging.getLogger(__name__)

ANOMALY_COOLDOWN = timedelta(minutes=3)


@asynccontextmanager
async def task_scope():
    """Each Celery task body runs via `asyncio.run(...)`, which spins up a
    brand-new event loop per invocation. The app-wide `engine` and the
    ConnectionManager singleton's redis client (db/session.py,
    connection_manager.py) are created once and cache connections bound to
    whichever loop first touched them — correct for the FastAPI app (one
    process, one loop, forever), but reusing that pool/client from a
    task's own fresh loop crashes with "attached to a different loop" on
    that task type's second-or-later run in a given forked Celery worker
    process. So: a short-lived engine + a reset redis client, scoped to
    exactly one task invocation, disposed/closed when it's done.
    """
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    manager._redis = None
    try:
        async with session_factory() as session:
            yield session
    finally:
        await engine.dispose()
        if manager._redis is not None:
            await manager._redis.aclose()
            manager._redis = None


@celery_app.task(name="recompute_health_scores")
def recompute_health_scores() -> None:
    asyncio.run(_recompute_health_scores())


async def _recompute_health_scores() -> None:
    async with task_scope() as db:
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
    async with task_scope() as db:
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
    return asyncio.run(_generate_daily_report())


async def _generate_daily_report() -> str:
    """Aggregates the day's alerts and twin health per project, renders a
    PDF, and stores it in S3/MinIO — the same real pipeline
    routers/exports.py's /report endpoint uses (services/exports/), just
    run on a schedule for every project rather than on demand. boto3 is
    sync; called directly rather than via run_in_threadpool since this
    task isn't competing with concurrent request handling the way the
    FastAPI endpoint is.
    """
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    generated = 0
    async with task_scope() as db:
        projects = (await db.execute(select(Project))).scalars().all()
        for project in projects:
            twins = (
                await db.execute(select(TwinObject).where(TwinObject.project_id == project.id))
            ).scalars().all()
            alerts = (
                await db.execute(
                    select(Alert)
                    .where(Alert.project_id == project.id, Alert.created_at >= since)
                    .order_by(Alert.created_at.desc())
                )
            ).scalars().all()

            pdf_bytes = generate_report_pdf(project, list(twins), list(alerts))
            key = f"reports/{project.id}/daily-{datetime.now(timezone.utc).date()}.pdf"
            download_url = upload_bytes(key, pdf_bytes, "application/pdf")
            logger.info("Generated daily report for project %s -> %s", project.id, download_url)
            generated += 1

    return f"generated {generated} report(s)"
