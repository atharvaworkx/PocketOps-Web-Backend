"""
Seed demo data: demo user + two collections (HealthTrack API, Research Engine API).
Each collection has 10 saved requests; 1 request in each collection intentionally fails.
Run: python seed_demo.py
Re-runnable - uses get_or_create throughout.
"""
import os, sys, django, json

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.models import User
from workspaces.models import Workspace
from api_collections.models import Collection
from api_requests.models import ApiRequest
from environments.models import Environment, EnvironmentVariable
from bugs.models import BugReport
from history.models import RequestHistory

# ── Demo user ──────────────────────────────────────────────────────────────────
USERNAME = "demo"
EMAIL    = "demo@pocketops.dev"
PASSWORD = "Demo@1234"

user, created = User.objects.get_or_create(username=USERNAME, defaults={
    "email": EMAIL, "first_name": "Demo", "last_name": "User"
})
if created:
    user.set_password(PASSWORD)
    user.save()
    print(f"[+] Created user: {USERNAME} / {PASSWORD}")
else:
    print(f"[~] User already exists: {USERNAME}")

# ── Workspace ──────────────────────────────────────────────────────────────────
ws, _ = Workspace.objects.get_or_create(
    user=user, name="Personal Workspace",
    defaults={"description": "Default workspace for API testing"}
)

# ── Environments ───────────────────────────────────────────────────────────────
dev_env, _ = Environment.objects.get_or_create(
    user=user, workspace=ws, name="Development",
    defaults={"is_active": True}
)
for key, val in [
    ("HEALTH_API",    "https://disease.sh/v3"),
    ("RESEARCH_API",  "https://openlibrary.org"),
    ("RX_API",        "https://rxnav.nlm.nih.gov/REST"),
    ("CLINICAL_API",  "https://clinicaltables.nlm.nih.gov/api"),
]:
    EnvironmentVariable.objects.get_or_create(
        environment=dev_env, key=key, defaults={"value": val, "enabled": True}
    )
print("[+] Environments seeded.")

# ═══════════════════════════════════════════════════════════════════════════════
# COLLECTION 1 - HealthTrack API
# Real public health APIs - no auth required.
# APIs used:
#   disease.sh      - COVID-19 stats (no key)
#   rxnav.nlm.nih.gov - drug lookup by NIH RxNav (no key)
#   clinicaltables.nlm.nih.gov - condition/symptom search by NLM (no key)
#
# Intentional failure: request #10 hits a non-existent endpoint → 404
# ═══════════════════════════════════════════════════════════════════════════════
col_health, _ = Collection.objects.get_or_create(
    user=user, workspace=ws,
    name="HealthTrack API",
    defaults={"description": "Public healthcare APIs - disease stats, drug lookup, clinical conditions"}
)

