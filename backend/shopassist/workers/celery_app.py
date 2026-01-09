from __future__ import annotations

from celery import Celery

from shopassist.core.settings import settings


celery_app = Celery(
    "shopassist",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "shopassist.workers.tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

