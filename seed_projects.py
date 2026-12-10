# -*- coding: utf-8 -*-
"""
Seeds the 3 real project collections (REDThread, AyuPilot, Ripple) for the
'atharva' user and creates a Monitor for each one.

Run with:
    python seed_projects.py

Safe to re-run — collections/monitors are deleted and re-created cleanly.
Access tokens are read from env vars so they never live in source code:

    REDTHREAD_TOKEN=<token>  python seed_projects.py
    AYUPILOT_TOKEN=<token>   python seed_projects.py
    RIPPLE_TOKEN=<token>     python seed_projects.py

Leave a var unset (or empty) to store an empty token for that project.
"""
import os
import django

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.chdir(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.contrib.auth.models import User
from api_collections.models import Collection
from api_requests.models import ApiRequest
from monitors.models import Monitor
from workspaces.models import Workspace

# ── Target user ────────────────────────────────────────────────────────────────
user = User.objects.get(username="atharva")
print(f"Seeding into: {user.username} (id={user.id})")

ws, _ = Workspace.objects.get_or_create(
    user=user,
    name="Personal Workspace",
    defaults={"description": "Default workspace for API testing"},
)
print(f"Workspace: '{ws.name}' (id={ws.id})")

# ── Project definitions ────────────────────────────────────────────────────────
# Each entry:
#   name          – collection name
#   description   – shown in UI
#   base_url      – deployed Railway URL (no trailing slash)
#   token_env     – env var name to read the access token from
#   requests      – list of {name, method, path, auth_type, body_type, body_content}
#
# auth_type="bearer" means the monitor will inject the token automatically.
# auth_type="none"   means the endpoint is public.

PROJECTS = [
    # ── REDThread ────────────────────────────────────────────────────────────
    {
        "name": "REDThread",
        "description": (
            "Investigative journalism backend — investigations, sources, claims, "
            "entities, relationships, and reports."
        ),
        "base_url": "https://redthread-backend-production-a47cfcb8.up.railway.app",
        "token_env": "REDTHREAD_TOKEN",
        "requests": [
            # Public / list endpoints
            {
                "name": "List Investigations",
                "method": "GET",
                "path": "/api/investigations/",
                "auth_type": "none",
            },
            {
                "name": "List Sources",
                "method": "GET",
                "path": "/api/sources/",
                "auth_type": "none",
            },
            {
                "name": "List Claims",
                "method": "GET",
                "path": "/api/claims/",
                "auth_type": "none",
            },
            {
                "name": "List Entities",
                "method": "GET",
                "path": "/api/entities/",
                "auth_type": "none",
            },
            {
                "name": "List Relationships",
                "method": "GET",
                "path": "/api/relationships/",
                "auth_type": "none",
            },
            {
                "name": "List Reports",
                "method": "GET",
                "path": "/api/reports/",
                "auth_type": "none",
            },
            # API root health check
            {
                "name": "API Root (health)",
                "method": "GET",
                "path": "/api/",
                "auth_type": "none",
            },
        ],
    },

    # ── AyuPilot ─────────────────────────────────────────────────────────────
    {
        "name": "AyuPilot",
        "description": (
            "Medical AI backend — patient data, prescriptions, diagnosis flows."
        ),
        "base_url": "https://medibackend-production-c6d4d5c5.up.railway.app",
        "token_env": "AYUPILOT_TOKEN",
        "requests": [
            {
                "name": "API Root (health)",
                "method": "GET",
                "path": "/",
                "auth_type": "none",
            },
            {
                "name": "API Endpoints",
                "method": "GET",
                "path": "/api/",
                "auth_type": "none",
            },
            {
                "name": "Health Check",
                "method": "GET",
                "path": "/api/health/",
                "auth_type": "none",
            },
            {
                "name": "Auth Login",
                "method": "POST",
                "path": "/api/auth/login/",
                "auth_type": "none",
                "body_type": "json",
                "body_content": '{"username": "demo", "password": "demo"}',
            },
            {
                "name": "List Patients",
                "method": "GET",
                "path": "/api/patients/",
                "auth_type": "bearer",
            },
            {
                "name": "List Prescriptions",
                "method": "GET",
                "path": "/api/prescriptions/",
                "auth_type": "bearer",
            },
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
            {
                "name": "Health Check",
                "method": "GET",
                "path": "/api/health/",
                "auth_type": "none",
            },
            {
                "name": "API Root",
                "method": "GET",
                "path": "/",
                "auth_type": "none",
            },
            {
                "name": "List Projects",
                "method": "GET",
                "path": "/api/projects/",
                "auth_type": "bearer",
            },
            {
                "name": "List Analysis Runs",
                "method": "GET",
                "path": "/api/analyses/",
                "auth_type": "bearer",
            },
            {
                "name": "Auth Login",
                "method": "POST",
                "path": "/api/auth/login/",
                "auth_type": "none",
                "body_type": "json",
                "body_content": '{"username": "demo", "password": "demo"}',
            },
        ],
    },
]

# ── Seed each project ──────────────────────────────────────────────────────────
for project in PROJECTS:
    collection_name = project["name"]
    base_url = project["base_url"]
    token = os.getenv(project["token_env"], "").strip()

    # Wipe old collection + monitor (cascade deletes requests + monitor)
    Collection.objects.filter(user=user, name=collection_name).delete()

    col = Collection.objects.create(
        user=user,
        workspace=ws,
        name=collection_name,
        description=project["description"],
    )

    for r in project["requests"]:
        full_url = base_url + r["path"]
        auth_config = {}
        if r.get("auth_type") == "bearer" and token:
            auth_config = {"token": token}

        ApiRequest.objects.create(
            user=user,
            collection=col,
            name=r["name"],
            method=r.get("method", "GET"),
            url=full_url,
            auth_type=r.get("auth_type", "none"),
            auth_config=auth_config,
            body_type=r.get("body_type", "none"),
            body_content=r.get("body_content", ""),
            query_params=[],
            headers=[],
        )

    req_count = col.requests.count()
    print(f"  Collection '{col.name}': {req_count} requests (id={col.id})")

    # Create monitor — token stored once here, checker injects it automatically
    monitor, created = Monitor.objects.update_or_create(
        collection=col,
        defaults={
            "user": user,
            "name": f"{collection_name} Monitor",
            "access_token": token,
            "check_interval_minutes": 30,
            "is_active": True,
        },
    )
    action = "created" if created else "updated"
    print(f"  Monitor '{monitor.name}' {action} (id={monitor.id})")

print("\n=== Project seed complete ===")
print("Collections and monitors are live in the DB.")
print()
print("To run a manual health check right now:")
print("  python manage.py run_monitors --all")
print()
print("To set tokens before seeding:")
print("  REDTHREAD_TOKEN=xxx AYUPILOT_TOKEN=yyy RIPPLE_TOKEN=zzz python seed_projects.py")
