from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.permissions import ADMIN, AUDITOR, RISK_MANAGER
from apps.core.scoring import compliance_score
from apps.core.views import TenantModelViewSet

from .models import (
    AssessmentResponse,
    ComplianceAssessment,
    Control,
    ControlMapping,
    Evidence,
    Framework,
    MonitoringPlan,
    Requirement,
)
from .serializers import (
    AssessmentResponseSerializer,
    ComplianceAssessmentSerializer,
    ControlMappingSerializer,
    ControlSerializer,
    EvidenceSerializer,
    FrameworkConfigSerializer,
    FrameworkSerializer,
    MonitoringPlanSerializer,
    RequirementSerializer,
)

User = get_user_model()


class FrameworkViewSet(TenantModelViewSet):
    serializer_class = FrameworkSerializer
    queryset = Framework.objects.all()
    search_fields = ["name", "code", "description", "category"]
    ordering_fields = ["name", "code", "version", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]

    @action(detail=True, methods=["post"])
    def apply_config(self, request, pk=None):
        framework = self.get_object()
        serializer = FrameworkConfigSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        organization = self.organization()
        counts = {"requirements": 0, "controls": 0, "mappings": 0}

        with transaction.atomic():
            for item in payload["requirements"]:
                _, created = Requirement.objects.update_or_create(
                    organization=organization,
                    framework=framework,
                    code=item["code"],
                    defaults={
                        "title": item["title"],
                        "description": item["description"],
                        "category": item["category"],
                        "mandatory": item["mandatory"],
                        "weight": item["weight"],
                        "guidance": item["guidance"],
                        "created_by": request.user,
                    },
                )
                counts["requirements"] += int(created)

            for item in payload["controls"]:
                owner = None
                if item.get("owner"):
                    owner = User.objects.filter(
                        pk=item["owner"],
                        memberships__organization=organization,
                        memberships__is_active=True,
                    ).first()
                    if not owner:
                        raise ValidationError(
                            {"owner": "Owner must be an active member of this organization."}
                        )
                _, created = Control.objects.update_or_create(
                    organization=organization,
                    code=item["code"],
                    defaults={
                        "title": item["title"],
                        "description": item["description"],
                        "category": item["category"],
                        "frequency": item["frequency"],
                        "owner": owner,
                        "created_by": request.user,
                    },
                )
                counts["controls"] += int(created)

            for item in payload["mappings"]:
                requirement = Requirement.objects.filter(
                    organization=organization,
                    framework=framework,
                    code=item["requirement"],
                ).first()
                control = Control.objects.filter(
                    organization=organization,
                    code=item["control"],
                ).first()
                if not requirement or not control:
                    raise ValidationError({"mappings": "Mapping references an unknown requirement or control code."})
                _, created = ControlMapping.objects.update_or_create(
                    organization=organization,
                    requirement=requirement,
                    control=control,
                    defaults={
                        "coverage": item["coverage"],
                        "notes": item["notes"],
                        "created_by": request.user,
                    },
                )
                counts["mappings"] += int(created)

            framework.config = {**framework.config, **payload}
            framework.save(update_fields=["config", "updated_at"])
        log_action(request, "apply_config", framework, counts)
        return Response({"framework": str(framework.pk), **counts})

    @action(detail=True, methods=["get"], url_path="export_config")
    def export_config(self, request, pk=None):
        framework = self.get_object()
        organization = framework.organization
        requirements = Requirement.objects.filter(
            organization=organization,
            framework=framework,
        ).order_by("code")
        mappings = ControlMapping.objects.filter(
            organization=organization,
            requirement__framework=framework,
        ).select_related("requirement", "control").order_by("requirement__code", "control__code")
        control_codes = list(mappings.values_list("control__code", flat=True))
        configured_controls = (framework.config or {}).get("controls", [])
        if isinstance(configured_controls, list):
            control_codes.extend(
                item.get("code")
                for item in configured_controls
                if isinstance(item, dict) and item.get("code")
            )
        controls = Control.objects.filter(
            organization=organization,
            code__in=set(control_codes),
        ).order_by("code")
        return Response(
            {
                "requirements": [
                    {
                        "code": item.code,
                        "title": item.title,
                        "description": item.description,
                        "category": item.category,
                        "mandatory": item.mandatory,
                        "weight": item.weight,
                        "guidance": item.guidance,
                    }
                    for item in requirements
                ],
                "controls": [
                    {
                        "code": item.code,
                        "title": item.title,
                        "description": item.description,
                        "category": item.category,
                        "frequency": item.frequency,
                        "owner": item.owner_id,
                    }
                    for item in controls
                ],
                "mappings": [
                    {
                        "requirement": mapping.requirement.code,
                        "control": mapping.control.code,
                        "coverage": mapping.coverage,
                        "notes": mapping.notes,
                    }
                    for mapping in mappings
                ],
            }
        )

    @action(detail=False, methods=["get"])
    def compliance_status(self, request):
        results = []
        for framework in self.get_queryset():
            responses = list(
                AssessmentResponse.objects.filter(
                    organization=framework.organization,
                    assessment__framework=framework,
                ).values_list("status", flat=True)
            )
            status_counts = {choice: responses.count(choice) for choice, _ in AssessmentResponseStatusChoices}
            results.append(
                {
                    "id": str(framework.pk),
                    "name": framework.name,
                    "code": framework.code,
                    "version": framework.version,
                    "is_active": framework.is_active,
                    "requirements": framework.requirements.count(),
                    "controls": Control.objects.filter(
                        organization=framework.organization,
                        requirement_mappings__requirement__framework=framework,
                    )
                    .distinct()
                    .count(),
                    "responses": len(responses),
                    "score": compliance_score(responses),
                    "status_counts": status_counts,
                }
            )
        return Response(results)


