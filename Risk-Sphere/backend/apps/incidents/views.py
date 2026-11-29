from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.permissions import ADMIN, RISK_MANAGER
from apps.core.views import TenantModelViewSet

from .models import ControlFailure, Escalation, Incident
from .serializers import ControlFailureSerializer, EscalationSerializer, IncidentSerializer


class ControlFailureViewSet(TenantModelViewSet):
    serializer_class = ControlFailureSerializer
    queryset = ControlFailure.objects.select_related("control", "owner", "evidence").all()
    search_fields = ["code", "title", "description", "root_cause", "control__title"]
    ordering_fields = ["detected_at", "severity", "status", "title"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field, key in (
            ("status", "status"),
            ("severity", "severity"),
            ("control_id", "control"),
        ):
            value = params.get(key)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

    @action(detail=True, methods=["post"])
    def remediate(self, request, pk=None):
        failure = self.get_object()
        failure.status = "resolved"
        failure.resolved_at = timezone.now()
        failure.save(updated_by=request.user)
        log_action(request, "remediate", failure)
        return Response(self.get_serializer(failure).data)


class IncidentViewSet(TenantModelViewSet):
    serializer_class = IncidentSerializer
    queryset = Incident.objects.select_related(
        "reported_by", "owner", "control", "control_failure", "evidence"
    ).all()
    search_fields = ["code", "title", "description", "impact", "root_cause"]
    ordering_fields = ["detected_at", "severity", "status", "title"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field, key in (
            ("status", "status"),
            ("severity", "severity"),
            ("incident_type", "incident_type"),
            ("owner_id", "owner"),
            ("control_id", "control"),
        ):
            value = params.get(key)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        incident = self.get_object()
        incident.status = "resolved"
        incident.resolved_at = timezone.now()
        incident.save(updated_by=request.user)
        log_action(request, "resolve", incident)
        return Response(self.get_serializer(incident).data)


class EscalationViewSet(TenantModelViewSet):
    serializer_class = EscalationSerializer
    queryset = Escalation.objects.select_related("incident", "control_failure", "escalated_to").all()
    search_fields = ["reason", "incident__title", "control_failure__title"]
    ordering_fields = ["level", "escalated_at", "status"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        escalation_status = self.request.query_params.get("status")
        if escalation_status:
            queryset = queryset.filter(status=escalation_status)
        return queryset

    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None):
        escalation = self.get_object()
        escalation.status = "acknowledged"
        escalation.acknowledged_at = timezone.now()
        escalation.save(updated_by=request.user)
        log_action(request, "acknowledge", escalation)
        return Response(self.get_serializer(escalation).data)
