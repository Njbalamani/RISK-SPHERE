from datetime import timedelta

from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.permissions import ADMIN, AUDITOR, DEPARTMENT_MANAGER, RISK_MANAGER
from apps.core.tenant import get_request_role
from apps.core.views import TenantModelViewSet

from .models import Policy, PolicyAcknowledgment, PolicyVersion, ReviewSchedule
from .serializers import (
    PolicyAcknowledgmentSerializer,
    PolicySerializer,
    PolicyVersionSerializer,
    ReviewScheduleSerializer,
)


class PolicyViewSet(TenantModelViewSet):
    serializer_class = PolicySerializer
    queryset = Policy.objects.select_related("owner", "approver", "current_version").all()
    search_fields = ["code", "title", "description", "category"]
    ordering_fields = ["title", "code", "status", "next_review_date", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        policy_status = self.request.query_params.get("status")
        category = self.request.query_params.get("category")
        if policy_status:
            queryset = queryset.filter(status=policy_status)
        if category:
            queryset = queryset.filter(category__iexact=category)
        return queryset


class PolicyVersionViewSet(TenantModelViewSet):
    serializer_class = PolicyVersionSerializer
    queryset = PolicyVersion.objects.select_related("policy", "document", "approved_by").all()
    search_fields = ["title", "content", "change_summary", "policy__title"]
    ordering_fields = ["version_number", "status", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        policy = self.request.query_params.get("policy")
        version_status = self.request.query_params.get("status")
        if policy:
            queryset = queryset.filter(policy_id=policy)
        if version_status:
            queryset = queryset.filter(status=version_status)
        return queryset

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        version = self.get_object()
        now = timezone.now()
        PolicyVersion.objects.filter(policy=version.policy, status="approved").exclude(pk=version.pk).update(
            status="obsolete"
        )
        version.status = "approved"
        version.approved_by = request.user
        version.approved_at = now
        version.effective_date = version.effective_date or timezone.localdate()
        version.save(updated_by=request.user)

        policy = version.policy
        policy.current_version = version
        policy.status = "approved"
        policy.approver = request.user
        policy.effective_date = version.effective_date
        policy.save(updated_by=request.user)
        log_action(request, "approve", version)
        return Response(self.get_serializer(version).data)


class PolicyAcknowledgmentViewSet(TenantModelViewSet):
    serializer_class = PolicyAcknowledgmentSerializer
    queryset = PolicyAcknowledgment.objects.select_related("policy", "version", "user").all()
    search_fields = ["policy__title", "user__username", "user__email", "comments"]
    ordering_fields = ["status", "due_date", "acknowledged_at", "created_at"]
    write_roles = [ADMIN, AUDITOR, RISK_MANAGER, DEPARTMENT_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        policy = self.request.query_params.get("policy")
        ack_status = self.request.query_params.get("status")
        user = self.request.query_params.get("user")
        if policy:
            queryset = queryset.filter(policy_id=policy)
        if ack_status:
            queryset = queryset.filter(status=ack_status)
        if user:
            queryset = queryset.filter(user_id=user)
        return queryset

    @action(detail=True, methods=["post"])
    def acknowledge(self, request, pk=None):
        acknowledgment = self.get_object()
        if acknowledgment.user_id != request.user.pk and get_request_role(request) != ADMIN:
            raise PermissionDenied("You can only acknowledge your own policy acknowledgments.")
        acknowledgment.status = "acknowledged"
        acknowledgment.acknowledged_at = timezone.now()
        acknowledgment.save(updated_by=request.user)
        log_action(request, "acknowledge", acknowledgment)
        return Response(self.get_serializer(acknowledgment).data)


class ReviewScheduleViewSet(TenantModelViewSet):
    serializer_class = ReviewScheduleSerializer
    queryset = ReviewSchedule.objects.select_related("policy", "reviewer").all()
    search_fields = ["policy__title", "notes"]
    ordering_fields = ["due_date", "status", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        review_status = self.request.query_params.get("status")
        if review_status:
            queryset = queryset.filter(status=review_status)
        return queryset

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        schedule = self.get_object()
        schedule.status = "completed"
        schedule.last_reviewed_at = timezone.now()
        schedule.save(updated_by=request.user)
        policy = schedule.policy
        policy.next_review_date = timezone.localdate() + timedelta(days=schedule.frequency_days)
        policy.save(updated_by=request.user)
        log_action(request, "complete_review", schedule)
        return Response(self.get_serializer(schedule).data)
