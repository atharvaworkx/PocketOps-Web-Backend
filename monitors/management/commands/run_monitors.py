"""
Management command: python manage.py run_monitors

Runs all active monitors that are due for a check.
Designed to be called by an external cron / Railway cron job.

Usage:
    python manage.py run_monitors           # only run monitors that are due
    python manage.py run_monitors --all     # force-run every active monitor now
"""

from django.core.management.base import BaseCommand
from django.utils import timezone

from monitors.checker import run_monitor_check
from monitors.models import Monitor


class Command(BaseCommand):
    help = "Run health checks for all active monitors that are due."

    def add_arguments(self, parser):
        parser.add_argument(
            "--all",
            action="store_true",
            dest="force_all",
            help="Force-run every active monitor regardless of schedule.",
        )

    def handle(self, *args, **options):
        force_all = options["force_all"]
        monitors = Monitor.objects.filter(is_active=True).select_related("collection")
        now = timezone.now()
        ran = 0
        skipped = 0

        for monitor in monitors:
            if not force_all and monitor.last_checked_at:
                elapsed_minutes = (now - monitor.last_checked_at).total_seconds() / 60
                if elapsed_minutes < monitor.check_interval_minutes:
                    skipped += 1
                    continue

            self.stdout.write(f"  Checking: {monitor.name} ...")
            try:
                run = run_monitor_check(monitor)
                status_icon = "✓" if run.failed == 0 else "✗"
                self.stdout.write(
                    self.style.SUCCESS(
                        f"  {status_icon} {monitor.name}: "
                        f"{run.passed}/{run.total_requests} up, "
                        f"{run.failed} failed  ({run.finished_at - run.started_at})"
                    )
                )
                if run.failed > 0:
                    for result in run.results.filter(is_up=False):
                        self.stdout.write(
                            self.style.WARNING(
                                f"      ✗ [{result.method}] {result.url}\n"
                                f"        → {result.get_failure_reason_display()}\n"
                                f"        → {result.failure_detail}"
                            )
                        )
            except Exception as exc:
                self.stderr.write(
                    self.style.ERROR(f"  ERROR running monitor '{monitor.name}': {exc}")
                )
            ran += 1

        self.stdout.write(
            self.style.SUCCESS(f"\nDone — {ran} monitors checked, {skipped} skipped (not due yet).")
        )
