# -*- coding: utf-8 -*-
"""
Seeds demo collections into the 'atharva' account (user id=6).
Clears existing seeded collections first so it's fully idempotent.
"""
import os, django
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
os.chdir(os.path.dirname(os.path.abspath(__file__)))
django.setup()

from django.contrib.auth.models import User
from workspaces.models import Workspace
from api_collections.models import Collection
from api_requests.models import ApiRequest
from environments.models import Environment, EnvironmentVariable
from bugs.models import BugReport
from history.models import RequestHistory

# ── Target user ────────────────────────────────────────────────────────────────
user = User.objects.get(username='atharva')
print(f"Seeding into: {user.username} (id={user.id})")

# ── Workspace ──────────────────────────────────────────────────────────────────
ws, _ = Workspace.objects.get_or_create(
    user=user,
    name="Personal Workspace",
    defaults={"description": "Default workspace for API testing"}
)
print(f"Workspace: '{ws.name}' (id={ws.id})")

# ── Environments ───────────────────────────────────────────────────────────────
dev_env, _ = Environment.objects.get_or_create(
    user=user, workspace=ws, name="Development",
    defaults={"is_active": True}
)
for key, val in [
    ("HEALTH_API",   "https://disease.sh/v3"),
    ("RESEARCH_API", "https://openlibrary.org"),
    ("RX_API",       "https://rxnav.nlm.nih.gov/REST"),
]:
    EnvironmentVariable.objects.get_or_create(
        environment=dev_env, key=key, defaults={"value": val, "enabled": True}
    )

prod_env, _ = Environment.objects.get_or_create(
    user=user, workspace=ws, name="Production",
    defaults={"is_active": False}
)
for key, val in [
    ("HEALTH_API",   "https://disease.sh/v3"),
    ("RESEARCH_API", "https://openlibrary.org"),
]:
    EnvironmentVariable.objects.get_or_create(
        environment=prod_env, key=key, defaults={"value": val, "enabled": True}
    )
print("Environments: Development + Production ready.")

# ═══════════════════════════════════════════════════════════════════════════════
# COLLECTION 1 - HealthTrack API  (10 requests, 1 fails)
# Sources: disease.sh (COVID stats), rxnav.nlm.nih.gov (drug lookup),
#          clinicaltables.nlm.nih.gov (condition search)
# ═══════════════════════════════════════════════════════════════════════════════

# Delete old version if it exists so we don't duplicate
Collection.objects.filter(user=user, name="HealthTrack API").delete()

col_health = Collection.objects.create(
    user=user, workspace=ws,
    name="HealthTrack API",
    description="Public healthcare APIs - disease stats, drug lookup, clinical conditions"
)

health_requests = [
    {
        "name":   "Global COVID-19 Summary",
        "method": "GET",
        "url":    "https://disease.sh/v3/covid-19/all",
    },
    {
        "name":   "COVID Stats - India",
        "method": "GET",
        "url":    "https://disease.sh/v3/covid-19/countries/india",
    },
    {
        "name":   "COVID Stats - United States",
        "method": "GET",
        "url":    "https://disease.sh/v3/covid-19/countries/usa",
    },
    {
        "name":   "COVID Historical Trend (7 days)",
        "method": "GET",
        "url":    "https://disease.sh/v3/covid-19/historical/all?lastdays=7",
    },
    {
        "name":   "COVID Stats by Continent",
        "method": "GET",
        "url":    "https://disease.sh/v3/covid-19/continents",
    },
    {
        "name":   "Drug Lookup - Aspirin",
        "method": "GET",
        "url":    "https://rxnav.nlm.nih.gov/REST/drugs.json?name=aspirin",
    },
    {
        "name":   "Drug Lookup - Metformin",
        "method": "GET",
        "url":    "https://rxnav.nlm.nih.gov/REST/drugs.json?name=metformin",
    },
    {
        "name":   "Drug Interaction - Aspirin + Warfarin",
        "method": "GET",
        "url":    "https://rxnav.nlm.nih.gov/REST/interaction/list.json?rxcuis=1191+11289",
    },
    {
        "name":   "Condition Search - Diabetes",
        "method": "GET",
        "url":    "https://clinicaltables.nlm.nih.gov/api/conditions/v3/search?terms=diabetes&maxList=10",
    },
    # Request 10 - intentional 404
    {
        "name":   "[FAIL] Patient Record Lookup",
        "method": "GET",
        "url":    "https://disease.sh/v3/covid-19/patient/P-00123",
    },
]

for r in health_requests:
    ApiRequest.objects.create(
        user=user,
        collection=col_health,
        name=r["name"],
        method=r.get("method", "GET"),
        url=r["url"],
        body_type=r.get("body_type", "none"),
        body_content=r.get("body_content", ""),
        auth_type="none",
        auth_config={},
    )

