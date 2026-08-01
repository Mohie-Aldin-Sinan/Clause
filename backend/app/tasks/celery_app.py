from celery import Celery
from app.config import settings

celery_app = Celery(
    "contract_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Worker must use --pool=solo on Windows
)

# Auto-discover tasks in the tasks module
celery_app.autodiscover_tasks(["app.tasks.analysis_tasks", "app.tasks.monitoring_tasks"])
