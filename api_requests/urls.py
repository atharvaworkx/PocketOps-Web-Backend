from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ApiRequestViewSet

router = DefaultRouter()
router.register("", ApiRequestViewSet, basename="api-request")

urlpatterns = [
    path("", include(router.urls)),
]
