from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from environments.models import Environment
from history.models import RequestHistory
from workspaces.models import Workspace

from .executor import execute_http_request
from .models import ApiRequest
from .serializers import ApiRequestSerializer


class ApiRequestViewSet(viewsets.ModelViewSet):
    serializer_class = ApiRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = ApiRequest.objects.filter(user=self.request.user).select_related("collection")
        collection_id = self.request.query_params.get("collection")
        if collection_id:
            qs = qs.filter(collection_id=collection_id)
        workspace_id = self.request.query_params.get("workspace")
        if workspace_id:
            qs = qs.filter(collection__workspace_id=workspace_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=["post"], url_path="execute")
    def execute(self, request):
        data = request.data
        workspace_id = data.get("workspace")
        workspace = None
        if workspace_id:
            workspace = Workspace.objects.filter(id=workspace_id, user=request.user).first()
        if not workspace:
            workspace = Workspace.objects.filter(user=request.user).first()

        # Load environment variables if environment_id is provided or active in workspace
        env_vars = {}
        env_id = data.get("environment_id")
        env = None
        if env_id:
            env = Environment.objects.filter(id=env_id, user=request.user).prefetch_related("variables").first()
        elif workspace:
            env = Environment.objects.filter(
                workspace=workspace, user=request.user, is_active=True
            ).prefetch_related("variables").first()

        if env:
            for var in env.variables.filter(enabled=True):
                env_vars[var.key] = var.value

        result = execute_http_request(data, env_vars=env_vars)
        if "validation_error" in result:
            return Response(
                {"detail": result["validation_error"]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if workspace:
            RequestHistory.objects.create(
                user=request.user,
                workspace=workspace,
                method=(data.get("method") or "GET").upper(),
                url=(data.get("url") or "").strip(),
                resolved_url=result["resolved_url"],
                status_code=result["status_code"],
                status_text=result["status_text"],
                execution_time_ms=result["execution_time_ms"],
                response_size_bytes=result["response_size_bytes"],
                query_params=data.get("query_params") or [],
                headers=data.get("headers") or [],
                auth_type=data.get("auth_type") or "none",
                body_type=data.get("body_type") or "none",
                body_content=data.get("body_content") or "",
                response_headers=result["response_headers"],
                response_body=result["response_body"][:50000],
                error_message=result["error_message"],
            )

        return Response(result)
