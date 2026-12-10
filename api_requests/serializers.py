from rest_framework import serializers

from .models import ApiRequest


class ApiRequestSerializer(serializers.ModelSerializer):
    collection_name = serializers.CharField(source="collection.name", read_only=True)

    class Meta:
        model = ApiRequest
        fields = [
            "id",
            "collection",
            "collection_name",
            "name",
            "method",
            "url",
            "query_params",
            "headers",
            "auth_type",
            "auth_config",
            "body_type",
            "body_content",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Request name cannot be empty.")
        return value

    def validate_collection(self, collection):
        request = self.context.get("request")
        if request and collection.user != request.user:
            raise serializers.ValidationError("Invalid collection.")
        return collection
