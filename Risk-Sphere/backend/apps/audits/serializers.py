from rest_framework import serializers

from apps.compliance.models import Control, Framework, Requirement
from apps.core.serializers import TenantReferenceValidationMixin, choice_list, ensure_tenant_user
from apps.documents.models import Document

from .models import (
    Audit,
    AuditAssignment,
    AuditChecklist,
    AuditReport,
    AuditStatus,
    AuditType,
    ChecklistResult,
    Finding,
    FindingSeverity,
    FindingStatus,
)


class AuditSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    audit_type_label = serializers.CharField(source="get_audit_type_display", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    framework_name = serializers.CharField(source="framework.name", read_only=True, allow_null=True)
    lead_auditor_name = serializers.SerializerMethodField()
    checklist_total = serializers.SerializerMethodField()
    checklist_completed = serializers.SerializerMethodField()
    finding_count = serializers.SerializerMethodField()
    completion_percentage = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()
    type_choices = serializers.SerializerMethodField()

    tenant_fks = {"framework": Framework}

    class Meta:
        model = Audit
        fields = [
            "id",
            "code",
            "title",
            "description",
            "audit_type",
            "audit_type_label",
            "status",
            "status_label",
            "scope",
            "objective",
            "framework",
            "framework_name",
            "lead_auditor",
            "lead_auditor_name",
            "start_date",
            "end_date",
            "checklist_total",
            "checklist_completed",
            "finding_count",
            "completion_percentage",
            "status_choices",
            "type_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "audit_type_label",
            "status_label",
            "framework_name",
            "lead_auditor_name",
            "checklist_total",
            "checklist_completed",
            "finding_count",
            "completion_percentage",
            "status_choices",
            "type_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_lead_auditor_name(self, obj):
        return obj.lead_auditor.get_full_name() or obj.lead_auditor.get_username() if obj.lead_auditor else ""

    def get_checklist_total(self, obj):
        return obj.checklists.count()

    def get_checklist_completed(self, obj):
        return obj.checklists.filter(status="completed").count()

    def get_finding_count(self, obj):
        return obj.findings.count()

    def get_completion_percentage(self, obj):
        total = obj.checklists.count()
        if not total:
            return 0
        return round(obj.checklists.filter(status="completed").count() * 100 / total, 2)

    def get_status_choices(self, obj):
        return choice_list(AuditStatus.choices)

    def get_type_choices(self, obj):
        return choice_list(AuditType.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("lead_auditor"), self.context.get("organization"), "lead_auditor")
        return attrs


class AuditAssignmentSerializer(serializers.ModelSerializer):
    auditor_name = serializers.SerializerMethodField()
    audit_title = serializers.CharField(source="audit.title", read_only=True)
    status_choices = serializers.SerializerMethodField()

    class Meta:
        model = AuditAssignment
        fields = [
            "id",
            "audit",
            "audit_title",
            "auditor",
            "auditor_name",
            "assignment_role",
            "status",
            "status_choices",
            "assigned_at",
            "due_date",
            "notes",
            "created_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "audit_title",
            "auditor_name",
            "assigned_at",
            "status_choices",
            "created_at",
            "created_by",
        ]

    def get_auditor_name(self, obj):
        return obj.auditor.get_full_name() or obj.auditor.get_username() if obj.auditor else ""

    def get_status_choices(self, obj):
        return choice_list(AuditAssignment.Status.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("auditor"), self.context.get("organization"), "auditor")
        return attrs


class AuditChecklistSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    audit_title = serializers.CharField(source="audit.title", read_only=True)
    requirement_title = serializers.CharField(source="requirement.title", read_only=True, allow_null=True)
    control_title = serializers.CharField(source="control.title", read_only=True, allow_null=True)
    result_choices = serializers.SerializerMethodField()

    tenant_fks = {
        "audit": Audit,
        "requirement": Requirement,
        "control": Control,
    }

    class Meta:
        model = AuditChecklist
        fields = [
            "id",
            "audit",
            "audit_title",
            "title",
            "description",
            "requirement",
            "requirement_title",
            "control",
            "control_title",
            "status",
            "result",
            "result_choices",
            "notes",
            "completed_by",
            "completed_at",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "audit_title",
            "requirement_title",
            "control_title",
            "result_choices",
            "completed_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_result_choices(self, obj):
        return choice_list(ChecklistResult.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        ensure_tenant_user(attrs.get("completed_by"), organization, "completed_by")
        audit = attrs.get("audit") or getattr(self.instance, "audit", None)
        for field_name, model in (("requirement", None), ("control", None)):
            value = attrs.get(field_name)
            if value and organization and value.organization_id != organization.id:
                raise serializers.ValidationError({field_name: "Invalid tenant reference."})
        if audit and attrs.get("status") == "completed" and not attrs.get("completed_at"):
            from django.utils import timezone

            attrs["completed_at"] = timezone.now()
        return attrs


class FindingSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    audit_title = serializers.CharField(source="audit.title", read_only=True)
    checklist_title = serializers.CharField(source="checklist.title", read_only=True, allow_null=True)
    owner_name = serializers.SerializerMethodField()
    severity_choices = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"audit": Audit, "checklist": AuditChecklist, "evidence": Document}

    class Meta:
        model = Finding
        fields = [
            "id",
            "audit",
            "audit_title",
            "checklist",
            "checklist_title",
            "code",
            "title",
            "description",
            "severity",
            "severity_choices",
            "status",
            "status_choices",
            "owner",
            "owner_name",
            "due_date",
            "root_cause",
            "recommendation",
            "evidence",
            "resolved_at",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "audit_title",
            "checklist_title",
            "owner_name",
            "severity_choices",
            "status_choices",
            "resolved_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_severity_choices(self, obj):
        return choice_list(FindingSeverity.choices)

    def get_status_choices(self, obj):
        return choice_list(FindingStatus.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        ensure_tenant_user(attrs.get("owner"), organization, "owner")
        audit = attrs.get("audit") or getattr(self.instance, "audit", None)
        checklist = attrs.get("checklist", getattr(self.instance, "checklist", None))
        if checklist and audit and checklist.audit_id != audit.pk:
            raise serializers.ValidationError({"checklist": "Checklist must belong to the selected audit."})
        return attrs


class AuditReportSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    audit_title = serializers.CharField(source="audit.title", read_only=True)
    prepared_by_name = serializers.SerializerMethodField()
    approved_by_name = serializers.SerializerMethodField()
    document_name = serializers.CharField(source="report_document.title", read_only=True, allow_null=True)
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"audit": Audit, "report_document": Document}

    class Meta:
        model = AuditReport
        fields = [
            "id",
            "audit",
            "audit_title",
            "title",
            "executive_summary",
            "scope",
            "conclusion",
            "status",
            "status_choices",
            "report_document",
            "document_name",
            "prepared_by",
            "prepared_by_name",
            "approved_by",
            "approved_by_name",
            "generated_at",
            "approved_at",
            "created_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "audit_title",
            "prepared_by_name",
            "approved_by_name",
            "document_name",
            "status_choices",
            "generated_at",
            "approved_at",
            "created_at",
            "created_by",
        ]

    def get_prepared_by_name(self, obj):
        return obj.prepared_by.get_full_name() or obj.prepared_by.get_username() if obj.prepared_by else ""

    def get_approved_by_name(self, obj):
        return obj.approved_by.get_full_name() or obj.approved_by.get_username() if obj.approved_by else ""

    def get_status_choices(self, obj):
        return choice_list(AuditReport.Status.choices)
