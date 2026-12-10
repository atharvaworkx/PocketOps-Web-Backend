from rest_framework import serializers

from .models import RequestHistory


class RequestHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RequestHistory
        fields = [
            "id",
            "workspace",
            "method",
            "url",
            "resolved_url",
            "status_code",
            "status_text",
            "execution_time_ms",
            "response_size_bytes",
            "query_params",
            "headers",
            "auth_type",
            "body_type",
            "body_content",
            "response_headers",
            "response_body",
            "error_message",
            "created_at",
        ]
        read_only_fields = fields