AssessmentResponseStatusChoices = [
    ("compliant", "Compliant"),
    ("partial", "Partially Compliant"),
    ("non_compliant", "Non Compliant"),
    ("not_applicable", "Not Applicable"),
]


class RequirementViewSet(TenantModelViewSet):
    serializer_class = RequirementSerializer
    queryset = Requirement.objects.select_related("framework").all()
    search_fields = ["code", "title", "description", "category", "framework__name"]
    ordering_fields = ["code", "title", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        framework = self.request.query_params.get("framework")
        if framework:
            queryset = queryset.filter(framework_id=framework)
        return queryset


class ControlViewSet(TenantModelViewSet):
    serializer_class = ControlSerializer
    queryset = Control.objects.select_related("owner").all()
    search_fields = ["code", "title", "description", "category"]
    ordering_fields = ["code", "title", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        active = self.request.query_params.get("is_active")
        if active is not None and active != "":
            queryset = queryset.filter(is_active=active.lower() in {"1", "true", "yes"})
        return queryset


class ControlMappingViewSet(TenantModelViewSet):
    serializer_class = ControlMappingSerializer
    queryset = ControlMapping.objects.select_related("requirement", "control").all()
    search_fields = ["requirement__code", "requirement__title", "control__code", "control__title"]
    ordering_fields = ["created_at"]
    write_roles = [ADMIN, RISK_MANAGER]


class ComplianceAssessmentViewSet(TenantModelViewSet):
    serializer_class = ComplianceAssessmentSerializer
    queryset = ComplianceAssessment.objects.select_related("framework", "assessed_by").all()
    search_fields = ["title", "framework__name", "notes"]
    ordering_fields = ["title", "score", "assessment_date", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        framework = self.request.query_params.get("framework")
        assessment_status = self.request.query_params.get("status")
        if framework:
            queryset = queryset.filter(framework_id=framework)
        if assessment_status:
            queryset = queryset.filter(status=assessment_status)
        return queryset


class AssessmentResponseViewSet(TenantModelViewSet):
    serializer_class = AssessmentResponseSerializer
    queryset = AssessmentResponse.objects.select_related("assessment", "requirement", "control", "evidence").all()
    search_fields = ["requirement__code", "requirement__title", "comments"]
    ordering_fields = ["created_at", "rating", "status"]
    write_roles = [ADMIN, RISK_MANAGER, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        assessment = self.request.query_params.get("assessment")
        response_status = self.request.query_params.get("status")
        if assessment:
            queryset = queryset.filter(assessment_id=assessment)
        if response_status:
            queryset = queryset.filter(status=response_status)
        return queryset

    def perform_create(self, serializer):
        response = serializer.save(
            organization=self.organization(),
            created_by=self.request.user,
        )
        response.assessment.save()
        log_action(self.request, "create", response)

    def perform_update(self, serializer):
        response = serializer.save(updated_by=self.request.user)
        response.assessment.save()
        log_action(self.request, "update", response)

    def perform_destroy(self, instance):
        assessment = instance.assessment
        log_action(self.request, "delete", instance)
        instance.delete()
        assessment.save()


class EvidenceViewSet(TenantModelViewSet):
    serializer_class = EvidenceSerializer
    queryset = Evidence.objects.select_related("document", "requirement", "control", "collected_by").all()
    search_fields = ["title", "description", "source"]
    ordering_fields = ["title", "collected_at", "valid_until", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        requirement = self.request.query_params.get("requirement")
        control = self.request.query_params.get("control")
        if requirement:
            queryset = queryset.filter(requirement_id=requirement)
        if control:
            queryset = queryset.filter(control_id=control)
        return queryset


class MonitoringPlanViewSet(TenantModelViewSet):
    serializer_class = MonitoringPlanSerializer
    queryset = MonitoringPlan.objects.select_related("framework", "requirement", "owner").all()
    search_fields = ["title", "notes", "framework__name"]
    ordering_fields = ["next_check_date", "status", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        plan_status = self.request.query_params.get("status")
        if plan_status:
            queryset = queryset.filter(status=plan_status)
        return queryset
