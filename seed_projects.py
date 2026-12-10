# -*- coding: utf-8 -*-
"""
Seeds the 3 real project collections (REDThread, AyuPilot, Ripple) + a
"Demo — Failure Showcase" collection for the 'atharva' user.

STRATEGY:
  - User / workspace / environment: get_or_create (never wiped)
  - Collections + requests: always deleted and re-seeded so endpoint
    changes in this file are reflected on the next deploy
  - Monitors: update_or_create so tokens stay in sync with env vars

Tokens (optional):
    REDTHREAD_TOKEN, AYUPILOT_TOKEN, RIPPLE_TOKEN
User creds:
    SEED_USERNAME, SEED_EMAIL, SEED_PASSWORD
"""
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.chdir(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.contrib.auth.models import User
from api_collections.models import Collection
from api_requests.models import ApiRequest
from monitors.models import Monitor
from workspaces.models import Workspace
from environments.models import Environment, EnvironmentVariable

# ── User ───────────────────────────────────────────────────────────────────────
SEED_USERNAME = os.getenv("SEED_USERNAME", "atharva")
SEED_EMAIL    = os.getenv("SEED_EMAIL",    "atharva@pocketops.dev")
SEED_PASSWORD = os.getenv("SEED_PASSWORD", "")

user, user_created = User.objects.get_or_create(
    username=SEED_USERNAME,
    defaults={"email": SEED_EMAIL, "first_name": "Atharva", "last_name": "W"},
)
print(f"[seed] User '{user.username}' ({'created' if user_created else 'exists'}) id={user.id}")

if SEED_PASSWORD:
    user.set_password(SEED_PASSWORD)
    user.save()
    print(f"[seed] Password synced for '{user.username}'.")
else:
    print(f"[seed] WARNING: SEED_PASSWORD not set.")

# ── Workspace ──────────────────────────────────────────────────────────────────
ws, _ = Workspace.objects.get_or_create(
    user=user,
    name="Personal Workspace",
    defaults={"description": "Default workspace for API testing"},
)

# ── Dev environment ────────────────────────────────────────────────────────────
dev_env, env_created = Environment.objects.get_or_create(
    user=user, workspace=ws, name="Development",
    defaults={"is_active": True},
)
if env_created:
    EnvironmentVariable.objects.get_or_create(
        environment=dev_env, key="BASE_URL",
        defaults={"value": "https://jsonplaceholder.typicode.com", "enabled": True},
    )
    print(f"[seed] Created Development environment.")

# ── Helper ─────────────────────────────────────────────────────────────────────
def seed_collection(name, description, requests_def, token="", interval=30):
    """
    Wipe + recreate the collection and its requests on every deploy.
    Create/update the monitor.
    """
    Collection.objects.filter(user=user, workspace=ws, name=name).delete()

    col = Collection.objects.create(
        user=user, workspace=ws,
        name=name, description=description,
    )

    for r in requests_def:
        auth_config = {}
        if r.get("auth_type") == "bearer" and token:
            auth_config = {"token": token}
        elif r.get("auth_type") == "bearer" and r.get("bad_token"):
            # Intentionally wrong token for demo failure requests
            auth_config = {"token": r["bad_token"]}

        ApiRequest.objects.create(
            user=user,
            collection=col,
            name=r["name"],
            method=r.get("method", "GET"),
            url=r["url"],
            auth_type=r.get("auth_type", "none"),
            auth_config=auth_config,
            body_type=r.get("body_type", "none"),
            body_content=r.get("body_content", ""),
            query_params=[],
            headers=[],
        )

    monitor, mon_created = Monitor.objects.update_or_create(
        collection=col,
        defaults={
            "user": user,
            "name": f"{name} Monitor",
            "access_token": token,
            "check_interval_minutes": interval,
            "is_active": True,
        },
    )

    print(f"[seed] '{name}': {col.requests.count()} requests | "
          f"monitor {'created' if mon_created else 'updated'} (id={monitor.id})")
    return col


# ══════════════════════════════════════════════════════════════════════════════
# 1. REDThread
# Real endpoints confirmed live from /api/ root
# ══════════════════════════════════════════════════════════════════════════════
RT_BASE  = "https://redthread-backend-production-a47cfcb8.up.railway.app"
RT_TOKEN = os.getenv("REDTHREAD_TOKEN", "")

seed_collection(
    name="REDThread",
    description="OSINT intelligence & research engine — investigations, sources, claims, entities, relationships, reports.",
    token=RT_TOKEN,
    requests_def=[
        {"name": "API Root",               "method": "GET", "url": f"{RT_BASE}/api/",               "auth_type": "none"},
        {"name": "List Investigations",    "method": "GET", "url": f"{RT_BASE}/api/investigations/", "auth_type": "none"},
        {"name": "List Sources",           "method": "GET", "url": f"{RT_BASE}/api/sources/",        "auth_type": "none"},
        {"name": "List Claims",            "method": "GET", "url": f"{RT_BASE}/api/claims/",         "auth_type": "none"},
        {"name": "List Entities",          "method": "GET", "url": f"{RT_BASE}/api/entities/",       "auth_type": "none"},
        {"name": "List Relationships",     "method": "GET", "url": f"{RT_BASE}/api/relationships/",  "auth_type": "none"},
        {"name": "List Reports",           "method": "GET", "url": f"{RT_BASE}/api/reports/",        "auth_type": "none"},
        # Auth-required endpoints (token injected by monitor)
        {"name": "Create Investigation",   "method": "POST","url": f"{RT_BASE}/api/investigations/",
         "auth_type": "bearer",
         "body_type": "json",
         "body_content": '{"title": "Test Investigation", "description": "PocketOps monitor test"}'},
    ],
)


# ══════════════════════════════════════════════════════════════════════════════
# 2. AyuPilot
# Backend is currently crashing (vault file missing) — all endpoints will
# time out / fail, which is real monitor data for the demo.
# Endpoints sourced from project structure conventions.
# ══════════════════════════════════════════════════════════════════════════════
AP_BASE  = "https://medibackend-production-c6d4d5c5.up.railway.app"
AP_TOKEN = os.getenv("AYUPILOT_TOKEN", "")

seed_collection(
    name="AyuPilot",
    description="Medical AI backend — patient records, prescriptions, appointments, diagnoses.",
    token=AP_TOKEN,
    requests_def=[
        {"name": "API Root",              "method": "GET",  "url": f"{AP_BASE}/",                       "auth_type": "none"},
        {"name": "Health Check",          "method": "GET",  "url": f"{AP_BASE}/api/health/",            "auth_type": "none"},
        {"name": "API Endpoints",         "method": "GET",  "url": f"{AP_BASE}/api/",                   "auth_type": "none"},
        {"name": "Auth — Register",       "method": "POST", "url": f"{AP_BASE}/api/auth/register/",
         "auth_type": "none", "body_type": "json",
         "body_content": '{"username": "demo", "email": "demo@ayupilot.dev", "password": "demo1234"}'},
        {"name": "Auth — Login",          "method": "POST", "url": f"{AP_BASE}/api/auth/login/",
         "auth_type": "none", "body_type": "json",
         "body_content": '{"username": "demo", "password": "demo1234"}'},
        {"name": "Auth — Me",             "method": "GET",  "url": f"{AP_BASE}/api/auth/me/",           "auth_type": "bearer"},
        {"name": "List Patients",         "method": "GET",  "url": f"{AP_BASE}/api/patients/",          "auth_type": "bearer"},
        {"name": "List Doctors",          "method": "GET",  "url": f"{AP_BASE}/api/doctors/",           "auth_type": "bearer"},
        {"name": "List Appointments",     "method": "GET",  "url": f"{AP_BASE}/api/appointments/",      "auth_type": "bearer"},
        {"name": "List Prescriptions",    "method": "GET",  "url": f"{AP_BASE}/api/prescriptions/",     "auth_type": "bearer"},
        {"name": "List Diagnoses",        "method": "GET",  "url": f"{AP_BASE}/api/diagnoses/",         "auth_type": "bearer"},
        {"name": "List Medicines",        "method": "GET",  "url": f"{AP_BASE}/api/medicines/",         "auth_type": "bearer"},
    ],
)


# ══════════════════════════════════════════════════════════════════════════════
# 3. Ripple
# Full endpoint list from README REST API Reference table
# ══════════════════════════════════════════════════════════════════════════════
RP_BASE  = "https://ripple-backend-production-81459d4f.up.railway.app"
RP_TOKEN = os.getenv("RIPPLE_TOKEN", "")

seed_collection(
    name="Ripple",
    description="Code impact analysis engine — AST dependency graph, regression tracing, test generation.",
    token=RP_TOKEN,
    requests_def=[
        {"name": "Health Check",              "method": "GET",  "url": f"{RP_BASE}/api/health/",            "auth_type": "none"},
        {"name": "Dashboard Metrics",         "method": "GET",  "url": f"{RP_BASE}/api/dashboard/",         "auth_type": "none"},
        {"name": "List Analyses",             "method": "GET",  "url": f"{RP_BASE}/api/analyses/",          "auth_type": "none"},
        {"name": "Run Demo Analysis",         "method": "POST", "url": f"{RP_BASE}/api/analyses/demo/",
         "auth_type": "none", "body_type": "json", "body_content": "{}"},
        {"name": "Analyse GitHub PR",         "method": "POST", "url": f"{RP_BASE}/api/analyses/github/",
         "auth_type": "none", "body_type": "json",
         "body_content": '{"pr_url": "https://github.com/atharvaworkx/Ripple-Backend/pull/1"}'},
        {"name": "Get Analysis Detail",       "method": "GET",  "url": f"{RP_BASE}/api/analyses/1/",        "auth_type": "none"},
        {"name": "Get Analysis Findings",     "method": "GET",  "url": f"{RP_BASE}/api/analyses/1/findings/","auth_type": "none"},
        {"name": "Get Analysis Tests",        "method": "GET",  "url": f"{RP_BASE}/api/analyses/1/tests/",  "auth_type": "none"},
    ],
)


# ══════════════════════════════════════════════════════════════════════════════
# 4. Demo — Failure Showcase
# 3 requests that WILL fail, each for a different reason.
# Perfect for demonstrating the monitor notification system.
#
#   Request 1 — TIMEOUT / CONNECTION ERROR
#     AyuPilot is currently down (vault crash loop). Hitting its health
#     endpoint gives a real connection_error.
#
#   Request 2 — HTTP 404 (resource not found)
#     A well-formed URL to a non-existent resource on a live backend.
#
#   Request 3 — HTTP 401/403 (bad auth token)
#     A protected endpoint hit with a deliberately wrong token.
# ══════════════════════════════════════════════════════════════════════════════
seed_collection(
    name="Demo — Failure Showcase",
    description=(
        "Three requests that intentionally fail to demonstrate the monitor "
        "alert system: timeout, 404, and auth failure."
    ),
    token="",   # no collection-level token — each request manages its own
    interval=15,  # check every 15 min so failures appear quickly in demo
    requests_def=[
        # 1. Real timeout — AyuPilot is down
        {
            "name":      "🔴 [TIMEOUT] AyuPilot Health Check",
            "method":    "GET",
            "url":       f"{AP_BASE}/api/health/",
            "auth_type": "none",
        },
        # 2. Real 404 — resource that does not exist on a live server
        {
            "name":      "🔴 [404] REDThread — Non-existent Report",
            "method":    "GET",
            "url":       f"{RT_BASE}/api/reports/99999/",
            "auth_type": "none",
        },
        # 3. Real 401/403 — protected Ripple endpoint with a bad token
        {
            "name":      "🔴 [401] Ripple — Bad Auth Token",
            "method":    "GET",
            "url":       f"{RP_BASE}/api/analyses/",
            "auth_type": "bearer",
            "bad_token": "this-is-an-invalid-token-for-demo",
        },
    ],
)

print("\n[seed] All done.")
print(f"  Workspace : {ws.name} (id={ws.id})")
for col in Collection.objects.filter(user=user, workspace=ws).order_by("name"):
    print(f"  Collection: {col.name} ({col.requests.count()} requests)")
