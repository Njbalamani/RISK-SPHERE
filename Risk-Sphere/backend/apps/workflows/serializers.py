from rest_framework import serializers

from apps.core.serializers import TenantReferenceValidationMixin, choice_list, ensure_tenant_user

from .models import (
    ApprovalEntityType,
    ApprovalRequest,
    ApprovalStep,
    ApprovalWorkflow,
    EscalationRule,
    Notification,
    TaskAssignment,
)


class ApprovalWorkflowSerializer(serializers.ModelSerializer):
    entity_type_choices = serializers.SerializerMethodField()
    step_count = serializers.SerializerMethodField()

    class Meta:
        model = ApprovalWorkflow
        fields = [
            "id",
            "name",
            "code",
            "description",
            "entity_type",
            "entity_type_choices",
            "is_active",
            "steps",
            "step_count",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = ["id", "entity_type_choices", "step_count", "created_at", "updated_at", "created_by"]

    def get_entity_type_choices(self, obj):
        return choice_list(ApprovalEntityType.choices)

    def get_step_count(self, obj):
        return len(obj.steps) if isinstance(obj.steps, list) else 0

    def validate_steps(self, value):
        if not isinstance(value, list) or not value:
            raise serializers.ValidationError("Steps must be a non-empty list.")
        for step in value:
            if not isinstance(step, dict):
                raise serializers.ValidationError("Each step must be an object.")
            if not step.get("role") and not step.get("approver"):
                raise serializers.ValidationError("Each step requires a role or an approver.")
        return value


class ApprovalStepSerializer(serializers.ModelSerializer):
    approver_name = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    class Meta:
        model = ApprovalStep
        fields = [
            "id",
            "request",
            "step_order",
            "approver_role",
            "approver",
            "approver_name",
            "status",
            "status_choices",
            "decision",
            "decided_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "request",
            "approver_name",
            "status_choices",
            "decided_at",
            "created_at",
        ]

    def get_approver_name(self, obj):
        return obj.approver.get_full_name() or obj.approver.get_username() if obj.approver else ""

    def get_status_choices(self, obj):
        return choice_list(ApprovalStep.Status.choices)


class ApprovalRequestSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    requester_name = serializers.SerializerMethodField()
    workflow_name = serializers.CharField(source="workflow.name", read_only=True, allow_null=True)
    steps = ApprovalStepSerializer(many=True, read_only=True)
    status_choices = serializers.SerializerMethodField()
    entity_type_choices = serializers.SerializerMethodField()

    tenant_fks = {"workflow": ApprovalWorkflow}

    class Meta:
        model = ApprovalRequest
        fields = [
            "id",
            "workflow",
            "workflow_name",
            "entity_type",
            "entity_type_choices",
            "entity_id",
            "requester",
            "requester_name",
            "status",
            "status_choices",
            "current_step",
            "due_date",
            "notes",
            "steps",
            "decided_at",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "workflow_name",
            "requester",
            "requester_name",
            "status",
            "status_choices",
            "current_step",
            "steps",
            "decided_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_requester_name(self, obj):
        return obj.requester.get_full_name() or obj.requester.get_username() if obj.requester else ""

    def get_status_choices(self, obj):
        return choice_list(ApprovalRequest.Status.choices)

    def get_entity_type_choices(self, obj):
        return choice_list(ApprovalEntityType.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        workflow = attrs.get("workflow")
        entity_type = attrs.get("entity_type")
        if workflow and entity_type and workflow.entity_type != entity_type:
            raise serializers.ValidationError({"workflow": "Workflow entity type does not match the request."})
        return attrs


class ApprovalDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approve", "reject"])
    comment = serializers.CharField(required=False, allow_blank=True, default="")


class NotificationSerializer(serializers.ModelSerializer):
    recipient_name = serializers.SerializerMethodField()
    level_choices = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            "id",
            "recipient",
            "recipient_name",
            "title",
            "body",
            "level",
            "level_choices",
            "category",
            "related_url",
            "is_read",
            "read_at",
            "dedupe_key",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "recipient_name",
            "level_choices",
            "read_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_recipient_name(self, obj):
        return obj.recipient.get_full_name() or obj.recipient.get_username()

    def get_level_choices(self, obj):
        return choice_list(Notification.Level.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("recipient"), self.context.get("organization"), "recipient")
        return attrs


class TaskAssignmentSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.SerializerMethodField()
    assigned_by_name = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()
    priority_choices = serializers.SerializerMethodField()

    class Meta:
        model = TaskAssignment
        fields = [
            "id",
            "title",
            "description",
            "assigned_to",
            "assigned_to_name",
            "assigned_by",
            "assigned_by_name",
            "task_type",
            "due_date",
            "status",
            "status_choices",
            "priority",
            "priority_choices",
            "entity_type",
            "entity_id",
            "completed_at",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "assigned_to_name",
            "assigned_by_name",
            "status_choices",
            "priority_choices",
            "completed_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_assigned_to_name(self, obj):
        return obj.assigned_to.get_full_name() or obj.assigned_to.get_username() if obj.assigned_to else ""

    def get_assigned_by_name(self, obj):
        return obj.assigned_by.get_full_name() or obj.assigned_by.get_username() if obj.assigned_by else ""

    def get_status_choices(self, obj):
        return choice_list(TaskAssignment.Status.choices)

    def get_priority_choices(self, obj):
        return choice_list(TaskAssignment.Priority.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        ensure_tenant_user(attrs.get("assigned_to"), organization, "assigned_to")
        ensure_tenant_user(attrs.get("assigned_by"), organization, "assigned_by")
        return attrs


class EscalationRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = EscalationRule
        fields = [
            "id",
            "name",
            "entity_type",
            "condition_days",
            "escalate_to_role",
            "action_type",
            "repeat",
            "is_active",
            "notes",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "created_by"]