health_requests = [
    # 1 - Global COVID-19 summary
    {
        "name":        "Global COVID-19 Summary",
        "method":      "GET",
        "url":         "https://disease.sh/v3/covid-19/all",
        "body_type":   "none",
        "description": "Returns worldwide COVID-19 case totals, deaths, recoveries and active cases.",
    },
    # 2 - COVID stats by country (India)
    {
        "name":        "COVID Stats - India",
        "method":      "GET",
        "url":         "https://disease.sh/v3/covid-19/countries/india",
        "body_type":   "none",
        "description": "Returns COVID-19 statistics for India specifically.",
    },
    # 3 - COVID stats by country (USA)
    {
        "name":        "COVID Stats - United States",
        "method":      "GET",
        "url":         "https://disease.sh/v3/covid-19/countries/usa",
        "body_type":   "none",
    },
    # 4 - Historical COVID trends (last 7 days)
    {
        "name":        "COVID Historical Trend (7 days)",
        "method":      "GET",
        "url":         "https://disease.sh/v3/covid-19/historical/all?lastdays=7",
        "body_type":   "none",
        "description": "Returns daily case/death/recovery counts for the last 7 days globally.",
    },
    # 5 - COVID stats for all continents
    {
        "name":        "COVID Stats by Continent",
        "method":      "GET",
        "url":         "https://disease.sh/v3/covid-19/continents",
        "body_type":   "none",
    },
    # 6 - Drug lookup: aspirin (NIH RxNav)
    {
        "name":        "Drug Lookup - Aspirin",
        "method":      "GET",
        "url":         "https://rxnav.nlm.nih.gov/REST/drugs.json?name=aspirin",
        "body_type":   "none",
        "description": "NIH RxNav: returns all RxNorm concept groups for aspirin.",
    },
    # 7 - Drug lookup: metformin (diabetes drug)
    {
        "name":        "Drug Lookup - Metformin",
        "method":      "GET",
        "url":         "https://rxnav.nlm.nih.gov/REST/drugs.json?name=metformin",
        "body_type":   "none",
        "description": "NIH RxNav: returns concept data for metformin (Type 2 diabetes).",
    },
    # 8 - Drug interaction check: aspirin + warfarin
    {
        "name":        "Drug Interaction - Aspirin + Warfarin",
        "method":      "GET",
        "url":         "https://rxnav.nlm.nih.gov/REST/interaction/list.json?rxcuis=1191+11289",
        "body_type":   "none",
        "description": "RxNav interaction endpoint. RxCUI 1191=aspirin, 11289=warfarin.",
    },
    # 9 - Clinical condition search: diabetes (NLM)
    {
        "name":        "Condition Search - Diabetes",
        "method":      "GET",
        "url":         "https://clinicaltables.nlm.nih.gov/api/conditions/v3/search?terms=diabetes&maxList=10",
        "body_type":   "none",
        "description": "NLM clinical tables: searches ICD-10 conditions matching 'diabetes'.",
    },
    # 10 - INTENTIONAL FAILURE: endpoint does not exist → 404
    {
        "name":        "[FAIL] Patient Record Lookup (Fails - 404)",
        "method":      "GET",
        "url":         "https://disease.sh/v3/covid-19/patient/P-00123",
        "body_type":   "none",
        "description": "This endpoint does not exist on disease.sh. Demonstrates a 404 failure response.",
    },
]

for r in health_requests:
    ApiRequest.objects.get_or_create(
        user=user, collection=col_health, name=r["name"],
        defaults={
            "method":       r.get("method", "GET"),
            "url":          r["url"],
            "body_type":    r.get("body_type", "none"),
            "body_content": r.get("body_content", ""),
            "auth_type":    r.get("auth_type", "none"),
            "auth_config":  r.get("auth_config", {}),
            "query_params": r.get("query_params", []),
        }
    )
print(f"[+] Collection '{col_health.name}' - {col_health.requests.count()} requests.")

# ═══════════════════════════════════════════════════════════════════════════════
# COLLECTION 2 - Research Engine API
# Real public research/library APIs - no auth required.
# APIs used:
#   openlibrary.org  - book/author/subject search (Internet Archive)
#   arxiv.org        - academic paper search via Atom feed
#   crossref.org     - DOI metadata, citation counts
#
# Intentional failure: request #10 hits a bad DOI → 404
# ═══════════════════════════════════════════════════════════════════════════════
col_research, _ = Collection.objects.get_or_create(
    user=user, workspace=ws,
    name="Research Engine API",
    defaults={"description": "Academic research APIs - books, papers, citations, authors"}
)

