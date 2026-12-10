from django.contrib.auth.models import User
from django.db import models

from workspaces.models import Workspace


class Collection(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="collections")
    workspace = models.ForeignKey(
        Workspace, on_delete=models.CASCADE, related_name="collections"
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "created_at"]

    def __str__(self):
        return f"{self.name} ({self.workspace.name})"