print(f"Collection '{col_health.name}': {col_health.requests.count()} requests.")

# ═══════════════════════════════════════════════════════════════════════════════
# COLLECTION 2 - Research Engine API  (10 requests, 1 fails)
# Sources: openlibrary.org (books/authors), export.arxiv.org (papers),
#          api.crossref.org (DOI/citations)
# ═══════════════════════════════════════════════════════════════════════════════

Collection.objects.filter(user=user, name="Research Engine API").delete()

col_research = Collection.objects.create(
    user=user, workspace=ws,
    name="Research Engine API",
    description="Academic research APIs - books, papers, citations, authors"
)

research_requests = [
    {
        "name":   "Book Search - Machine Learning",
        "method": "GET",
        "url":    "https://openlibrary.org/search.json?q=machine+learning&limit=10&fields=title,author_name,first_publish_year,subject",
    },
    {
        "name":   "Book Search - Artificial Intelligence",
        "method": "GET",
        "url":    "https://openlibrary.org/search.json?q=artificial+intelligence&limit=10&fields=title,author_name,first_publish_year",
    },
    {
        "name":   "Author Search - Alan Turing",
        "method": "GET",
        "url":    "https://openlibrary.org/search/authors.json?q=alan+turing",
    },
    {
        "name":   "Author Search - Albert Einstein",
        "method": "GET",
        "url":    "https://openlibrary.org/search/authors.json?q=einstein",
    },
    {
        "name":   "Subject Browse - Deep Learning",
        "method": "GET",
        "url":    "https://openlibrary.org/subjects/deep_learning.json?limit=10",
    },
    {
        "name":   "arXiv Search - Neural Networks (recent)",
        "method": "GET",
        "url":    "https://export.arxiv.org/api/query?search_query=ti:neural+networks&start=0&max_results=5&sortBy=submittedDate&sortOrder=descending",
    },
    {
        "name":   "arXiv Search - Transformer Models",
        "method": "GET",
        "url":    "https://export.arxiv.org/api/query?search_query=ti:transformer&start=0&max_results=5&sortBy=submittedDate&sortOrder=descending",
    },
    {
        "name":   "DOI Lookup - Deep Learning (LeCun et al.)",
        "method": "GET",
        "url":    "https://api.crossref.org/works/10.1038/nature14539",
    },
    {
        "name":   "CrossRef Journal Search - Nature",
        "method": "GET",
        "url":    "https://api.crossref.org/journals?query=nature&rows=5",
    },
    # Request 10 - intentional 404
    {
        "name":   "[FAIL] DOI Lookup - Invalid DOI",
        "method": "GET",
        "url":    "https://api.crossref.org/works/10.99999/this.doi.does.not.exist",
    },
]

for r in research_requests:
    ApiRequest.objects.create(
        user=user,
        collection=col_research,
        name=r["name"],
        method=r.get("method", "GET"),
        url=r["url"],
        body_type="none",
        body_content="",
        auth_type="none",
        auth_config={},
    )

print(f"Collection '{col_research.name}': {col_research.requests.count()} requests.")

# ═══════════════════════════════════════════════════════════════════════════════
# COLLECTION 3 - JSONPlaceholder Demo  (keep the classic one too)
# ═══════════════════════════════════════════════════════════════════════════════

Collection.objects.filter(user=user, name="JSONPlaceholder Demo").delete()

col_json = Collection.objects.create(
    user=user, workspace=ws,
    name="JSONPlaceholder Demo",
    description="Free fake REST API for quick testing"
)

json_requests = [
    {"name": "List All Users",     "method": "GET",    "url": "https://jsonplaceholder.typicode.com/users"},
    {"name": "Get User by ID",     "method": "GET",    "url": "https://jsonplaceholder.typicode.com/users/1"},
    {"name": "List All Posts",     "method": "GET",    "url": "https://jsonplaceholder.typicode.com/posts"},
    {"name": "Get Post by ID",     "method": "GET",    "url": "https://jsonplaceholder.typicode.com/posts/1"},
    {"name": "Get Post Comments",  "method": "GET",    "url": "https://jsonplaceholder.typicode.com/posts/1/comments"},
    {"name": "Create New Post",    "method": "POST",   "url": "https://jsonplaceholder.typicode.com/posts",
     "body_type": "json", "body_content": '{"title": "PocketOps Test", "body": "Hello from PocketOps!", "userId": 1}'},
    {"name": "Update Post (PUT)",  "method": "PUT",    "url": "https://jsonplaceholder.typicode.com/posts/1",
     "body_type": "json", "body_content": '{"id": 1, "title": "Updated Title", "body": "Updated body.", "userId": 1}'},
    {"name": "Patch Post Title",   "method": "PATCH",  "url": "https://jsonplaceholder.typicode.com/posts/1",
     "body_type": "json", "body_content": '{"title": "Patched Title"}'},
    {"name": "Delete Post",        "method": "DELETE", "url": "https://jsonplaceholder.typicode.com/posts/1"},
    {"name": "List All Todos",     "method": "GET",    "url": "https://jsonplaceholder.typicode.com/todos?userId=1"},
]

