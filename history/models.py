from django.contrib.auth.models import User
from django.db import models

from workspaces.models import Workspace


class RequestHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="request_history")
    workspace = models.ForeignKey(
        Workspace, on_delete=models.CASCADE, related_name="request_history"
    )
    method = models.CharField(max_length=10)
    url = models.TextField()
    resolved_url = models.TextField(blank=True, default="")
    status_code = models.IntegerField(null=True, blank=True)
    status_text = models.CharField(max_length=100, blank=True, default="")
    execution_time_ms = models.IntegerField(default=0)
    response_size_bytes = models.IntegerField(default=0)
    query_params = models.JSONField(default=list, blank=True)
    headers = models.JSONField(default=list, blank=True)
    auth_type = models.CharField(max_length=30, default="none")
    body_type = models.CharField(max_length=30, default="none")
    body_content = models.TextField(blank=True, default="")
    response_headers = models.JSONField(default=dict, blank=True)
    response_body = models.TextField(blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Request histories"

    def __str__(self):
        return f"{self.method} {self.url} ({self.status_code or 'ERR'})"
