from rest_framework import serializers

from apps.core.scoring import RISK_LEVELS
from apps.core.serializers import TenantReferenceValidationMixin, choice_list, ensure_tenant_user

from .models import (
    AssessmentStatus,
    QuestionnaireStatus,
    QuestionnaireTemplate,
    SecurityQuestionnaire,
    Vendor,
    VendorAssessment,
    VendorCriticality,
    VendorReview,
    VendorStatus,
)


class VendorSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    latest_risk_score = serializers.SerializerMethodField()
    latest_risk_level = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()
    criticality_choices = serializers.SerializerMethodField()

    tenant_fks = {}

    class Meta:
        model = Vendor
        fields = [
            "id",
            "code",
            "name",
            "legal_name",
            "registration_number",
            "category",
            "service_type",
            "website",
            "contact_name",
            "contact_email",
            "contact_phone",
            "address",
            "status",
            "criticality",
            "owner",
            "owner_name",
            "description",
            "next_review_date",
            "latest_risk_score",
            "latest_risk_level",
            "status_choices",
            "criticality_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "owner_name",
            "latest_risk_score",
            "latest_risk_level",
            "status_choices",
            "criticality_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_latest_risk_score(self, obj):
        assessment = obj.assessments.order_by("-created_at").first()
        return assessment.risk_score if assessment else None

    def get_latest_risk_level(self, obj):
        assessment = obj.assessments.order_by("-created_at").first()
        return assessment.risk_level if assessment else None

    def get_status_choices(self, obj):
        return choice_list(VendorStatus.choices)

    def get_criticality_choices(self, obj):
        return choice_list(VendorCriticality.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("owner"), self.context.get("organization"), "owner")
        return attrs


class QuestionnaireTemplateSerializer(serializers.ModelSerializer):
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = QuestionnaireTemplate
        fields = [
            "id",
            "name",
            "version",
            "description",
            "questions",
            "is_active",
            "question_count",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = ["id", "question_count", "created_at", "updated_at", "created_by"]

    def get_question_count(self, obj):
        return len(obj.questions) if isinstance(obj.questions, list) else 0

    def validate_questions(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Questions must be a list.")
        for question in value:
            if not isinstance(question, dict) or not question.get("key") or not question.get("question"):
                raise serializers.ValidationError("Each question requires a key and question text.")
        return value


class VendorAssessmentSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    vendor_name = serializers.CharField(source="vendor.name", read_only=True)
    assessor_name = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()
    level_choices = serializers.SerializerMethodField()

    tenant_fks = {"vendor": Vendor}

    class Meta:
        model = VendorAssessment
        fields = [
            "id",
            "vendor",
            "vendor_name",
            "title",
            "status",
            "assessed_by",
            "assessor_name",
            "assessment_date",
            "likelihood",
            "impact",
            "risk_score",
            "risk_level",
            "questionnaire_score",
            "review_date",
            "strengths",
            "concerns",
            "notes",
            "status_choices",
            "level_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "vendor_name",
            "assessor_name",
            "risk_score",
            "risk_level",
            "status_choices",
            "level_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_assessor_name(self, obj):
        return obj.assessed_by.get_full_name() or obj.assessed_by.get_username() if obj.assessed_by else ""

    def get_status_choices(self, obj):
        return choice_list(AssessmentStatus.choices)

    def get_level_choices(self, obj):
        return choice_list(VendorCriticality.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("assessed_by"), self.context.get("organization"), "assessed_by")
        return attrs


class SecurityQuestionnaireSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    vendor_name = serializers.CharField(source="vendor.name", read_only=True)
    template_name = serializers.CharField(source="template.name", read_only=True, allow_null=True)
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"vendor": Vendor, "assessment": VendorAssessment, "template": QuestionnaireTemplate}

    class Meta:
        model = SecurityQuestionnaire
        fields = [
            "id",
            "vendor",
            "vendor_name",
            "assessment",
            "template",
            "template_name",
            "title",
            "status",
            "due_date",
            "responses",
            "score",
            "completed_at",
            "notes",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "vendor_name",
            "template_name",
            "score",
            "completed_at",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_status_choices(self, obj):
        return choice_list(QuestionnaireStatus.choices)

    def validate_responses(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Responses must be a list.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        assessment = attrs.get("assessment")
        vendor = attrs.get("vendor") or getattr(self.instance, "vendor", None)
        if assessment and vendor and assessment.vendor_id != vendor.pk:
            raise serializers.ValidationError({"assessment": "Assessment must belong to the selected vendor."})
        if attrs.get("status") == "completed" and not attrs.get("completed_at"):
            from django.utils import timezone

            attrs["completed_at"] = timezone.now()
        return attrs


class VendorReviewSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    vendor_name = serializers.CharField(source="vendor.name", read_only=True)
    reviewer_name = serializers.SerializerMethodField()
    decision_choices = serializers.SerializerMethodField()

    tenant_fks = {"vendor": Vendor, "assessment": VendorAssessment}

    class Meta:
        model = VendorReview
        fields = [
            "id",
            "vendor",
            "vendor_name",
            "assessment",
            "reviewer",
            "reviewer_name",
            "review_date",
            "rating",
            "decision",
            "decision_choices",
            "strengths",
            "concerns",
            "next_review_date",
            "notes",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "vendor_name",
            "reviewer_name",
            "decision_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_reviewer_name(self, obj):
        return obj.reviewer.get_full_name() or obj.reviewer.get_username() if obj.reviewer else ""

    def get_decision_choices(self, obj):
        return choice_list(VendorReview.Decision.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        ensure_tenant_user(attrs.get("reviewer"), organization, "reviewer")
        assessment = attrs.get("assessment")
        vendor = attrs.get("vendor") or getattr(self.instance, "vendor", None)
        if assessment and vendor and assessment.vendor_id != vendor.pk:
            raise serializers.ValidationError({"assessment": "Assessment must belong to the selected vendor."})
        return attrs
