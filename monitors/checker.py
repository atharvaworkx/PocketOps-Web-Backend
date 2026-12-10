"""
Core monitor check logic.
Called by the management command and the on-demand API trigger.
"""

import time
from datetime import datetime, timezone

import requests as http_client

from .models import Monitor, MonitorCheckRun, MonitorResult


def _classify_failure(exc=None, status_code=None):
    """
    Returns (failure_reason_key, human_detail) given an exception or HTTP status.
    """
    if exc is not None:
        exc_str = str(exc)
        exc_type = type(exc).__name__

        if isinstance(exc, http_client.exceptions.Timeout):
            return "timeout", "Request timed out after 15 seconds."
        if isinstance(exc, http_client.exceptions.SSLError):
            return "ssl_error", f"SSL/TLS error: {exc_str}"
        if isinstance(exc, http_client.exceptions.TooManyRedirects):
            return "http_3xx_loop", "Too many redirects."
        if isinstance(exc, http_client.exceptions.ConnectionError):
            return "connection_error", f"Could not connect: {exc_str[:200]}"
        return "unknown", f"{exc_type}: {exc_str[:200]}"

    if status_code is not None:
        if 200 <= status_code < 300:
            return "ok", ""
        if 300 <= status_code < 400:
            return "http_3xx_loop", f"Unexpected redirect ({status_code})."
        if 400 <= status_code < 500:
            reasons = {
                400: "Bad request — malformed URL or missing parameters.",
                401: "Unauthorized — access token is missing or expired.",
                403: "Forbidden — token does not have permission to access this endpoint.",
                404: "Not found — endpoint does not exist or resource was deleted.",
                405: "Method not allowed.",
                429: "Rate limited — too many requests.",
            }
            detail = reasons.get(status_code, f"Client error {status_code}.")
            return "http_4xx", detail
        if status_code >= 500:
            reasons = {
                500: "Internal server error — the backend threw an unhandled exception.",
                502: "Bad gateway — upstream server returned an invalid response.",
                503: "Service unavailable — backend is down or overloaded.",
                504: "Gateway timeout — upstream server did not respond in time.",
            }
            detail = reasons.get(status_code, f"Server error {status_code}.")
            return "http_5xx", detail

    return "unknown", "No status code and no exception — unexpected state."


def run_monitor_check(monitor: Monitor) -> MonitorCheckRun:
    """
    Runs a full check of all requests in monitor.collection.
    Creates and returns a MonitorCheckRun with all MonitorResults attached.
    """
    requests_qs = monitor.collection.requests.all()
    run = MonitorCheckRun.objects.create(
        monitor=monitor,
        total_requests=requests_qs.count(),
    )

    passed = 0
    failed = 0

    for api_req in requests_qs:
        url = (api_req.url or "").strip()
        method = (api_req.method or "GET").upper()

        if not url:
            MonitorResult.objects.create(
                check_run=run,
                request_name=api_req.name,
                method=method,
                url=url,
                status_code=None,
                is_up=False,
                failure_reason="unknown",
                failure_detail="Request has no URL configured.",
                execution_time_ms=0,
            )
            failed += 1
            continue

        # Build headers — inject the monitor's access token when the
        # individual request uses bearer auth OR when a token is set on
        # the monitor (collection-level token overrides all).
        headers = {}
        token = monitor.access_token.strip() if monitor.access_token else ""

        if token:
            headers["Authorization"] = f"Bearer {token}"
        elif api_req.auth_type == "bearer":
            cfg_token = (api_req.auth_config or {}).get("token", "").strip()
            if cfg_token:
                headers["Authorization"] = f"Bearer {cfg_token}"
        elif api_req.auth_type == "api_key":
            cfg = api_req.auth_config or {}
            key = cfg.get("key", "").strip()
            val = cfg.get("value", "").strip()
            loc = cfg.get("location", "header")
            if key and loc == "header":
                headers[key] = val

        # Merge any saved headers from the request itself
        for h in (api_req.headers or []):
            if h.get("enabled", True) and h.get("key", "").strip():
                headers[h["key"].strip()] = h.get("value", "")

        start = time.perf_counter()
        status_code = None
        exc_caught = None

        try:
            resp = http_client.request(
                method,
                url,
                headers=headers,
                timeout=15,
                allow_redirects=True,
            )
            status_code = resp.status_code
        except http_client.exceptions.RequestException as exc:
            exc_caught = exc

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        failure_reason, failure_detail = _classify_failure(
            exc=exc_caught, status_code=status_code
        )
        is_up = failure_reason == "ok"

        MonitorResult.objects.create(
            check_run=run,
            request_name=api_req.name,
            method=method,
            url=url,
            status_code=status_code,
            is_up=is_up,
            failure_reason=failure_reason,
            failure_detail=failure_detail,
            execution_time_ms=elapsed_ms,
        )

        if is_up:
            passed += 1
        else:
            failed += 1

    # Finalise the run
    run.passed = passed
    run.failed = failed
    run.finished_at = datetime.now(tz=timezone.utc)
    run.save()

    # Update monitor's last_checked_at
    monitor.last_checked_at = run.finished_at
    monitor.save(update_fields=["last_checked_at"])

    return run
