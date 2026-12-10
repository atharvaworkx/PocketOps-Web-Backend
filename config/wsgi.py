import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Boot Django fully before starting the scheduler
application = get_wsgi_application()

# Start the background monitor scheduler.
# get_wsgi_application() guarantees all apps are loaded at this point.
# The scheduler itself guards against double-start across workers.
try:
    from config.scheduler import start as start_scheduler
    start_scheduler()
except Exception as exc:
    import logging
    logging.getLogger(__name__).error(
        f"[wsgi] Failed to start scheduler: {exc}", exc_info=True
    )
