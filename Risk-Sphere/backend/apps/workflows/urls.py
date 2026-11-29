from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ApprovalRequestViewSet,
    ApprovalWorkflowViewSet,
    EscalationRuleViewSet,
    NotificationViewSet,
    TaskAssignmentViewSet,
)

router = DefaultRouter()
router.register("workflows", ApprovalWorkflowViewSet, basename="approval-workflow")
router.register("approvals", ApprovalRequestViewSet, basename="approval-request")
router.register("notifications", NotificationViewSet, basename="notification")
router.register("tasks", TaskAssignmentViewSet, basename="task-assignment")
router.register("escalation-rules", EscalationRuleViewSet, basename="escalation-rule")

urlpatterns = [path("", include(router.urls))]
