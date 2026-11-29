from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.permissions import ADMIN, AUDITOR, DEPARTMENT_MANAGER, RISK_MANAGER, TenantAdminPermission
from apps.core.tenant import get_request_role
from apps.core.views import TenantModelViewSet

from .models import ApprovalRequest, ApprovalWorkflow, EscalationRule, Notification, TaskAssignment
from .serializers import (
    ApprovalDecisionSerializer,
    ApprovalRequestSerializer,
    ApprovalWorkflowSerializer,
    EscalationRuleSerializer,
    NotificationSerializer,
    TaskAssignmentSerializer,
)
from .services import create_approval_request, decide_approval


class ApprovalWorkflowViewSet(TenantModelViewSet):
    serializer_class = ApprovalWorkflowSerializer
    queryset = ApprovalWorkflow.objects.all()
    search_fields = ["name", "code", "description", "entity_type"]
    ordering_fields = ["name", "code", "entity_type", "created_at"]
    write_roles = [ADMIN]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            from rest_framework.permissions import IsAuthenticated

            return [IsAuthenticated(), TenantAdminPermission()]
        return super().get_permissions()


class ApprovalRequestViewSet(TenantModelViewSet):
    serializer_class = ApprovalRequestSerializer
    queryset = ApprovalRequest.objects.select_related("workflow", "requester").prefetch_related("steps").all()
    search_fields = ["entity_type", "notes", "workflow__name"]
    ordering_fields = ["created_at", "status", "due_date", "current_step"]
    write_roles = [ADMIN, AUDITOR, RISK_MANAGER, DEPARTMENT_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        approval_status = params.get("status")
        entity_type = params.get("entity_type")
        if approval_status:
            queryset = queryset.filter(status=approval_status)
        if entity_type:
            queryset = queryset.filter(entity_type=entity_type)
        return queryset

    def perform_create(self, serializer):
        data = serializer.validated_data
        instance = create_approval_request(
            organization=self.organization(),
            entity_type=data["entity_type"],
            entity_id=data["entity_id"],
            requester=self.request.user,
            workflow=data.get("workflow"),
            due_date=data.get("due_date"),
            notes=data.get("notes", ""),
        )
        serializer.instance = instance
        log_action(self.request, "create", instance)

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        instance = self.get_object()
        serializer = ApprovalDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = decide_approval(
            instance,
            request.user,
            get_request_role(request),
            serializer.validated_data["decision"],
            serializer.validated_data.get("comment", ""),
        )
        log_action(request, "decision", updated, {"decision": serializer.validated_data["decision"]})
        return Response(self.get_serializer(updated).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        instance = self.get_object()
        if instance.requester_id != request.user.pk and get_request_role(request) != ADMIN:
            raise PermissionDenied("Only the requester or an administrator can cancel an approval.")
        instance.status = "cancelled"
        instance.decided_at = timezone.now()
        instance.save(updated_by=request.user)
        log_action(request, "cancel", instance)
        return Response(self.get_serializer(instance).data)


class NotificationViewSet(TenantModelViewSet):
    serializer_class = NotificationSerializer
    queryset = Notification.objects.select_related("recipient").all()
    search_fields = ["title", "body", "category"]
    ordering_fields = ["created_at", "is_read", "level"]
    write_roles = [ADMIN, AUDITOR, RISK_MANAGER, DEPARTMENT_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        if get_request_role(self.request) != ADMIN:
            queryset = queryset.filter(recipient=self.request.user)
        category = self.request.query_params.get("category")
        is_read = self.request.query_params.get("is_read")
        if category:
            queryset = queryset.filter(category=category)
        if is_read in {"true", "false"}:
            queryset = queryset.filter(is_read=is_read == "true")
        return queryset

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if notification.recipient_id != request.user.pk and get_request_role(request) != ADMIN:
            raise PermissionDenied("You can only mark your own notifications as read.")
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(updated_by=request.user)
        return Response(self.get_serializer(notification).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        updated = self.get_queryset().filter(is_read=False).update(
            is_read=True,
            read_at=timezone.now(),
            updated_by=request.user,
        )
        return Response({"updated": updated})


class TaskAssignmentViewSet(TenantModelViewSet):
    serializer_class = TaskAssignmentSerializer
    queryset = TaskAssignment.objects.select_related("assigned_to", "assigned_by").all()
    search_fields = ["title", "description", "task_type", "assigned_to__username"]
    ordering_fields = ["due_date", "status", "priority", "created_at"]
    write_roles = [ADMIN, AUDITOR, RISK_MANAGER, DEPARTMENT_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        task_status = self.request.query_params.get("status")
        assigned_to = self.request.query_params.get("assigned_to")
        if task_status:
            queryset = queryset.filter(status=task_status)
        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)
        return queryset

    def perform_create(self, serializer):
        instance = serializer.save(
            organization=self.organization(),
            created_by=self.request.user,
            assigned_by=self.request.user,
        )
        if instance.assigned_to:
            Notification.objects.get_or_create(
                organization=instance.organization,
                recipient=instance.assigned_to,
                dedupe_key=f"task-assigned:{instance.pk}",
                defaults={
                    "title": "Task assigned",
                    "body": f'You have been assigned "{instance.title}".',
                    "level": "info",
                    "category": "task",
                    "related_url": f"/workflows/tasks/{instance.pk}",
                },
            )
        log_action(self.request, "create", instance)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        instance = self.get_object()
        if instance.assigned_to_id != request.user.pk and get_request_role(request) != ADMIN:
            raise PermissionDenied("Only the assignee or an administrator can complete this task.")
        instance.status = "completed"
        instance.completed_at = timezone.now()
        instance.save(updated_by=request.user)
        log_action(request, "complete", instance)
        return Response(self.get_serializer(instance).data)


class EscalationRuleViewSet(TenantModelViewSet):
    serializer_class = EscalationRuleSerializer
    queryset = EscalationRule.objects.all()
    search_fields = ["name", "entity_type", "escalate_to_role"]
    ordering_fields = ["name", "condition_days", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]
