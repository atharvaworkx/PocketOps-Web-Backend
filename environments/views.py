from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Environment
from .serializers import EnvironmentSerializer


class EnvironmentViewSet(viewsets.ModelViewSet):
    serializer_class = EnvironmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Environment.objects.filter(user=self.request.user).prefetch_related("variables")
        workspace_id = self.request.query_params.get("workspace")
        if workspace_id:
            qs = qs.filter(workspace_id=workspace_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="activate")
    def activate(self, request, pk=None):
        env = self.get_object()
        Environment.objects.filter(workspace=env.workspace, user=request.user).update(
            is_active=False
        )
        env.is_active = True
        env.save(update_fields=["is_active"])
        return Response(self.get_serializer(env).data)

    @action(detail=False, methods=["post"], url_path="deactivate-all")
    def deactivate_all(self, request):
        workspace_id = request.data.get("workspace")
        qs = Environment.objects.filter(user=request.user)
        if workspace_id:
            qs = qs.filter(workspace_id=workspace_id)
        qs.update(is_active=False)
        return Response({"message": "No environment active."})
