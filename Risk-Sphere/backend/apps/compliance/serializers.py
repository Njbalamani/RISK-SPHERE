from rest_framework import serializers

from apps.core.serializers import TenantReferenceValidationMixin, choice_list, ensure_tenant_user
from apps.documents.models import Document

from .models import (
    AssessmentResponse,
    AssessmentStatus,
    ComplianceAssessment,
    Control,
    ControlFrequency,
    ControlMapping,
    CoverageLevel,
    Evidence,
    Framework,
    MonitoringPlan,
    Requirement,
    ResponseStatus,
)


class FrameworkSerializer(serializers.ModelSerializer):
    requirement_count = serializers.SerializerMethodField()
    assessment_count = serializers.SerializerMethodField()
    status_label = serializers.CharField(source="get_is_active_display", read_only=True)

    class Meta:
        model = Framework
        fields = [
            "id",
            "name",
            "code",
            "version",
            "description",
            "category",
            "source_url",
            "is_active",
            "status_label",
            "effective_date",
            "config",
            "requirement_count",
            "assessment_count",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "status_label",
            "requirement_count",
            "assessment_count",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_requirement_count(self, obj):
        return obj.requirements.count()

    def get_assessment_count(self, obj):
        return obj.assessments.count()


class RequirementSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    framework_name = serializers.CharField(source="framework.name", read_only=True)
    mapping_count = serializers.SerializerMethodField()

    tenant_fks = {"framework": Framework}

    class Meta:
        model = Requirement
        fields = [
            "id",
            "framework",
            "framework_name",
            "code",
            "title",
            "description",
            "category",
            "mandatory",
            "weight",
            "guidance",
            "mapping_count",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = ["id", "framework_name", "mapping_count", "created_at", "updated_at", "created_by"]

    def get_mapping_count(self, obj):
        return obj.control_mappings.count()


class ControlSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    requirement_count = serializers.SerializerMethodField()
    frequency_choices = serializers.SerializerMethodField()

    tenant_fks = {}

    class Meta:
        model = Control
        fields = [
            "id",
            "code",
            "title",
            "description",
            "category",
            "owner",
            "owner_name",
            "frequency",
            "frequency_choices",
            "is_active",
            "requirement_count",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "owner_name",
            "frequency_choices",
            "requirement_count",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_requirement_count(self, obj):
        return obj.requirement_mappings.count()

    def get_frequency_choices(self, obj):
        return choice_list(ControlFrequency.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("owner"), self.context.get("organization"), "owner")
        return attrs


class ControlMappingSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    requirement_title = serializers.CharField(source="requirement.title", read_only=True)
    control_title = serializers.CharField(source="control.title", read_only=True)
    coverage_choices = serializers.SerializerMethodField()

    tenant_fks = {"requirement": Requirement, "control": Control}

    class Meta:
        model = ControlMapping
        fields = [
            "id",
            "requirement",
            "requirement_title",
            "control",
            "control_title",
            "coverage",
            "coverage_choices",
            "notes",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "requirement_title",
            "control_title",
            "coverage_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_coverage_choices(self, obj):
        return choice_list(CoverageLevel.choices)


class ComplianceAssessmentSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    framework_name = serializers.CharField(source="framework.name", read_only=True)
    assessor_name = serializers.SerializerMethodField()
    response_count = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"framework": Framework}

    class Meta:
        model = ComplianceAssessment
        fields = [
            "id",
            "framework",
            "framework_name",
            "title",
            "status",
            "assessed_by",
            "assessor_name",
            "assessment_date",
            "due_date",
            "score",
            "notes",
            "response_count",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "framework_name",
            "assessor_name",
            "score",
            "response_count",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_assessor_name(self, obj):
        return obj.assessed_by.get_full_name() or obj.assessed_by.get_username() if obj.assessed_by else ""

    def get_response_count(self, obj):
        return obj.responses.count()

    def get_status_choices(self, obj):
        return choice_list(AssessmentStatus.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("assessed_by"), self.context.get("organization"), "assessed_by")
        return attrs


class AssessmentResponseSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    requirement_title = serializers.CharField(source="requirement.title", read_only=True)
    requirement_code = serializers.CharField(source="requirement.code", read_only=True)
    control_title = serializers.CharField(source="control.title", read_only=True, allow_null=True)
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {
        "assessment": ComplianceAssessment,
        "requirement": Requirement,
        "control": Control,
        "evidence": Document,
    }

    class Meta:
        model = AssessmentResponse
        fields = [
            "id",
            "assessment",
            "requirement",
            "requirement_code",
            "requirement_title",
            "control",
            "control_title",
            "status",
            "rating",
            "evidence",
            "comments",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "requirement_code",
            "requirement_title",
            "control_title",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_status_choices(self, obj):
        return choice_list(ResponseStatus.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        assessment = attrs.get("assessment") or getattr(self.instance, "assessment", None)
        requirement = attrs.get("requirement") or getattr(self.instance, "requirement", None)
        if assessment and requirement and requirement.framework_id != assessment.framework_id:
            raise serializers.ValidationError({"requirement": "Requirement must belong to the assessment framework."})
        return attrs


class EvidenceSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    collected_by_name = serializers.SerializerMethodField()
    document_name = serializers.CharField(source="document.title", read_only=True, allow_null=True)
    requirement_title = serializers.CharField(source="requirement.title", read_only=True, allow_null=True)
    control_title = serializers.CharField(source="control.title", read_only=True, allow_null=True)

    tenant_fks = {
        "document": Document,
        "requirement": Requirement,
        "control": Control,
    }

    class Meta:
        model = Evidence
        fields = [
            "id",
            "title",
            "description",
            "document",
            "document_name",
            "requirement",
            "requirement_title",
            "control",
            "control_title",
            "collected_by",
            "collected_by_name",
            "collected_at",
            "valid_until",
            "source",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "document_name",
            "requirement_title",
            "control_title",
            "collected_by_name",
            "collected_at",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_collected_by_name(self, obj):
        return obj.collected_by.get_full_name() or obj.collected_by.get_username() if obj.collected_by else ""

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("collected_by"), self.context.get("organization"), "collected_by")
        return attrs


class MonitoringPlanSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    framework_name = serializers.CharField(source="framework.name", read_only=True)
    owner_name = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"framework": Framework, "requirement": Requirement}

    class Meta:
        model = MonitoringPlan
        fields = [
            "id",
            "framework",
            "framework_name",
            "requirement",
            "title",
            "owner",
            "owner_name",
            "frequency",
            "next_check_date",
            "last_check_date",
            "status",
            "status_choices",
            "notes",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "framework_name",
            "owner_name",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_status_choices(self, obj):
        return choice_list(MonitoringPlan.Status.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        ensure_tenant_user(attrs.get("owner"), organization, "owner")
        requirement = attrs.get("requirement")
        framework = attrs.get("framework") or getattr(self.instance, "framework", None)
        if requirement and framework and requirement.framework_id != framework.pk:
            raise serializers.ValidationError({"requirement": "Requirement must belong to the selected framework."})
        return attrs


class RequirementConfigSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=64)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    mandatory = serializers.BooleanField(default=True)
    weight = serializers.IntegerField(min_value=1, max_value=10, default=1)
    guidance = serializers.CharField(required=False, allow_blank=True, default="")


class ControlConfigSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=64)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    frequency = serializers.ChoiceField(choices=ControlFrequency.choices, default=ControlFrequency.MONTHLY)
    owner = serializers.IntegerField(required=False, allow_null=True)


class MappingConfigSerializer(serializers.Serializer):
    requirement = serializers.CharField(max_length=64)
    control = serializers.CharField(max_length=64)
    coverage = serializers.ChoiceField(choices=CoverageLevel.choices, default=CoverageLevel.FULL)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class FrameworkConfigSerializer(serializers.Serializer):
    requirements = RequirementConfigSerializer(many=True, required=False, default=list)
    controls = ControlConfigSerializer(many=True, required=False, default=list)
    mappings = MappingConfigSerializer(many=True, required=False, default=list)
