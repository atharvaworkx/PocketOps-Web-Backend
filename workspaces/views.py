from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from api_collections.models import Collection
from api_requests.models import ApiRequest
from bugs.models import BugReport
from bugs.serializers import BugReportSerializer
from history.models import RequestHistory
from history.serializers import RequestHistorySerializer

from .models import Workspace
from .serializers import WorkspaceSerializer


class WorkspaceViewSet(viewsets.ModelViewSet):
    serializer_class = WorkspaceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Workspace.objects.filter(user=self.request.user)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        # Ensure every user always has at least one workspace
        if not queryset.exists():
            Workspace.objects.create(
                user=request.user,
                name="Personal Workspace",
                description="Default workspace for API testing",
            )
            queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        if self.get_queryset().count() <= 1:
            return Response(
                {"detail": "You cannot delete your last remaining workspace."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["get"], url_path="dashboard")
    def dashboard(self, request, pk=None):
        workspace = self.get_object()
        collections_qs = Collection.objects.filter(workspace=workspace, user=request.user)
        requests_qs = ApiRequest.objects.filter(collection__workspace=workspace, user=request.user)
        history_qs = RequestHistory.objects.filter(workspace=workspace, user=request.user)[:8]
        recent_requests_qs = requests_qs.order_by("-updated_at")[:6]
        bugs_qs = BugReport.objects.filter(user=request.user)[:5]

        return Response(
            {
                "workspace": WorkspaceSerializer(workspace).data,
                "stats": {
                    "total_collections": collections_qs.count(),
                    "total_requests": requests_qs.count(),
                    "total_history": RequestHistory.objects.filter(
                        workspace=workspace, user=request.user
                    ).count(),
                    "open_bugs": BugReport.objects.filter(
                        user=request.user, status__in=["OPEN", "IN_PROGRESS"]
                    ).count(),
                },
                "recent_requests": [
                    {
                        "id": r.id,
                        "name": r.name,
                        "method": r.method,
                        "url": r.url,
                        "collection_id": r.collection_id,
                        "collection_name": r.collection.name,
                        "updated_at": r.updated_at,
                    }
                    for r in recent_requests_qs
                ],
                "recent_activity": RequestHistorySerializer(history_qs, many=True).data,
                "recent_bugs": BugReportSerializer(bugs_qs, many=True).data,
            }
        )
