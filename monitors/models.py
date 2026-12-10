from django.contrib.auth.models import User
from django.db import models

from api_collections.models import Collection


class Notification(models.Model):
    """
    Created automatically by the monitor checker whenever a request fails.
    Frontend polls GET /api/monitors/notifications/ to populate the bell icon.
    """

    LEVEL_CHOICES = [
        ("error",   "Error"),
        ("warning", "Warning"),
        ("info",    "Info"),
    ]

    user      = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title     = models.CharField(max_length=200)
    message   = models.TextField()
    level     = models.CharField(max_length=20, choices=LEVEL_CHOICES, default="error")
    is_read   = models.BooleanField(default=False)
    # Back-links so frontend can navigate to the monitor/run
    monitor   = models.ForeignKey(
        "Monitor", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="notifications"
    )
    check_run = models.ForeignKey(
        "MonitorCheckRun", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="notifications"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.level.upper()}] {self.title}"


class Monitor(models.Model):
    """
    One monitor watches an entire Collection.
    Every request inside that collection is pinged on each check cycle.
    access_token is sent as  Authorization: Bearer <token>  on every request
    that has auth_type == 'bearer', or stored here for the collection-level
    health ping even if individual requests have no auth.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="monitors")
    collection = models.OneToOneField(
        Collection, on_delete=models.CASCADE, related_name="monitor"
    )
    name = models.CharField(max_length=150)
    access_token = models.TextField(
        blank=True,
        default="",
        help_text="Bearer token injected into every request in this collection.",
    )
    check_interval_minutes = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"Monitor: {self.name}"


class MonitorCheckRun(models.Model):
    """One full sweep of all requests in a monitor's collection."""

    monitor = models.ForeignKey(
        Monitor, on_delete=models.CASCADE, related_name="check_runs"
    )
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    total_requests = models.IntegerField(default=0)
    passed = models.IntegerField(default=0)
    failed = models.IntegerField(default=0)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"Run #{self.pk} for {self.monitor.name} ({self.started_at:%Y-%m-%d %H:%M})"


class MonitorResult(models.Model):
    """
    Result of one individual API request inside a check run.
    failure_reason holds a human-readable explanation when is_up=False.
    """

    FAILURE_REASONS = [
        ("ok",               "OK"),
        ("timeout",          "Request timed out — server too slow or unresponsive"),
        ("connection_error", "Connection failed — host unreachable or DNS error"),
        ("http_4xx",         "Client error — bad request, auth failure, or resource not found"),
        ("http_5xx",         "Server error — backend crashed or threw an unhandled exception"),
        ("http_3xx_loop",    "Redirect loop or too many redirects"),
        ("ssl_error",        "SSL / TLS certificate error"),
        ("unknown",          "Unknown error"),
    ]

    check_run = models.ForeignKey(
        MonitorCheckRun, on_delete=models.CASCADE, related_name="results"
    )
    request_name = models.CharField(max_length=200)
    method = models.CharField(max_length=10)
    url = models.TextField()
    status_code = models.IntegerField(null=True, blank=True)
    is_up = models.BooleanField(default=True)
    failure_reason = models.CharField(
        max_length=30, choices=FAILURE_REASONS, default="ok"
    )
    failure_detail = models.TextField(
        blank=True, default="", help_text="Raw error message or extra context."
    )
    execution_time_ms = models.IntegerField(default=0)
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-checked_at"]

    def __str__(self):
        flag = "✓" if self.is_up else "✗"
        return f"{flag} {self.method} {self.url} ({self.status_code or 'ERR'})"
