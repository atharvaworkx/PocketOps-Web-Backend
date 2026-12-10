from rest_framework import serializers

from .models import Environment, EnvironmentVariable


class EnvironmentVariableSerializer(serializers.ModelSerializer):
    class Meta:
        model = EnvironmentVariable
        fields = ["id", "key", "value", "enabled"]
        read_only_fields = ["id"]


class EnvironmentSerializer(serializers.ModelSerializer):
    variables = EnvironmentVariableSerializer(many=True, required=False)

    class Meta:
        model = Environment
        fields = [
            "id",
            "workspace",
            "name",
            "is_active",
            "variables",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Environment name cannot be empty.")
        return value

    def validate_workspace(self, workspace):
        request = self.context.get("request")
        if request and workspace.user != request.user:
            raise serializers.ValidationError("Invalid workspace.")
        return workspace

    def _sync_variables(self, environment, variables_data):
        environment.variables.all().delete()
        objs = [
            EnvironmentVariable(
                environment=environment,
                key=item["key"].strip(),
                value=item.get("value", ""),
                enabled=item.get("enabled", True),
            )
            for item in variables_data
            if item.get("key", "").strip()
        ]
        if objs:
            EnvironmentVariable.objects.bulk_create(objs)

    def create(self, validated_data):
        variables_data = validated_data.pop("variables", [])
        if validated_data.get("is_active"):
            Environment.objects.filter(
                workspace=validated_data["workspace"], user=validated_data["user"]
            ).update(is_active=False)
        environment = Environment.objects.create(**validated_data)
        self._sync_variables(environment, variables_data)
        return environment

    def update(self, instance, validated_data):
        variables_data = validated_data.pop("variables", None)
        if validated_data.get("is_active"):
            Environment.objects.filter(
                workspace=instance.workspace, user=instance.user
            ).exclude(pk=instance.pk).update(is_active=False)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        if variables_data is not None:
            self._sync_variables(instance, variables_data)
        return instance
