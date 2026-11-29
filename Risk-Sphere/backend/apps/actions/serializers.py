from rest_framework import serializers

from apps.audits.models import Finding
from apps.core.serializers import TenantReferenceValidationMixin, choice_list, ensure_tenant_user
from apps.documents.models import Document
from apps.incidents.models import ControlFailure, Incident

from .models import CorrectiveAction, CorrectiveActionPriority, CorrectiveActionStatus


class CorrectiveActionSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    source_type = serializers.SerializerMethodField()
    source_title = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()
    priority_choices = serializers.SerializerMethodField()

    tenant_fks = {
        "finding": Finding,
        "incident": Incident,
        "control_failure": ControlFailure,
        "evidence": Document,
    }

    class Meta:
        model = CorrectiveAction
        fields = [
            "id",
            "title",
            "description",
            "action_plan",
            "finding",
            "incident",
            "control_failure",
            "source_type",
            "source_title",
            "owner",
            "owner_name",
            "due_date",
            "status",
            "status_choices",
            "priority",
            "priority_choices",
            "progress",
            "root_cause",
            "evidence",
            "escalation_level",
            "completed_at",
            "notes",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "source_type",
            "source_title",
            "owner_name",
            "status_choices",
            "priority_choices",
            "completed_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_source_type(self, obj):
        if obj.finding_id:
            return "finding"
        if obj.incident_id:
            return "incident"
        if obj.control_failure_id:
            return "control_failure"
        return "general"

    def get_source_title(self, obj):
        source = obj.finding or obj.incident or obj.control_failure
        return source.title if source else ""

    def get_status_choices(self, obj):
        return choice_list(CorrectiveActionStatus.choices)

    def get_priority_choices(self, obj):
        return choice_list(CorrectiveActionPriority.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("owner"), self.context.get("organization"), "owner")
        sources = [
            attrs.get("finding"),
            attrs.get("incident"),
            attrs.get("control_failure"),
        ]
        if self.instance:
            sources = [
                attrs.get("finding", self.instance.finding),
                attrs.get("incident", self.instance.incident),
                attrs.get("control_failure", self.instance.control_failure),
            ]
        if sum(1 for source in sources if source) > 1:
            raise serializers.ValidationError("A corrective action can reference only one source.")
        return attrs