for r in json_requests:
    ApiRequest.objects.create(
        user=user, collection=col_json,
        name=r["name"], method=r["method"], url=r["url"],
        body_type=r.get("body_type", "none"),
        body_content=r.get("body_content", ""),
        auth_type="none", auth_config={},
    )
print(f"Collection '{col_json.name}': {col_json.requests.count()} requests.")

# ── History entries ────────────────────────────────────────────────────────────
# Wipe old history for this workspace first
RequestHistory.objects.filter(user=user, workspace=ws).delete()

history_entries = [
    {"method": "GET",    "url": "https://disease.sh/v3/covid-19/all",
     "status_code": 200, "status_text": "OK",        "ms": 134},
    {"method": "GET",    "url": "https://disease.sh/v3/covid-19/countries/india",
     "status_code": 200, "status_text": "OK",        "ms": 189},
    {"method": "GET",    "url": "https://rxnav.nlm.nih.gov/REST/drugs.json?name=aspirin",
     "status_code": 200, "status_text": "OK",        "ms": 210},
    {"method": "GET",    "url": "https://openlibrary.org/search.json?q=machine+learning",
     "status_code": 200, "status_text": "OK",        "ms": 320},
    {"method": "GET",    "url": "https://export.arxiv.org/api/query?search_query=ti:neural+networks",
     "status_code": 200, "status_text": "OK",        "ms": 455},
    {"method": "GET",    "url": "https://api.crossref.org/works/10.1038/nature14539",
     "status_code": 200, "status_text": "OK",        "ms": 280},
    {"method": "GET",    "url": "https://jsonplaceholder.typicode.com/users",
     "status_code": 200, "status_text": "OK",        "ms": 95},
    {"method": "POST",   "url": "https://jsonplaceholder.typicode.com/posts",
     "status_code": 201, "status_text": "Created",   "ms": 143},
    # 2 failures for health monitor
    {"method": "GET",    "url": "https://disease.sh/v3/covid-19/patient/P-00123",
     "status_code": 404, "status_text": "Not Found", "ms": 98},
    {"method": "GET",    "url": "https://api.crossref.org/works/10.99999/does.not.exist",
     "status_code": 404, "status_text": "Not Found", "ms": 112},
]

for h in history_entries:
    RequestHistory.objects.create(
        user=user, workspace=ws,
        method=h["method"], url=h["url"], resolved_url=h["url"],
        status_code=h["status_code"], status_text=h["status_text"],
        execution_time_ms=h["ms"], response_size_bytes=512,
        response_body="[seeded history entry]",
    )

ok   = RequestHistory.objects.filter(user=user, workspace=ws, status_code__gte=200, status_code__lt=300).count()
fail = RequestHistory.objects.filter(user=user, workspace=ws).exclude(status_code__gte=200, status_code__lt=300).count()
print(f"History: {ok + fail} entries ({ok} ok, {fail} failed)")

# ── Bug reports ────────────────────────────────────────────────────────────────
if BugReport.objects.filter(user=user).count() == 0:
    bugs = [
        {
            "title":       "Response body truncated for large payloads",
            "description": "When an API returns more than 500KB the response panel shows partial content only.",
            "category":    "RESPONSE",
            "priority":    "HIGH",
        },
        {
            "title":       "{{TOKEN}} not substituting in URL path segments",
            "description": "Environment variables inside URL path segments are not replaced before the request fires. Query params work fine.",
            "category":    "ENVIRONMENT",
            "priority":    "CRITICAL",
        },
        {
            "title":       "arXiv response shows raw XML - no formatting",
            "description": "arXiv returns Atom XML. The response viewer shows raw XML without any formatting hint.",
            "category":    "RESPONSE",
            "priority":    "MEDIUM",
        },
    ]
    for b in bugs:
        BugReport.objects.create(user=user, **b)
    print(f"Bug reports: {len(bugs)} created.")
else:
    print(f"Bug reports: {BugReport.objects.filter(user=user).count()} already exist.")

# ── Final summary ──────────────────────────────────────────────────────────────
print("\n=== Seed complete for user: atharva ===")
print(f"Workspace  : {ws.name} (id={ws.id})")
for col in Collection.objects.filter(user=user, workspace=ws).order_by('name'):
    print(f"Collection : {col.name} ({col.requests.count()} requests)")
print(f"History    : {RequestHistory.objects.filter(user=user).count()} entries")
print(f"Bugs       : {BugReport.objects.filter(user=user).count()} reports")
print(f"\nOpen http://127.0.0.1:3000  and hard-refresh (Ctrl+Shift+R)")
