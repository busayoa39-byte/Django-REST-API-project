from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import ProcessingJob


class ProcessingApiTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(username="alice", password="test-pass-123")
        self.other_user = user_model.objects.create_user(username="bob", password="test-pass-456")
        self.token = Token.objects.create(user=self.user)
        self.other_token = Token.objects.create(user=self.other_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        self.payload = {"email": "sample@example.test", "message": "Synthetic message for local processing."}

    @patch("process_api.views.process_message.apply_async")
    def test_invalid_input_is_rejected_without_queueing(self, enqueue):
        response = self.client.post("/api/process/", {"email": "not-an-email", "message": ""}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(ProcessingJob.objects.count(), 0)
        enqueue.assert_not_called()

    @patch("process_api.views.process_message.apply_async")
    def test_valid_submission_creates_owned_job_and_queues_task(self, enqueue):
        response = self.client.post("/api/process/", self.payload, format="json")

        self.assertEqual(response.status_code, 202)
        task_id = response.data["task_id"]
        job = ProcessingJob.objects.get(celery_task_id=task_id)
        self.assertEqual(job.owner, self.user)
        enqueue.assert_called_once_with(args=[str(job.id)], task_id=str(job.celery_task_id))

    @patch("process_api.views.process_message.apply_async")
    def test_second_user_cannot_read_another_users_task(self, enqueue):
        submit_response = self.client.post("/api/process/", self.payload, format="json")
        task_id = submit_response.data["task_id"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.other_token.key}")
        response = self.client.get(f"/api/status/{task_id}/")

        self.assertEqual(response.status_code, 404)

    def test_both_endpoints_require_authentication(self):
        self.client.credentials()
        self.assertEqual(self.client.post("/api/process/", self.payload, format="json").status_code, 401)
        self.assertEqual(self.client.get("/api/status/00000000-0000-0000-0000-000000000000/").status_code, 401)

