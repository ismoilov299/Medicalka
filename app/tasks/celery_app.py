"""Celery application and Beat schedule.

Redis is used as both broker and result backend. The Beat schedule runs the unverified-user
cleanup periodically (§1.11). ``include`` ensures the worker imports the task module on boot.
"""

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "mini_social",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.cleanup"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
)

celery_app.conf.beat_schedule = {
    "cleanup-unverified-users": {
        "task": "app.tasks.cleanup.cleanup_unverified_users",
        "schedule": crontab(minute=0),  # run at the top of every hour
    }
}
