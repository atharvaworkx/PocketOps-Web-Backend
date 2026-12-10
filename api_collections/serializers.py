from rest_framework import serializers

from api_requests.models import ApiRequest

from .models import Collection


class CollectionRequestSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApiRequest
        fields = ["id", "name", "method", "url", "collection", "updated_at"]


class CollectionSerializer(serializers.ModelSerializer):
    requests = CollectionRequestSummarySerializer(many=True, read_only=True)

    class Meta:
        model = Collection
        fields = [
            "id",
            "workspace",
            "name",
            "description",
            "requests",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Collection name cannot be empty.")
        return value

    def validate_workspace(self, workspace):
        request = self.context.get("request")
        if request and workspace.user != request.user:
            raise serializers.ValidationError("Invalid workspace.")
        return workspace
