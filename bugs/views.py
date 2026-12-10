from rest_framework import mixins, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from .models import BugReport
from .serializers import BugReportSerializer


class BugReportViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = BugReportSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        qs = BugReport.objects.filter(user=self.request.user)
        params = self.request.query_params

        status_filter = params.get("status", "").strip().upper()
        if status_filter:
            qs = qs.filter(status=status_filter)

        priority_filter = params.get("priority", "").strip().upper()
        if priority_filter:
            qs = qs.filter(priority=priority_filter)

        category_filter = params.get("category", "").strip().upper()
        if category_filter:
            qs = qs.filter(category=category_filter)

        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, status="OPEN")