research_requests = [
    # 1 - Search books: machine learning
    {
        "name":   "Book Search - Machine Learning",
        "method": "GET",
        "url":    "https://openlibrary.org/search.json?q=machine+learning&limit=10&fields=title,author_name,first_publish_year,subject",
        "description": "Open Library: returns top 10 books on machine learning with subjects.",
    },
    # 2 - Search books: artificial intelligence
    {
        "name":   "Book Search - Artificial Intelligence",
        "method": "GET",
        "url":    "https://openlibrary.org/search.json?q=artificial+intelligence&limit=10&fields=title,author_name,first_publish_year",
    },
    # 3 - Author search: Alan Turing
    {
        "name":   "Author Search - Alan Turing",
        "method": "GET",
        "url":    "https://openlibrary.org/search/authors.json?q=alan+turing",
        "description": "Returns author profile data for Alan Turing from Open Library.",
    },
    # 4 - Author search: Einstein
    {
        "name":   "Author Search - Albert Einstein",
        "method": "GET",
        "url":    "https://openlibrary.org/search/authors.json?q=einstein",
    },
    # 5 - Subject search: deep learning
    {
        "name":   "Subject Browse - Deep Learning",
        "method": "GET",
        "url":    "https://openlibrary.org/subjects/deep_learning.json?limit=10",
        "description": "Returns books catalogued under the 'deep learning' subject on Open Library.",
    },
    # 6 - ArXiv paper search: neural networks (Atom XML → plain text)
    {
        "name":   "arXiv Search - Neural Networks (recent)",
        "method": "GET",
        "url":    "https://export.arxiv.org/api/query?search_query=ti:neural+networks&start=0&max_results=5&sortBy=submittedDate&sortOrder=descending",
        "description": "arXiv public API: returns 5 most recent papers with 'neural networks' in title.",
    },
    # 7 - ArXiv paper search: transformer models
    {
        "name":   "arXiv Search - Transformer Models",
        "method": "GET",
        "url":    "https://export.arxiv.org/api/query?search_query=ti:transformer&start=0&max_results=5&sortBy=submittedDate&sortOrder=descending",
    },
    # 8 - CrossRef DOI lookup: LeCun, Bengio, Hinton - Deep Learning (Nature 2015)
    {
        "name":   "DOI Lookup - Deep Learning (LeCun et al.)",
        "method": "GET",
        "url":    "https://api.crossref.org/works/10.1038/nature14539",
        "description": "CrossRef metadata for 'Deep learning' - LeCun, Bengio, Hinton, Nature 2015. 80k+ citations.",
    },
    # 9 - CrossRef journal search: Nature
    {
        "name":   "CrossRef Journal Search - Nature",
        "method": "GET",
        "url":    "https://api.crossref.org/journals?query=nature&rows=5",
        "description": "CrossRef: returns journal metadata for publications matching 'nature'.",
    },
    # 10 - INTENTIONAL FAILURE: bad DOI → 404
    {
        "name":   "[FAIL] DOI Lookup - Invalid DOI (Fails - 404)",
        "method": "GET",
        "url":    "https://api.crossref.org/works/10.99999/this.doi.does.not.exist",
        "description": "Intentional failure. CrossRef returns 404 for a non-existent DOI.",
    },
]

for r in research_requests:
    ApiRequest.objects.get_or_create(
        user=user, collection=col_research, name=r["name"],
        defaults={
            "method":       r.get("method", "GET"),
            "url":          r["url"],
            "body_type":    r.get("body_type", "none"),
            "body_content": r.get("body_content", ""),
            "auth_type":    "none",
            "auth_config":  {},
        }
    )
print(f"[+] Collection '{col_research.name}' - {col_research.requests.count()} requests.")

