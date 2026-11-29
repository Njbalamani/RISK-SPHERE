from rest_framework import serializers

from apps.core.serializers import TenantReferenceValidationMixin, choice_list, ensure_tenant_user
from apps.documents.models import Document

from .models import (
    AcknowledgmentStatus,
    Policy,
    PolicyAcknowledgment,
    PolicyStatus,
    PolicyVersion,
    ReviewSchedule,
    VersionStatus,
)


class PolicySerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    approver_name = serializers.SerializerMethodField()
    version_count = serializers.SerializerMethodField()
    current_version_number = serializers.SerializerMethodField()
    acknowledgment_rate = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {}

    class Meta:
        model = Policy
        fields = [
            "id",
            "code",
            "title",
            "category",
            "description",
            "status",
            "owner",
            "owner_name",
            "approver",
            "approver_name",
            "current_version",
            "current_version_number",
            "review_frequency_days",
            "next_review_date",
            "effective_date",
            "version_count",
            "acknowledgment_rate",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "owner_name",
            "approver_name",
            "current_version",
            "current_version_number",
            "version_count",
            "acknowledgment_rate",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_approver_name(self, obj):
        return obj.approver.get_full_name() or obj.approver.get_username() if obj.approver else ""

    def get_version_count(self, obj):
        return obj.versions.count()

    def get_current_version_number(self, obj):
        return obj.current_version.version_number if obj.current_version else None

    def get_acknowledgment_rate(self, obj):
        total = obj.acknowledgments.count()
        if not total:
            return 0
        acknowledged = obj.acknowledgments.filter(status="acknowledged").count()
        return round(acknowledged * 100 / total, 2)

    def get_status_choices(self, obj):
        return choice_list(PolicyStatus.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        ensure_tenant_user(attrs.get("owner"), organization, "owner")
        ensure_tenant_user(attrs.get("approver"), organization, "approver")
        return attrs


class PolicyVersionSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    policy_title = serializers.CharField(source="policy.title", read_only=True)
    document_name = serializers.CharField(source="document.title", read_only=True, allow_null=True)
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"policy": Policy, "document": Document}

    class Meta:
        model = PolicyVersion
        fields = [
            "id",
            "policy",
            "policy_title",
            "version_number",
            "title",
            "content",
            "document",
            "document_name",
            "status",
            "status_choices",
            "change_summary",
            "approved_by",
            "approved_at",
            "effective_date",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "policy_title",
            "document_name",
            "approved_by",
            "approved_at",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_status_choices(self, obj):
        return choice_list(VersionStatus.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(self.context.get("request").user, self.context.get("organization"), "created_by")
        return attrs

    def create(self, validated_data):
        policy = validated_data["policy"]
        if not validated_data.get("version_number"):
            validated_data["version_number"] = policy.versions.count() + 1
        return super().create(validated_data)


class PolicyAcknowledgmentSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    policy_title = serializers.CharField(source="policy.title", read_only=True)
    version_number = serializers.IntegerField(source="version.version_number", read_only=True)
    user_name = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"policy": Policy, "version": PolicyVersion}

    class Meta:
        model = PolicyAcknowledgment
        fields = [
            "id",
            "policy",
            "policy_title",
            "version",
            "version_number",
            "user",
            "user_name",
            "status",
            "status_choices",
            "acknowledged_at",
            "due_date",
            "comments",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "policy_title",
            "version_number",
            "user_name",
            "status_choices",
            "acknowledged_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.get_username()

    def get_status_choices(self, obj):
        return choice_list(AcknowledgmentStatus.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        policy = attrs.get("policy") or getattr(self.instance, "policy", None)
        version = attrs.get("version") or getattr(self.instance, "version", None)
        if policy and version and version.policy_id != policy.pk:
            raise serializers.ValidationError({"version": "Version must belong to the selected policy."})
        user = attrs.get("user") or getattr(self.instance, "user", None)
        ensure_tenant_user(user, self.context.get("organization"), "user")
        return attrs


class ReviewScheduleSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    policy_title = serializers.CharField(source="policy.title", read_only=True)
    reviewer_name = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"policy": Policy}

    class Meta:
        model = ReviewSchedule
        fields = [
            "id",
            "policy",
            "policy_title",
            "reviewer",
            "reviewer_name",
            "due_date",
            "frequency_days",
            "status",
            "status_choices",
            "last_reviewed_at",
            "notes",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "policy_title",
            "reviewer_name",
            "status_choices",
            "last_reviewed_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_reviewer_name(self, obj):
        return obj.reviewer.get_full_name() or obj.reviewer.get_username() if obj.reviewer else ""

    def get_status_choices(self, obj):
        return choice_list(ReviewSchedule.Status.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("reviewer"), self.context.get("organization"), "reviewer")
        return attrs
