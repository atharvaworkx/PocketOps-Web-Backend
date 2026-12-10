from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class BugReport(models.Model):
    CATEGORY_CHOICES = [
        ("API_REQUEST", "API Request"),
        ("RESPONSE", "Response"),
        ("AUTHENTICATION", "Authentication"),
        ("COLLECTION", "Collection"),
        ("ENVIRONMENT", "Environment"),
        ("UI", "UI"),
        ("OTHER", "Other"),
    ]

    PRIORITY_CHOICES = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
        ("CRITICAL", "Critical"),
    ]

    STATUS_CHOICES = [
        ("OPEN", "Open"),
        ("IN_PROGRESS", "In Progress"),
        ("RESOLVED", "Resolved"),
        ("CLOSED", "Closed"),
    ]

    ticket_id = models.CharField(max_length=25, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bug_reports")
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="OTHER")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="MEDIUM")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="OPEN")
    screenshot = models.FileField(upload_to="bug_screenshots/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.ticket_id:
            year = timezone.now().year
            prefix = f"PO-{year}-"
            last_bug = (
                BugReport.objects.filter(ticket_id__startswith=prefix)
                .order_by("-ticket_id")
                .first()
            )
            if last_bug:
                try:
                    last_num = int(last_bug.ticket_id.split("-")[-1])
                except ValueError:
                    last_num = 0
            else:
                last_num = 0
            self.ticket_id = f"{prefix}{last_num + 1:05d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ticket_id}: {self.title}"
