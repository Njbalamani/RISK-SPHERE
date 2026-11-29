from rest_framework import serializers

from apps.compliance.models import Control
from apps.core.serializers import TenantReferenceValidationMixin, choice_list, ensure_tenant_user
from apps.documents.models import Document

from .models import (
    ControlFailure,
    ControlFailureStatus,
    Escalation,
    Incident,
    IncidentSeverity,
    IncidentStatus,
    IncidentType,
)


class ControlFailureSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    control_title = serializers.CharField(source="control.title", read_only=True)
    owner_name = serializers.SerializerMethodField()
    severity_choices = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"control": Control, "evidence": Document}

    class Meta:
        model = ControlFailure
        fields = [
            "id",
            "code",
            "title",
            "description",
            "control",
            "control_title",
            "severity",
            "severity_choices",
            "status",
            "status_choices",
            "detected_at",
            "owner",
            "owner_name",
            "impact",
            "root_cause",
            "evidence",
            "resolved_at",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "control_title",
            "owner_name",
            "severity_choices",
            "status_choices",
            "detected_at",
            "resolved_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_severity_choices(self, obj):
        return choice_list(IncidentSeverity.choices)

    def get_status_choices(self, obj):
        return choice_list(ControlFailureStatus.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("owner"), self.context.get("organization"), "owner")
        return attrs


class IncidentSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    reported_by_name = serializers.SerializerMethodField()
    owner_name = serializers.SerializerMethodField()
    control_title = serializers.CharField(source="control.title", read_only=True, allow_null=True)
    type_choices = serializers.SerializerMethodField()
    severity_choices = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"control": Control, "control_failure": ControlFailure, "evidence": Document}

    class Meta:
        model = Incident
        fields = [
            "id",
            "code",
            "title",
            "incident_type",
            "type_choices",
            "severity",
            "severity_choices",
            "status",
            "status_choices",
            "description",
            "detected_at",
            "reported_by",
            "reported_by_name",
            "owner",
            "owner_name",
            "control",
            "control_title",
            "control_failure",
            "impact",
            "root_cause",
            "evidence",
            "resolved_at",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "type_choices",
            "severity_choices",
            "status_choices",
            "detected_at",
            "reported_by_name",
            "owner_name",
            "control_title",
            "resolved_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_reported_by_name(self, obj):
        return obj.reported_by.get_full_name() or obj.reported_by.get_username() if obj.reported_by else ""

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_type_choices(self, obj):
        return choice_list(IncidentType.choices)

    def get_severity_choices(self, obj):
        return choice_list(IncidentSeverity.choices)

    def get_status_choices(self, obj):
        return choice_list(IncidentStatus.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        ensure_tenant_user(attrs.get("reported_by"), organization, "reported_by")
        ensure_tenant_user(attrs.get("owner"), organization, "owner")
        return attrs

    def create(self, validated_data):
        if not validated_data.get("reported_by"):
            validated_data["reported_by"] = self.context.get("request").user
        return super().create(validated_data)


class EscalationSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    incident_title = serializers.CharField(source="incident.title", read_only=True, allow_null=True)
    failure_title = serializers.CharField(source="control_failure.title", read_only=True, allow_null=True)
    escalated_to_name = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"incident": Incident, "control_failure": ControlFailure}

    class Meta:
        model = Escalation
        fields = [
            "id",
            "incident",
            "incident_title",
            "control_failure",
            "failure_title",
            "level",
            "escalated_to",
            "escalated_to_name",
            "reason",
            "status",
            "status_choices",
            "escalated_at",
            "acknowledged_at",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "incident_title",
            "failure_title",
            "escalated_to_name",
            "status_choices",
            "escalated_at",
            "acknowledged_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_escalated_to_name(self, obj):
        return obj.escalated_to.get_full_name() or obj.escalated_to.get_username() if obj.escalated_to else ""

    def get_status_choices(self, obj):
        return choice_list(Escalation.Status.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("escalated_to"), self.context.get("organization"), "escalated_to")
        incident = attrs.get("incident")
        failure = attrs.get("control_failure")
        if not incident and not failure:
            raise serializers.ValidationError("An escalation requires an incident or a control failure.")
        if incident and failure:
            raise serializers.ValidationError("An escalation must reference only one source.")
        return attrs
