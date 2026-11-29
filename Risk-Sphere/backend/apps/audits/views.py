from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.exports import CsvExportMixin
from apps.core.permissions import ADMIN, AUDITOR
from apps.core.views import TenantModelViewSet

from .models import Audit, AuditAssignment, AuditChecklist, AuditReport, Finding
from .serializers import (
    AuditAssignmentSerializer,
    AuditChecklistSerializer,
    AuditReportSerializer,
    AuditSerializer,
    FindingSerializer,
)


class AuditViewSet(TenantModelViewSet):
    serializer_class = AuditSerializer
    queryset = Audit.objects.select_related("framework", "lead_auditor").all()
    search_fields = ["code", "title", "scope", "objective", "description"]
    ordering_fields = ["title", "code", "start_date", "end_date", "status", "created_at"]
    write_roles = [ADMIN, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field, key in (
            ("status", "status"),
            ("audit_type", "audit_type"),
            ("framework_id", "framework"),
        ):
            value = params.get(key)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset


class AuditAssignmentViewSet(TenantModelViewSet):
    serializer_class = AuditAssignmentSerializer
    queryset = AuditAssignment.objects.select_related("audit", "auditor").all()
    search_fields = ["auditor__username", "auditor__email", "assignment_role", "audit__title"]
    ordering_fields = ["due_date", "assigned_at", "status"]
    write_roles = [ADMIN, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        audit = self.request.query_params.get("audit")
        if audit:
            queryset = queryset.filter(audit_id=audit)
        return queryset


class AuditChecklistViewSet(TenantModelViewSet):
    serializer_class = AuditChecklistSerializer
    queryset = AuditChecklist.objects.select_related("audit", "requirement", "control", "completed_by").all()
    search_fields = ["title", "description", "notes", "audit__title"]
    ordering_fields = ["title", "status", "result", "created_at"]
    write_roles = [ADMIN, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        audit = self.request.query_params.get("audit")
        checklist_status = self.request.query_params.get("status")
        if audit:
            queryset = queryset.filter(audit_id=audit)
        if checklist_status:
            queryset = queryset.filter(status=checklist_status)
        return queryset


class FindingViewSet(CsvExportMixin, TenantModelViewSet):
    serializer_class = FindingSerializer
    queryset = Finding.objects.select_related("audit", "checklist", "owner", "evidence").all()
    search_fields = ["code", "title", "description", "root_cause", "recommendation", "audit__title"]
    ordering_fields = ["title", "severity", "status", "due_date", "created_at"]
    write_roles = [ADMIN, AUDITOR]
    export_filename = "audit-findings"

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field, key in (
            ("audit_id", "audit"),
            ("severity", "severity"),
            ("status", "status"),
            ("owner_id", "owner"),
        ):
            value = params.get(key)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        finding = self.get_object()
        finding.status = "resolved"
        finding.save(updated_by=request.user)
        log_action(request, "resolve", finding)
        return Response(self.get_serializer(finding).data)


class AuditReportViewSet(TenantModelViewSet):
    serializer_class = AuditReportSerializer
    queryset = AuditReport.objects.select_related("audit", "report_document", "prepared_by", "approved_by").all()
    search_fields = ["title", "executive_summary", "conclusion", "audit__title"]
    ordering_fields = ["title", "status", "generated_at", "approved_at"]
    write_roles = [ADMIN, AUDITOR]

    def get_queryset(self):
        queryset = super().get_queryset()
        audit = self.request.query_params.get("audit")
        if audit:
            queryset = queryset.filter(audit_id=audit)
        return queryset

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        report = self.get_object()
        report.status = "final"
        report.approved_by = request.user
        report.approved_at = timezone.now()
        report.save(updated_by=request.user)
        log_action(request, "approve", report)
        return Response(self.get_serializer(report).data)
