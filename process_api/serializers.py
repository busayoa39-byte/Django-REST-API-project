from django.conf import settings
from rest_framework import serializers

from .models import ProcessingJob


class ProcessRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    job_title = serializers.CharField(
        max_length=120,
        required=False,
        default="abj dev environment",
    )
    message = serializers.CharField(
        max_length=2000,
        allow_blank=False,
        trim_whitespace=True,
    )

    def validate_email(self, value):
        allowed = {
            email.strip().lower()
            for email in settings.ALLOWED_PROCESS_EMAILS
        }
        email = value.strip().lower()
        if email not in allowed:
            raise serializers.ValidationError(
                "This email address is not allowed to submit jobs."
            )
        return email


class ProcessingJobSerializer(serializers.ModelSerializer):
    task_id = serializers.UUIDField(source="celery_task_id", read_only=True)

    class Meta:
        model = ProcessingJob
        fields = (
            "task_id",
            "job_title",
            "status",
            "result",
            "error",
            "created_at",
            "updated_at",
        )
