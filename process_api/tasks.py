import time

from celery import shared_task
from django.utils import timezone

from .models import ProcessingJob


@shared_task(bind=True, name="process_api.process_message")
def process_message(self, job_id):
    try:
        job = ProcessingJob.objects.get(pk=job_id)
        job.status = ProcessingJob.Status.STARTED
        job.save(update_fields=["status", "updated_at"])

        # Simulate local work; no email is sent.
        time.sleep(2)
        result = {
            "message_length": len(job.message),
            "email_domain": job.email.rsplit("@", 1)[-1],
            "job_title": job.job_title,
            "summary": f"Processed sample message ({len(job.message)} characters).",
        }

        job.status = ProcessingJob.Status.SUCCESS
        job.result = result
        job.save(update_fields=["status", "result", "updated_at"])
        return result
    except Exception as exc:
        ProcessingJob.objects.filter(pk=job_id).update(
            status=ProcessingJob.Status.FAILURE,
            error=str(exc)[:500],
            updated_at=timezone.now(),
        )
        raise
