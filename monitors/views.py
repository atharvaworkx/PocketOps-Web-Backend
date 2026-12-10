from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .checker import run_monitor_check
from .models import Monitor, MonitorCheckRun
from .serializers import MonitorCheckRunSerializer, MonitorSerializer


class MonitorViewSet(viewsets.ModelViewSet):
    serializer_class = MonitorSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Monitor.objects.filter(user=self.request.user).select_related("collection")

    def perform_create(self, serializer):
        # Ensure the collection belongs to this user
        collection = serializer.validated_data.get("collection")
        if collection.user != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You do not own this collection.")
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="run")
    def run_now(self, request, pk=None):
        """Trigger an immediate check for this monitor."""
        monitor = self.get_object()
        run = run_monitor_check(monitor)
        return Response(MonitorCheckRunSerializer(run).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        """Return the last 20 check runs for this monitor."""
        monitor = self.get_object()
        runs = monitor.check_runs.prefetch_related("results")[:20]
        return Response(MonitorCheckRunSerializer(runs, many=True).data)

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        """
        Returns a quick health summary across all monitors for the
        logged-in user — useful for a dashboard widget.
        """
        monitors = self.get_queryset()
        data = []
        for m in monitors:
            last_run = m.check_runs.first()
            data.append({
                "id": m.id,
                "name": m.name,
                "collection": m.collection.name,
                "is_active": m.is_active,
                "last_checked_at": m.last_checked_at,
                "last_run_passed": last_run.passed if last_run else None,
                "last_run_failed": last_run.failed if last_run else None,
                "last_run_total": last_run.total_requests if last_run else None,
                "status": (
                    "never_run" if not last_run
                    else "healthy" if last_run.failed == 0
                    else "degraded" if last_run.failed < last_run.total_requests
                    else "down"
                ),
            })
        return Response(data)
