from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .checker import run_monitor_check
from .models import Monitor, MonitorCheckRun, Notification
from .serializers import MonitorCheckRunSerializer, MonitorSerializer, NotificationSerializer


class MonitorViewSet(viewsets.ModelViewSet):
    serializer_class   = MonitorSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Monitor.objects.filter(user=self.request.user).select_related("collection")

    def perform_create(self, serializer):
        collection = serializer.validated_data.get("collection")
        if collection.user != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You do not own this collection.")
        serializer.save(user=self.request.user)

    # POST /api/monitors/<id>/run/
    @action(detail=True, methods=["post"], url_path="run")
    def run_now(self, request, pk=None):
        """Trigger an immediate health check and return the full run result."""
        monitor = self.get_object()
        run = run_monitor_check(monitor)
        return Response(MonitorCheckRunSerializer(run).data, status=status.HTTP_200_OK)

    # GET /api/monitors/<id>/history/
    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        """Last 20 check runs for this monitor, with per-request results."""
        monitor = self.get_object()
        runs = monitor.check_runs.prefetch_related("results")[:20]
        return Response(MonitorCheckRunSerializer(runs, many=True).data)

    # GET /api/monitors/summary/
    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        """Quick health summary for the dashboard widget."""
        monitors = self.get_queryset()
        data = []
        for m in monitors:
            last_run = m.check_runs.first()
            data.append({
                "id":               m.id,
                "name":             m.name,
                "collection":       m.collection.name,
                "is_active":        m.is_active,
                "last_checked_at":  m.last_checked_at,
                "last_run_passed":  last_run.passed        if last_run else None,
                "last_run_failed":  last_run.failed        if last_run else None,
                "last_run_total":   last_run.total_requests if last_run else None,
                "status": (
                    "never_run" if not last_run
                    else "healthy"  if last_run.failed == 0
                    else "degraded" if last_run.failed < last_run.total_requests
                    else "down"
                ),
            })
        return Response(data)

    # GET  /api/monitors/notifications/
    # Returns all unread notifications for the logged-in user (newest first).
    # Pass ?all=1 to include read ones too.
    @action(detail=False, methods=["get"], url_path="notifications")
    def notifications(self, request):
        qs = Notification.objects.filter(user=request.user)
        if request.query_params.get("all") != "1":
            qs = qs.filter(is_read=False)
        return Response(NotificationSerializer(qs[:50], many=True).data)

    # POST /api/monitors/notifications/mark_read/
    # Body: {"ids": [1, 2, 3]}  — or omit ids to mark ALL as read
    @action(detail=False, methods=["post"], url_path="notifications/mark_read")
    def mark_notifications_read(self, request):
        ids = request.data.get("ids")
        qs  = Notification.objects.filter(user=request.user, is_read=False)
        if ids:
            qs = qs.filter(pk__in=ids)
        updated = qs.update(is_read=True)
        return Response({"marked_read": updated})

    # GET /api/monitors/notifications/count/
    # Returns the unread count for the bell badge.
    @action(detail=False, methods=["get"], url_path="notifications/count")
    def notification_count(self, request):
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return Response({"unread": count})
