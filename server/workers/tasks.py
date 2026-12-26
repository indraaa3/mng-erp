from celery import Celery

from server.core.config import settings

celery_app = Celery(
    "mng_erp",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    timezone="Asia/Jakarta",
    enable_utc=False,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    beat_schedule={
        "nightly-backup-check": {
            "task": "server.workers.tasks.scheduled_backup_check",
            "schedule": 86400.0,
        }
    },
)


@celery_app.task(name="server.workers.tasks.scheduled_backup_check")
def scheduled_backup_check() -> dict[str, str]:
    return {"status": "ok", "task": "scheduled_backup_check"}


@celery_app.task(name="server.workers.tasks.generate_report_export")
def generate_report_export(report_code: str, company_id: str) -> dict[str, str]:
    return {"status": "queued", "report_code": report_code, "company_id": company_id}
