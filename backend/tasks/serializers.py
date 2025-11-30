from datetime import date
from typing import List

from rest_framework import serializers


class TaskSerializer(serializers.Serializer):
    title = serializers.CharField()
    due_date = serializers.DateField()
    estimated_hours = serializers.FloatField()
    importance = serializers.IntegerField(min_value=1, max_value=10)
    dependencies = serializers.ListField(
        child=serializers.CharField(), required=False, allow_empty=True
    )

    def validate_estimated_hours(self, value: float) -> float:
        if value < 0:
            raise serializers.ValidationError("Estimated hours must be >= 0")
        return value

    def validate_dependencies(self, value: List[str]) -> List[str]:
        # Ensure unique, trimmed dependency names
        cleaned = [dep.strip() for dep in value if dep and dep.strip()]
        if len(cleaned) != len(set(cleaned)):
            raise serializers.ValidationError("Dependencies must be unique")
        if len(cleaned) > 50:
            raise serializers.ValidationError("Too many dependencies (max 50)")
        return cleaned

    def validate(self, data):
        # due_date must be today or in the future
        if data.get("due_date") and data["due_date"] < date.today():
            raise serializers.ValidationError({"due_date": "Due date cannot be in the past"})

        # prevent trivial self-dependency
        title = data.get("title")
        deps = data.get("dependencies", []) or []
        if title and any(d.lower() == title.lower() for d in deps):
            raise serializers.ValidationError({"dependencies": "Task cannot depend on itself"})

        return data
