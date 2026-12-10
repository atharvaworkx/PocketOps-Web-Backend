from rest_framework import serializers

from .models import Monitor, MonitorCheckRun, MonitorResult


class MonitorResultSerializer(serializers.ModelSerializer):
    failure_reason_display = serializers.CharField(
        source="get_failure_reason_display", read_only=True
    )

    class Meta:
        model = MonitorResult
        fields = [
            "id",
            "request_name",
            "method",
            "url",
            "status_code",
            "is_up",
            "failure_reason",
            "failure_reason_display",
            "failure_detail",
            "execution_time_ms",
            "checked_at",
        ]


class MonitorCheckRunSerializer(serializers.ModelSerializer):
    results = MonitorResultSerializer(many=True, read_only=True)

    class Meta:
        model = MonitorCheckRun
        fields = [
            "id",
            "started_at",
            "finished_at",
            "total_requests",
            "passed",
            "failed",
            "results",
        ]


class MonitorSerializer(serializers.ModelSerializer):
    collection_name = serializers.CharField(source="collection.name", read_only=True)
    last_run = serializers.SerializerMethodField()

    class Meta:
        model = Monitor
        fields = [
            "id",
            "name",
            "collection",
            "collection_name",
            "access_token",
            "check_interval_minutes",
            "is_active",
            "last_checked_at",
            "last_run",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["last_checked_at", "created_at", "updated_at"]

    def get_last_run(self, obj):
        run = obj.check_runs.first()
        if not run:
            return None
        return MonitorCheckRunSerializer(run).data