# ── History entries (mixed success/failure for health monitor) ─────────────────
existing = RequestHistory.objects.filter(user=user, workspace=ws).count()
if existing < 10:
    history_data = [
        {"method": "GET", "url": "https://disease.sh/v3/covid-19/all",
         "status_code": 200, "status_text": "OK", "execution_time_ms": 134,
         "response_body": '{"cases":704753890,"deaths":7010681}'},
        {"method": "GET", "url": "https://disease.sh/v3/covid-19/countries/india",
         "status_code": 200, "status_text": "OK", "execution_time_ms": 189,
         "response_body": '{"country":"India","cases":45035393}'},
        {"method": "GET", "url": "https://rxnav.nlm.nih.gov/REST/drugs.json?name=aspirin",
         "status_code": 200, "status_text": "OK", "execution_time_ms": 210,
         "response_body": '{"drugGroup":{"name":null}}'},
        {"method": "GET", "url": "https://openlibrary.org/search.json?q=machine+learning",
         "status_code": 200, "status_text": "OK", "execution_time_ms": 320,
         "response_body": '{"numFound":7394}'},
        {"method": "GET", "url": "https://export.arxiv.org/api/query?search_query=ti:neural+networks",
         "status_code": 200, "status_text": "OK", "execution_time_ms": 455,
         "response_body": '<?xml version="1.0"?>'},
        {"method": "GET", "url": "https://api.crossref.org/works/10.1038/nature14539",
         "status_code": 200, "status_text": "OK", "execution_time_ms": 280,
         "response_body": '{"status":"ok","message-type":"work","message":{"title":["Deep learning"]}}'},
        {"method": "GET", "url": "https://clinicaltables.nlm.nih.gov/api/conditions/v3/search?terms=diabetes",
         "status_code": 200, "status_text": "OK", "execution_time_ms": 160,
         "response_body": '[21,["2143","10180"]]'},
        {"method": "GET", "url": "https://disease.sh/v3/covid-19/patient/P-00123",
         "status_code": 404, "status_text": "Not Found", "execution_time_ms": 98,
         "response_body": '{"message":"Not found"}',
         "error_message": ""},
        {"method": "GET", "url": "https://api.crossref.org/works/10.99999/this.doi.does.not.exist",
         "status_code": 404, "status_text": "Not Found", "execution_time_ms": 112,
         "response_body": '{"status":"failed","message-type":"route-not-found"}',
         "error_message": ""},
        {"method": "GET", "url": "https://openlibrary.org/subjects/deep_learning.json",
         "status_code": 200, "status_text": "OK", "execution_time_ms": 390,
         "response_body": '{"name":"deep learning","work_count":87}'},
    ]
    for h in history_data:
        RequestHistory.objects.create(
            user=user, workspace=ws,
            method=h["method"], url=h["url"], resolved_url=h["url"],
            status_code=h["status_code"], status_text=h["status_text"],
            execution_time_ms=h["execution_time_ms"],
            response_size_bytes=len(h.get("response_body", "")),
            response_body=h.get("response_body", ""),
            error_message=h.get("error_message", ""),
        )
    print(f"[+] {len(history_data)} history entries seeded.")
else:
    print(f"[~] History already has {existing} entries, skipping.")

# ── Bug reports ────────────────────────────────────────────────────────────────
if BugReport.objects.filter(user=user).count() < 3:
    bugs = [
        {
            "title":       "Response body truncated for large payloads",
            "description": "When an API returns more than 500 KB the response panel shows partial content only.",
            "category":    "RESPONSE",
            "priority":    "HIGH",
        },
        {
            "title":       "{{TOKEN}} variable not substituting in URL path",
            "description": "Environment variables inside URL path segments (not query params) are not replaced before the request fires.",
            "category":    "ENVIRONMENT",
            "priority":    "CRITICAL",
        },
        {
            "title":       "arXiv response shows raw XML instead of formatted JSON",
            "description": "arXiv returns Atom XML. The response viewer shows raw XML without formatting. Expected: pretty-print or a note that the response is XML.",
            "category":    "RESPONSE",
            "priority":    "MEDIUM",
        },
    ]
    for b in bugs:
        BugReport.objects.create(user=user, **b)
    print("[+] Bug reports seeded.")
else:
    print(f"[~] Bug reports already exist, skipping.")

print("\n✅  Seed complete.")
print(f"   Username : {USERNAME}")
print(f"   Password : {PASSWORD}")
print(f"   Frontend : http://127.0.0.1:3000/login.html")
print(f"   Backend  : http://127.0.0.1:8000/")
