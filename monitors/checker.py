"""
Core monitor check logic.
Called by the management command and the on-demand API trigger.
"""

import time
from datetime import datetime, timezone

import requests as http_client

from .models import Monitor, MonitorCheckRun, MonitorResult, Notification


# ── Failure classification ─────────────────────────────────────────────────────

def _classify_failure(exc=None, status_code=None):
    """Returns (failure_reason_key, human_detail)."""
    if exc is not None:
        exc_str = str(exc)
        if isinstance(exc, http_client.exceptions.Timeout):
            return "timeout", "Request timed out after 15 seconds."
        if isinstance(exc, http_client.exceptions.SSLError):
            return "ssl_error", f"SSL/TLS certificate error: {exc_str[:200]}"
        if isinstance(exc, http_client.exceptions.TooManyRedirects):
            return "http_3xx_loop", "Too many redirects."
        if isinstance(exc, http_client.exceptions.ConnectionError):
            return "connection_error", f"Could not connect to host — server may be down or DNS failed. ({exc_str[:150]})"
        return "unknown", f"{type(exc).__name__}: {exc_str[:200]}"

    if status_code is not None:
        if 200 <= status_code < 300:
            return "ok", ""
        if 300 <= status_code < 400:
            return "http_3xx_loop", f"Unexpected redirect ({status_code})."
        if 400 <= status_code < 500:
            reasons = {
                400: "Bad request — malformed URL or missing required parameters.",
                401: "Unauthorized — access token is missing or has expired.",
                403: "Forbidden — the token does not have permission for this endpoint.",
                404: "Not found — the endpoint does not exist or the resource was deleted.",
                405: "Method not allowed — wrong HTTP method used.",
                429: "Rate limited — too many requests sent in a short window.",
            }
            return "http_4xx", reasons.get(status_code, f"Client error {status_code}.")
        if status_code >= 500:
            reasons = {
                500: "Internal server error — the backend threw an unhandled exception.",
                502: "Bad gateway — upstream server returned an invalid response.",
                503: "Service unavailable — the backend is down or overloaded.",
                504: "Gateway timeout — upstream server did not respond in time.",
            }
            return "http_5xx", reasons.get(status_code, f"Server error {status_code}.")

    return "unknown", "No status code and no exception — unexpected state."


def _notification_title(result: MonitorResult, monitor: Monitor) -> str:
    code = f" ({result.status_code})" if result.status_code else ""
    return f"{monitor.collection.name} — {result.request_name}{code} is DOWN"


def _notification_message(result: MonitorResult) -> str:
    lines = [
        f"Endpoint : {result.method} {result.url}",
        f"Reason   : {result.get_failure_reason_display()}",
    ]
    if result.failure_detail:
        lines.append(f"Detail   : {result.failure_detail}")
    if result.status_code:
        lines.append(f"HTTP     : {result.status_code}")
    lines.append(f"Response : {result.execution_time_ms} ms")

    # Actionable suggestion per failure type
    suggestions = {
        "timeout":          "→ Check if the server is under heavy load or the Railway service is sleeping.",
        "connection_error": "→ The host is unreachable. Verify the deployment is active and the URL is correct.",
        "http_4xx":         "→ Review the endpoint URL, required parameters, and whether the access token is still valid.",
        "http_5xx":         "→ Check the server logs for unhandled exceptions or crashes.",
        "http_3xx_loop":    "→ The URL may have changed. Update the saved URL to the new location.",
        "ssl_error":        "→ The SSL certificate may be expired or misconfigured on the server.",
        "unknown":          "→ Run the request manually to inspect the full error response.",
    }
    suggestion = suggestions.get(result.failure_reason, "")
    if suggestion:
        lines.append(suggestion)

    return "\n".join(lines)


# ── Main check runner ──────────────────────────────────────────────────────────

def run_monitor_check(monitor: Monitor) -> MonitorCheckRun:
    """
    Runs a full health check of every request in monitor.collection.
    Creates MonitorResults and Notifications for every failure.
    Returns the completed MonitorCheckRun.
    """
    requests_qs = monitor.collection.requests.all()
    run = MonitorCheckRun.objects.create(
        monitor=monitor,
        total_requests=requests_qs.count(),
    )

    passed = 0
    failed = 0

    for api_req in requests_qs:
        url    = (api_req.url or "").strip()
        method = (api_req.method or "GET").upper()

        if not url:
            result = MonitorResult.objects.create(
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
            _create_notification(monitor, run, result)
            continue

        # ── Build headers ──────────────────────────────────────────────────
        headers = {}
        token = (monitor.access_token or "").strip()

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
            if key and cfg.get("location", "header") == "header":
                headers[key] = val

        for h in (api_req.headers or []):
            if h.get("enabled", True) and h.get("key", "").strip():
                headers[h["key"].strip()] = h.get("value", "")

        # ── Fire the request ───────────────────────────────────────────────
        start       = time.perf_counter()
        status_code = None
        exc_caught  = None

        try:
            resp = http_client.request(
                method, url, headers=headers,
                timeout=15, allow_redirects=True,
            )
            status_code = resp.status_code
        except http_client.exceptions.RequestException as exc:
            exc_caught = exc

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        failure_reason, failure_detail = _classify_failure(
            exc=exc_caught, status_code=status_code
        )
        is_up = failure_reason == "ok"

        result = MonitorResult.objects.create(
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
            _create_notification(monitor, run, result)

    # ── Finalise run ───────────────────────────────────────────────────────
    run.passed     = passed
    run.failed     = failed
    run.finished_at = datetime.now(tz=timezone.utc)
    run.save()

    monitor.last_checked_at = run.finished_at
    monitor.save(update_fields=["last_checked_at"])

    return run


def _create_notification(monitor: Monitor, run: MonitorCheckRun, result: MonitorResult):
    """Creates one Notification for a failed MonitorResult."""
    level = "error" if result.failure_reason in ("timeout", "connection_error", "http_5xx") else "warning"
    Notification.objects.create(
        user=monitor.user,
        title=_notification_title(result, monitor),
        message=_notification_message(result),
        level=level,
        is_read=False,
        monitor=monitor,
        check_run=run,
    )
