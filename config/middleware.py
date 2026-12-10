import os
from django.http import HttpResponse


def _build_allowed_origins():
    """
    Merge the hard-coded dev origins with any extras supplied via env var
    (CORS_ALLOWED_ORIGINS, comma-separated) and the FRONTEND_ORIGIN shortcut.
    """
    origins = {
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:8080",
        "http://localhost:8080",
        # Deployed Vercel frontend
        "https://pocketops-web-ui.vercel.app",
    }

    # FRONTEND_ORIGIN env var (single value, e.g. a custom domain)
    frontend = os.getenv("FRONTEND_ORIGIN", "").strip()
    if frontend:
        origins.add(frontend)

    # CORS_ALLOWED_ORIGINS env var (comma-separated list)
    for o in os.getenv("CORS_ALLOWED_ORIGINS", "").split(","):
        o = o.strip()
        if o:
            origins.add(o)

    return origins


ALLOWED_ORIGINS = _build_allowed_origins()


class SimpleCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.headers.get("Origin", "")
        allowed = origin in ALLOWED_ORIGINS

        if request.method == "OPTIONS" and allowed:
            response = HttpResponse(status=204)
        else:
            response = self.get_response(request)

        if allowed:
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Credentials"] = "true"
            response["Access-Control-Allow-Headers"] = "Content-Type, X-CSRFToken"
            response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response["Vary"] = "Origin"

        return response
