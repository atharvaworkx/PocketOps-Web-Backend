from django.contrib.auth.models import User
from django.db import models

from workspaces.models import Workspace


class Environment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="environments")
    workspace = models.ForeignKey(
        Workspace, on_delete=models.CASCADE, related_name="environments"
    )
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "created_at"]

    def __str__(self):
        return f"{self.name} ({self.workspace.name})"


class EnvironmentVariable(models.Model):
    environment = models.ForeignKey(
        Environment, on_delete=models.CASCADE, related_name="variables"
    )
    key = models.CharField(max_length=150)
    value = models.TextField(blank=True, default="")
    enabled = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.key}={self.value}"
