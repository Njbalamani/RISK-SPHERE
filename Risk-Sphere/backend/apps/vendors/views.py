from django.db.models import Avg
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.exports import CsvExportMixin
from apps.core.permissions import ADMIN, AUDITOR, RISK_MANAGER
from apps.core.views import TenantModelViewSet

from .models import QuestionnaireTemplate, SecurityQuestionnaire, Vendor, VendorAssessment, VendorReview
from .serializers import (
    QuestionnaireTemplateSerializer,
    SecurityQuestionnaireSerializer,
    VendorAssessmentSerializer,
    VendorReviewSerializer,
    VendorSerializer,
)


class VendorViewSet(CsvExportMixin, TenantModelViewSet):
    serializer_class = VendorSerializer
    queryset = Vendor.objects.select_related("owner").all()
    search_fields = ["code", "name", "legal_name", "category", "service_type", "contact_email"]
    ordering_fields = ["name", "status", "criticality", "next_review_date", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]
    export_filename = "vendor-register"

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field, key in (
            ("status", "status"),
            ("criticality", "criticality"),
            ("category", "category"),
        ):
            value = params.get(key)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

    @action(detail=True, methods=["get"])
    def profile(self, request, pk=None):
        vendor = self.get_object()
        assessments = VendorAssessment.objects.filter(organization=vendor.organization, vendor=vendor)
        reviews = VendorReview.objects.filter(organization=vendor.organization, vendor=vendor)
        return Response(
            {
                "vendor": VendorSerializer(vendor, context=self.get_serializer_context()).data,
                "assessments": VendorAssessmentSerializer(
                    assessments, many=True, context=self.get_serializer_context()
                ).data,
                "reviews": VendorReviewSerializer(reviews, many=True, context=self.get_serializer_context()).data,
                "average_rating": reviews.aggregate(value=Avg("rating"))["value"] or 0,
                "questionnaire_count": SecurityQuestionnaire.objects.filter(
                    organization=vendor.organization,
                    vendor=vendor,
                ).count(),
            }
        )


class QuestionnaireTemplateViewSet(TenantModelViewSet):
    serializer_class = QuestionnaireTemplateSerializer
    queryset = QuestionnaireTemplate.objects.all()
    search_fields = ["name", "version", "description"]
    ordering_fields = ["name", "version", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]


class VendorAssessmentViewSet(TenantModelViewSet):
    serializer_class = VendorAssessmentSerializer
    queryset = VendorAssessment.objects.select_related("vendor", "assessed_by").all()
    search_fields = ["title", "vendor__name", "notes", "strengths", "concerns"]
    ordering_fields = ["risk_score", "assessment_date", "review_date", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        vendor = self.request.query_params.get("vendor")
        risk_level = self.request.query_params.get("risk_level")
        if vendor:
            queryset = queryset.filter(vendor_id=vendor)
        if risk_level:
            queryset = queryset.filter(risk_level=risk_level)
        return queryset

    @action(detail=True, methods=["post"])
    def sync_scores(self, request, pk=None):
        assessment = self.get_object()
        average = (
            SecurityQuestionnaire.objects.filter(
                organization=assessment.organization,
                assessment=assessment,
                status="completed",
            ).aggregate(value=Avg("score"))["value"]
            or 0
        )
        from decimal import Decimal

        assessment.questionnaire_score = Decimal(str(round(average, 2)))
        assessment.save(updated_by=request.user)
        log_action(request, "sync_scores", assessment)
        return Response(self.get_serializer(assessment).data)


class SecurityQuestionnaireViewSet(TenantModelViewSet):
    serializer_class = SecurityQuestionnaireSerializer
    queryset = SecurityQuestionnaire.objects.select_related("vendor", "assessment", "template").all()
    search_fields = ["title", "vendor__name", "notes"]
    ordering_fields = ["score", "due_date", "status", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        vendor = self.request.query_params.get("vendor")
        questionnaire_status = self.request.query_params.get("status")
        if vendor:
            queryset = queryset.filter(vendor_id=vendor)
        if questionnaire_status:
            queryset = queryset.filter(status=questionnaire_status)
        return queryset


class VendorReviewViewSet(TenantModelViewSet):
    serializer_class = VendorReviewSerializer
    queryset = VendorReview.objects.select_related("vendor", "assessment", "reviewer").all()
    search_fields = ["vendor__name", "decision", "strengths", "concerns", "notes"]
    ordering_fields = ["rating", "review_date", "next_review_date", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        vendor = self.request.query_params.get("vendor")
        if vendor:
            queryset = queryset.filter(vendor_id=vendor)
        return queryset
