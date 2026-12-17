from django.urls import path

from .views import ProcessView, ProcessingStatusView

urlpatterns = [
    path("process/", ProcessView.as_view(), name="process"),
    path(
        "status/<uuid:task_id>/",
        ProcessingStatusView.as_view(),
        name="process-status",
    ),
]
