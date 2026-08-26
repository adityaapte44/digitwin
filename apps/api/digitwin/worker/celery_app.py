from celery import Celery
from celery.schedules import schedule

from digitwin.config import get_settings

settings = get_settings()

celery_app = Celery(
    "digitwin",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["digitwin.worker.tasks"],
)

celery_app.conf.beat_schedule = {
    "recompute-health-scores": {
        "task": "recompute_health_scores",
        "schedule": schedule(run_every=10.0),
    },
    "sweep-anomalies": {
        "task": "sweep_anomalies",
        "schedule": schedule(run_every=15.0),
    },
    "generate-daily-report": {
        "task": "generate_daily_report",
        "schedule": schedule(run_every=86400.0),
    },
}
celery_app.conf.timezone = "UTC"
