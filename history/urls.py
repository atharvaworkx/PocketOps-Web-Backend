from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import RequestHistoryViewSet

router = DefaultRouter()
router.register("", RequestHistoryViewSet, basename="history")

urlpatterns = [
    path("", include(router.urls)),
]
