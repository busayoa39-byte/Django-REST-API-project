from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ProcessingJob
from .serializers import ProcessRequestSerializer, ProcessingJobSerializer
from .tasks import process_message


class ProcessView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ProcessRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        job = ProcessingJob.objects.create(
            owner=request.user,
            **serializer.validated_data,
        )

        try:
            process_message.apply_async(
                args=[str(job.id)],
                task_id=str(job.celery_task_id),
            )
        except Exception:
            job.status = ProcessingJob.Status.FAILURE
            job.error = "Could not enqueue task. Check Redis and the Celery worker."
            job.save(update_fields=["status", "error", "updated_at"])
            return Response(
                {"detail": job.error, "task_id": str(job.celery_task_id)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {"task_id": str(job.celery_task_id), "status": job.status},
            status=status.HTTP_202_ACCEPTED,
        )


class ProcessingStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, task_id):
        try:
            job = ProcessingJob.objects.get(
                celery_task_id=task_id,
                owner=request.user,
            )
        except (ProcessingJob.DoesNotExist, ValueError):
            raise NotFound("Task not found.")

        return Response(ProcessingJobSerializer(job).data)
