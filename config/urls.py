from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_root(request):
    return JsonResponse({"service": "PocketOps Backend API", "status": "running"})


urlpatterns = [
    path("", api_root, name="api-root"),
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/workspaces/", include("workspaces.urls")),
    path("api/collections/", include("api_collections.urls")),
    path("api/requests/", include("api_requests.urls")),
    path("api/environments/", include("environments.urls")),
    path("api/history/", include("history.urls")),
    path("api/bugs/", include("bugs.urls")),
    path("api/monitors/", include("monitors.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
