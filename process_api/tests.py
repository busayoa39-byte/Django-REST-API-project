from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import ProcessingJob


@override_settings(ALLOWED_PROCESS_EMAILS={"busayoa39@gmail.com"})
class ProcessingApiTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="alice",
            password="test-pass-123",
        )
        self.other_user = user_model.objects.create_user(
            username="bob",
            password="test-pass-456",
        )
        self.token = Token.objects.create(user=self.user)
        self.other_token = Token.objects.create(user=self.other_user)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {self.token.key}"
        )
        self.payload = {
            "email": "busayoa39@gmail.com",
            "message": "Synthetic message for local processing.",
        }

    @patch("process_api.views.process_message.apply_async")
    def test_invalid_input_is_rejected_without_queueing(self, enqueue):
        response = self.client.post(
            "/api/process/",
            {"email": "not-an-email", "message": ""},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(ProcessingJob.objects.count(), 0)
        enqueue.assert_not_called()

    @patch("process_api.views.process_message.apply_async")
    def test_valid_submission_queues_task_for_owner(self, enqueue):
        response = self.client.post(
            "/api/process/",
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 202)
        job = ProcessingJob.objects.get(
            celery_task_id=response.data["task_id"]
        )
        self.assertEqual(job.owner, self.user)
        self.assertEqual(job.job_title, "abj dev environment")
        enqueue.assert_called_once_with(
            args=[str(job.id)],
            task_id=str(job.celery_task_id),
        )

    @patch("process_api.views.process_message.apply_async")
    def test_owner_can_check_task_status(self, enqueue):
        submitted = self.client.post(
            "/api/process/",
            self.payload,
            format="json",
        )
        task_id = submitted.data["task_id"]

        response = self.client.get(f"/api/status/{task_id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["task_id"], task_id)

    @patch("process_api.views.process_message.apply_async")
    def test_second_user_cannot_access_another_users_task(self, enqueue):
        submitted = self.client.post(
            "/api/process/",
            self.payload,
            format="json",
        )
        task_id = submitted.data["task_id"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {self.other_token.key}"
        )
        response = self.client.get(f"/api/status/{task_id}/")

        self.assertEqual(response.status_code, 404)

    def test_both_endpoints_require_authentication(self):
        self.client.credentials()

        post_response = self.client.post(
            "/api/process/",
            self.payload,
            format="json",
        )
        get_response = self.client.get(
            "/api/status/00000000-0000-0000-0000-000000000000/"
        )

        self.assertEqual(post_response.status_code, 401)
        self.assertEqual(get_response.status_code, 401)
