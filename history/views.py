from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import RequestHistory
from .serializers import RequestHistorySerializer


class RequestHistoryViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = RequestHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = RequestHistory.objects.filter(user=self.request.user)
        params = self.request.query_params

        workspace_id = params.get("workspace")
        if workspace_id:
            qs = qs.filter(workspace_id=workspace_id)

        method = params.get("method", "").strip().upper()
        if method:
            qs = qs.filter(method=method)

        status_group = params.get("status", "").strip().lower()
        if status_group == "2xx":
            qs = qs.filter(status_code__gte=200, status_code__lt=300)
        elif status_group == "3xx":
            qs = qs.filter(status_code__gte=300, status_code__lt=400)
        elif status_group == "4xx":
            qs = qs.filter(status_code__gte=400, status_code__lt=500)
        elif status_group == "5xx":
            qs = qs.filter(status_code__gte=500, status_code__lt=600)
        elif status_group == "error":
            qs = qs.filter(status_code__isnull=True)

        date_str = params.get("date", "").strip()
        if date_str:
            qs = qs.filter(created_at__date=date_str)

        search = params.get("search", "").strip()
        if search:
            qs = qs.filter(url__icontains=search)

        # Limit list results to 100 entries; slicing is applied only for list actions
        # so that retrieve (detail) can still filter by pk.
        if self.action == "list":
            return qs[:100]
        return qs

    @action(detail=False, methods=["delete"], url_path="clear")
    def clear(self, request):
        qs = RequestHistory.objects.filter(user=request.user)
        workspace_id = request.query_params.get("workspace")
        if workspace_id:
            qs = qs.filter(workspace_id=workspace_id)
        deleted_count, _ = qs.delete()
        return Response({"deleted": deleted_count})
