from rest_framework import serializers

from apps.core.serializers import (
    TenantReferenceValidationMixin,
    choice_list,
    ensure_tenant_user,
)
from apps.documents.models import Document
from apps.tenancy.models import Department

from .models import RISK_LEVELS, Risk, RiskCategory, RiskStatus, RiskTreatment, TreatmentStrategy


class RiskCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RiskCategory
        fields = [
            "id",
            "name",
            "code",
            "description",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "created_by"]


class RiskSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    owner_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(source="department.name", read_only=True, allow_null=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    inherent_level_label = serializers.SerializerMethodField()
    residual_level_label = serializers.SerializerMethodField()
    treatment_strategy_label = serializers.CharField(source="get_treatment_strategy_display", read_only=True)
    status_choices = serializers.SerializerMethodField()
    strategy_choices = serializers.SerializerMethodField()
    level_choices = serializers.SerializerMethodField()

    tenant_fks = {
        "category": RiskCategory,
        "department": Department,
        "evidence": Document,
    }

    class Meta:
        model = Risk
        fields = [
            "id",
            "code",
            "title",
            "description",
            "category",
            "category_name",
            "owner",
            "owner_name",
            "department",
            "department_name",
            "status",
            "status_label",
            "inherent_probability",
            "inherent_impact",
            "residual_probability",
            "residual_impact",
            "inherent_score",
            "residual_score",
            "inherent_level",
            "residual_level",
            "inherent_level_label",
            "residual_level_label",
            "treatment_strategy",
            "treatment_strategy_label",
            "treatment_plan",
            "target_date",
            "review_date",
            "evidence",
            "status_choices",
            "strategy_choices",
            "level_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "category_name",
            "owner_name",
            "department_name",
            "status_label",
            "inherent_score",
            "residual_score",
            "inherent_level",
            "residual_level",
            "inherent_level_label",
            "residual_level_label",
            "treatment_strategy_label",
            "status_choices",
            "strategy_choices",
            "level_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_inherent_level_label(self, obj):
        return dict(RISK_LEVELS).get(obj.inherent_level, obj.inherent_level)

    def get_residual_level_label(self, obj):
        return dict(RISK_LEVELS).get(obj.residual_level, obj.residual_level)

    def get_status_choices(self, obj):
        return choice_list(RiskStatus.choices)

    def get_strategy_choices(self, obj):
        return choice_list(TreatmentStrategy.choices)

    def get_level_choices(self, obj):
        return choice_list(RISK_LEVELS)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("owner"), self.context.get("organization"), "owner")
        return attrs


class RiskTreatmentSerializer(TenantReferenceValidationMixin, serializers.ModelSerializer):
    risk_title = serializers.CharField(source="risk.title", read_only=True)
    owner_name = serializers.SerializerMethodField()
    status_choices = serializers.SerializerMethodField()

    tenant_fks = {"risk": Risk, "evidence": Document}

    class Meta:
        model = RiskTreatment
        fields = [
            "id",
            "risk",
            "risk_title",
            "action",
            "owner",
            "owner_name",
            "due_date",
            "status",
            "progress",
            "notes",
            "evidence",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "risk_title",
            "owner_name",
            "status_choices",
            "created_at",
            "updated_at",
            "created_by",
        ]

    def get_owner_name(self, obj):
        return obj.owner.get_full_name() or obj.owner.get_username() if obj.owner else ""

    def get_status_choices(self, obj):
        return choice_list(RiskTreatment.Status.choices)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        ensure_tenant_user(attrs.get("owner"), self.context.get("organization"), "owner")
        return attrs
