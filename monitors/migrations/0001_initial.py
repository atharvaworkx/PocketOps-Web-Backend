from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("api_collections", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Monitor",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150)),
                ("access_token", models.TextField(blank=True, default="", help_text="Bearer token injected into every request in this collection.")),
                ("check_interval_minutes", models.PositiveIntegerField(default=30)),
                ("is_active", models.BooleanField(default=True)),
                ("last_checked_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("collection", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="monitor", to="api_collections.collection")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="monitors", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="MonitorCheckRun",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
                ("total_requests", models.IntegerField(default=0)),
                ("passed", models.IntegerField(default=0)),
                ("failed", models.IntegerField(default=0)),
                ("monitor", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="check_runs", to="monitors.monitor")),
            ],
            options={"ordering": ["-started_at"]},
        ),
        migrations.CreateModel(
            name="MonitorResult",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("request_name", models.CharField(max_length=200)),
                ("method", models.CharField(max_length=10)),
                ("url", models.TextField()),
                ("status_code", models.IntegerField(blank=True, null=True)),
                ("is_up", models.BooleanField(default=True)),
                ("failure_reason", models.CharField(
                    choices=[
                        ("ok", "OK"),
                        ("timeout", "Request timed out — server too slow or unresponsive"),
                        ("connection_error", "Connection failed — host unreachable or DNS error"),
                        ("http_4xx", "Client error — bad request, auth failure, or resource not found"),
                        ("http_5xx", "Server error — backend crashed or threw an unhandled exception"),
                        ("http_3xx_loop", "Redirect loop or too many redirects"),
                        ("ssl_error", "SSL / TLS certificate error"),
                        ("unknown", "Unknown error"),
                    ],
                    default="ok",
                    max_length=30,
                )),
                ("failure_detail", models.TextField(blank=True, default="", help_text="Raw error message or extra context.")),
                ("execution_time_ms", models.IntegerField(default=0)),
                ("checked_at", models.DateTimeField(auto_now_add=True)),
                ("check_run", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="results", to="monitors.monitorcheckrun")),
            ],
            options={"ordering": ["-checked_at"]},
        ),
    ]
