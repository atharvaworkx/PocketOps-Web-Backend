"""
Background scheduler that runs inside the gunicorn/Django process.
Started once from wsgi.py via AppConfig.ready() — safe against double-start.

Every MONITOR_INTERVAL_MINUTES (default 30) it:
  1. Fetches all active monitors
  2. Runs a health check on each one
  3. Creates Notification rows for every failure

No cron jobs, no second Railway service, no shell access needed.
"""

import logging
import os

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from django.conf import settings

logger = logging.getLogger(__name__)

INTERVAL_MINUTES = int(os.getenv("MONITOR_INTERVAL_MINUTES", "30"))

_scheduler = None


def _run_all_monitors():
    """Called by APScheduler on every tick."""
    # Import here to avoid touching Django ORM before setup completes
    from monitors.checker import run_monitor_check
    from monitors.models import Monitor

    monitors = Monitor.objects.filter(is_active=True).select_related(
        "collection", "user"
    )
    total = monitors.count()
    if total == 0:
        logger.info("[scheduler] No active monitors — skipping.")
        return

    logger.info(f"[scheduler] Running {total} monitor(s)...")
    for monitor in monitors:
        try:
            run = run_monitor_check(monitor)
            logger.info(
                f"[scheduler]   ✓ {monitor.name}: "
                f"{run.passed}/{run.total_requests} up, {run.failed} failed"
            )
        except Exception as exc:
            logger.error(f"[scheduler]   ✗ {monitor.name} error: {exc}", exc_info=True)

    logger.info("[scheduler] Done.")


def start():
    global _scheduler

    # Only run in the main gunicorn worker, not in every forked worker.
    # Gunicorn sets this env var in the master process; skip in workers.
    if os.getenv("SCHEDULER_STARTED") == "1":
        return

    if _scheduler is not None and _scheduler.running:
        return

    os.environ["SCHEDULER_STARTED"] = "1"

    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _run_all_monitors,
        trigger=IntervalTrigger(minutes=INTERVAL_MINUTES),
        id="run_all_monitors",
        name="Run all active monitors",
        replace_existing=True,
        # Fire once immediately on startup so you get results right away
        # instead of waiting 30 minutes for the first tick
        next_run_time=__import__("datetime").datetime.now(__import__("datetime").timezone.utc)
        + __import__("datetime").timedelta(seconds=30),
    )
    _scheduler.start()
    logger.info(
        f"[scheduler] Started. First run in 30 s, then every {INTERVAL_MINUTES} min."
    )
