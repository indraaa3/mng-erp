import subprocess
from pathlib import Path

from celery import Celery
from celery.schedules import crontab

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
        "nightly-encrypted-pg-backup": {
            "task": "server.workers.tasks.run_encrypted_backup",
            "schedule": crontab(hour=2, minute=0),
        }
    },
)


@celery_app.task(name="server.workers.tasks.run_encrypted_backup")
def run_encrypted_backup() -> dict[str, str]:
    script = Path("/app/scripts/backup_pg.sh")
    if not script.exists():
        return {"status": "skipped", "reason": "backup_pg.sh not found"}
    proc = subprocess.run(["/bin/bash", str(script)], capture_output=True, text=True, check=True)
    return {"status": "ok", "output": proc.stdout.strip()}


@celery_app.task(name="server.workers.tasks.generate_report_export")
def generate_report_export(report_code: str, company_id: str) -> dict[str, str]:
    return {"status": "queued", "report_code": report_code, "company_id": company_id}
