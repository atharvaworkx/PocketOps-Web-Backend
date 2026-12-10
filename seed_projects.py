# -*- coding: utf-8 -*-
"""
Seeds the 3 real project collections (REDThread, AyuPilot, Ripple) for the
'atharva' user and creates a Monitor for each one.

IDEMPOTENT — safe to run on every deploy. Uses get_or_create throughout.
Existing requests are only added if the collection has zero requests
(so manual edits made via the UI are never wiped).

Access tokens come from env vars — never hardcoded:
    REDTHREAD_TOKEN, AYUPILOT_TOKEN, RIPPLE_TOKEN

If a token env var is not set, the monitor is created with an empty token
(public endpoints still work fine).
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

# ── Target user ────────────────────────────────────────────────────────────────
# Credentials come from env vars so they never live in source code.
# Set SEED_USERNAME / SEED_EMAIL / SEED_PASSWORD in Railway variables.
# Defaults are only used as a fallback for local dev.
SEED_USERNAME  = os.getenv("SEED_USERNAME", "atharva")
SEED_EMAIL     = os.getenv("SEED_EMAIL",    "atharva@pocketops.dev")
SEED_PASSWORD  = os.getenv("SEED_PASSWORD", "")

user, user_created = User.objects.get_or_create(
    username=SEED_USERNAME,
    defaults={
        "email":      SEED_EMAIL,
        "first_name": "Atharva",
        "last_name":  "W",
    },
)

if user_created:
    print(f"[seed_projects] Created user '{user.username}'.")
else:
    print(f"[seed_projects] User '{user.username}' already exists (id={user.id}).")

# Always update the password from env var so it stays in sync with Railway variables
if SEED_PASSWORD:
    user.set_password(SEED_PASSWORD)
    user.save()
    print(f"[seed_projects] Password set/updated for '{user.username}'.")
else:
    print(f"[seed_projects] WARNING: SEED_PASSWORD not set — user may not be able to log in.")

print(f"[seed_projects] Seeding into: {user.username} (id={user.id})")

ws, _ = Workspace.objects.get_or_create(
    user=user,
    name="Personal Workspace",
    defaults={"description": "Default workspace for API testing"},
)

# Bootstrap Development environment if missing (normally created by Register view)
from environments.models import Environment, EnvironmentVariable
dev_env, env_created = Environment.objects.get_or_create(
    user=user, workspace=ws, name="Development",
    defaults={"is_active": True},
)
if env_created:
    EnvironmentVariable.objects.get_or_create(
        environment=dev_env, key="BASE_URL",
        defaults={"value": "https://jsonplaceholder.typicode.com", "enabled": True},
    )
    print(f"[seed_projects] Created Development environment.")

# ── Project definitions ────────────────────────────────────────────────────────
PROJECTS = [
    # ── REDThread ─────────────────────────────────────────────────────────────
    {
        "name": "REDThread",
        "description": (
            "Investigative journalism backend — investigations, sources, claims, "
            "entities, relationships, and reports."
        ),
        "base_url": "https://redthread-backend-production-a47cfcb8.up.railway.app",
        "token_env": "REDTHREAD_TOKEN",
        "requests": [
            {"name": "API Root (health)",      "method": "GET",  "path": "/api/",              "auth_type": "none"},
            {"name": "List Investigations",    "method": "GET",  "path": "/api/investigations/","auth_type": "none"},
            {"name": "List Sources",           "method": "GET",  "path": "/api/sources/",       "auth_type": "none"},
            {"name": "List Claims",            "method": "GET",  "path": "/api/claims/",        "auth_type": "none"},
            {"name": "List Entities",          "method": "GET",  "path": "/api/entities/",      "auth_type": "none"},
            {"name": "List Relationships",     "method": "GET",  "path": "/api/relationships/", "auth_type": "none"},
            {"name": "List Reports",           "method": "GET",  "path": "/api/reports/",       "auth_type": "none"},
        ],
    },

    # ── AyuPilot ──────────────────────────────────────────────────────────────
    {
        "name": "AyuPilot",
        "description": "Medical AI backend — patient data, prescriptions, diagnosis flows.",
        "base_url": "https://medibackend-production-c6d4d5c5.up.railway.app",
        "token_env": "AYUPILOT_TOKEN",
        "requests": [
            {"name": "API Root (health)",   "method": "GET",  "path": "/",              "auth_type": "none"},
            {"name": "API Endpoints",       "method": "GET",  "path": "/api/",          "auth_type": "none"},
            {"name": "Health Check",        "method": "GET",  "path": "/api/health/",   "auth_type": "none"},
            {"name": "Auth Login",          "method": "POST", "path": "/api/auth/login/",
             "auth_type": "none", "body_type": "json",
             "body_content": '{"username": "demo", "password": "demo"}'},
            {"name": "List Patients",       "method": "GET",  "path": "/api/patients/",      "auth_type": "bearer"},
            {"name": "List Prescriptions",  "method": "GET",  "path": "/api/prescriptions/", "auth_type": "bearer"},
        ],
    },

    # ── Ripple ────────────────────────────────────────────────────────────────
    {
        "name": "Ripple",
        "description": (
            "Impact analysis platform — Python AST & adjacency graph engine "
            "for code change impact tracking."
        ),
        "base_url": "https://ripple-backend-production-81459d4f.up.railway.app",
        "token_env": "RIPPLE_TOKEN",
        "requests": [
            {"name": "Health Check",       "method": "GET",  "path": "/api/health/",    "auth_type": "none"},
            {"name": "API Root",           "method": "GET",  "path": "/",               "auth_type": "none"},
            {"name": "List Projects",      "method": "GET",  "path": "/api/projects/",  "auth_type": "bearer"},
            {"name": "List Analyses",      "method": "GET",  "path": "/api/analyses/",  "auth_type": "bearer"},
            {"name": "Auth Login",         "method": "POST", "path": "/api/auth/login/",
             "auth_type": "none", "body_type": "json",
             "body_content": '{"username": "demo", "password": "demo"}'},
        ],
    },
]

# ── Seed each project ──────────────────────────────────────────────────────────
for project in PROJECTS:
    collection_name = project["name"]
    base_url        = project["base_url"]
    token           = os.getenv(project["token_env"], "").strip()

    # Create collection only if it doesn't exist yet
    col, col_created = Collection.objects.get_or_create(
        user=user,
        workspace=ws,
        name=collection_name,
        defaults={"description": project["description"]},
    )

    if col_created:
        print(f"[seed_projects]   Created collection '{col.name}' (id={col.id})")
    else:
        print(f"[seed_projects]   Collection '{col.name}' already exists (id={col.id}) — skipping requests")

    # Only seed requests when the collection was just created (or is empty)
    if col_created or not col.requests.exists():
        for r in project["requests"]:
            full_url   = base_url + r["path"]
            auth_config = {}
            if r.get("auth_type") == "bearer" and token:
                auth_config = {"token": token}

            ApiRequest.objects.get_or_create(
                user=user,
                collection=col,
                name=r["name"],
                defaults={
                    "method":       r.get("method", "GET"),
                    "url":          full_url,
                    "auth_type":    r.get("auth_type", "none"),
                    "auth_config":  auth_config,
                    "body_type":    r.get("body_type", "none"),
                    "body_content": r.get("body_content", ""),
                    "query_params": [],
                    "headers":      [],
                },
            )
        print(f"[seed_projects]     → {col.requests.count()} requests seeded")

    # Create-or-update the monitor for this collection
    # Token is updated on every deploy in case it changed in env vars
    monitor, mon_created = Monitor.objects.update_or_create(
        collection=col,
        defaults={
            "user":                   user,
            "name":                   f"{collection_name} Monitor",
            "access_token":           token,
            "check_interval_minutes": 30,
            "is_active":              True,
        },
    )
    action = "created" if mon_created else "updated"
    print(f"[seed_projects]   Monitor '{monitor.name}' {action} (id={monitor.id})")

print("[seed_projects] Done.")
