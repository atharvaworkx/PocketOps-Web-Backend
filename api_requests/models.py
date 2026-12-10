from django.contrib.auth.models import User
from django.db import models

from api_collections.models import Collection


class ApiRequest(models.Model):
    METHOD_CHOICES = [
        ("GET", "GET"),
        ("POST", "POST"),
        ("PUT", "PUT"),
        ("PATCH", "PATCH"),
        ("DELETE", "DELETE"),
    ]

    AUTH_CHOICES = [
        ("none", "No Authentication"),
        ("api_key", "API Key"),
        ("bearer", "Bearer Token"),
    ]

    BODY_CHOICES = [
        ("none", "None"),
        ("json", "JSON"),
        ("form_data", "Form Data"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="api_requests")
    collection = models.ForeignKey(
        Collection, on_delete=models.CASCADE, related_name="requests"
    )
    name = models.CharField(max_length=150, default="Untitled Request")
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default="GET")
    url = models.TextField(blank=True, default="")
    query_params = models.JSONField(default=list, blank=True)
    headers = models.JSONField(default=list, blank=True)
    auth_type = models.CharField(max_length=20, choices=AUTH_CHOICES, default="none")
    auth_config = models.JSONField(default=dict, blank=True)
    body_type = models.CharField(max_length=20, choices=BODY_CHOICES, default="none")
    body_content = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.method} {self.name}"
