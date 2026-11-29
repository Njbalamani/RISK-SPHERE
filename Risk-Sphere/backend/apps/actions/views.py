from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.exports import CsvExportMixin
from apps.core.permissions import ADMIN, AUDITOR, RISK_MANAGER
from apps.core.views import TenantModelViewSet

from .models import CorrectiveAction
from .serializers import CorrectiveActionSerializer


class CorrectiveActionViewSet(CsvExportMixin, TenantModelViewSet):
    serializer_class = CorrectiveActionSerializer
    queryset = CorrectiveAction.objects.select_related(
        "finding", "incident", "control_failure", "owner", "evidence"
    ).all()
    search_fields = ["title", "description", "action_plan", "root_cause", "notes"]
    ordering_fields = ["due_date", "priority", "status", "progress", "created_at"]
    write_roles = [ADMIN, AUDITOR, RISK_MANAGER]
    export_filename = "corrective-actions"

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field, key in (
            ("status", "status"),
            ("priority", "priority"),
            ("owner_id", "owner"),
            ("finding_id", "finding"),
            ("incident_id", "incident"),
        ):
            value = params.get(key)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

    def perform_create(self, serializer):
        instance = serializer.save(
            organization=self.organization(),
            created_by=self.request.user,
        )
        if instance.owner:
            from apps.workflows.models import Notification

            Notification.objects.get_or_create(
                organization=instance.organization,
                recipient=instance.owner,
                dedupe_key=f"corrective-action:{instance.pk}",
                defaults={
                    "title": "Corrective action assigned",
                    "body": f'You have been assigned "{instance.title}".',
                    "level": "info",
                    "category": "corrective_action",
                    "related_url": f"/actions/{instance.pk}",
                },
            )
        log_action(self.request, "create", instance)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        instance = self.get_object()
        instance.status = "completed"
        instance.progress = 100
        instance.save(updated_by=request.user)
        log_action(request, "complete", instance)
        return Response(self.get_serializer(instance).data)

    @action(detail=True, methods=["post"])
    def escalate(self, request, pk=None):
        instance = self.get_object()
        instance.status = "escalated"
        instance.escalation_level += 1
        instance.save(updated_by=request.user)
        from apps.tenancy.models import Membership
        from apps.workflows.models import Notification

        for membership in Membership.objects.filter(
            organization=instance.organization,
            role=ADMIN,
            is_active=True,
        ).select_related("user"):
            Notification.objects.create(
                organization=instance.organization,
                recipient=membership.user,
                title="Corrective action escalated",
                body=f'"{instance.title}" was escalated to level {instance.escalation_level}.',
                level="danger",
                category="escalation",
                related_url=f"/actions/{instance.pk}",
            )
        log_action(request, "escalate", instance)
        return Response(self.get_serializer(instance).data)
