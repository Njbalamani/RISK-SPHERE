from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.tenancy.models import Membership

from .models import ApprovalRequest, ApprovalStep, ApprovalWorkflow, Notification

User = get_user_model()


def workflow_for(organization, entity_type):
    return ApprovalWorkflow.objects.filter(
        organization=organization,
        entity_type=entity_type,
        is_active=True,
    ).order_by("created_at").first()


def create_approval_request(organization, entity_type, entity_id, requester, workflow=None, due_date=None, notes=""):
    workflow = workflow or workflow_for(organization, entity_type)
    steps = workflow.steps if workflow and isinstance(workflow.steps, list) and workflow.steps else [
        {"role": "administrator"}
    ]
    instance = ApprovalRequest.objects.create(
        organization=organization,
        workflow=workflow,
        entity_type=entity_type,
        entity_id=entity_id,
        requester=requester,
        due_date=due_date,
        notes=notes,
        created_by=requester,
    )
    approvers = []
    for order, config in enumerate(steps, start=1):
        if not isinstance(config, dict):
            config = {"role": "administrator"}
        approver = None
        if config.get("approver"):
            approver = User.objects.filter(
                pk=config["approver"],
                memberships__organization=organization,
                memberships__is_active=True,
                is_active=True,
            ).first()
        if not approver:
            role = config.get("role") or "administrator"
            approver = (
                User.objects.filter(
                    memberships__organization=organization,
                    memberships__role=role,
                    memberships__is_active=True,
                    is_active=True,
                )
                .exclude(pk=requester.pk if requester else None)
                .order_by("username")
                .first()
            )
        step = ApprovalStep.objects.create(
            organization=organization,
            request=instance,
            step_order=order,
            approver_role=config.get("role") or "administrator",
            approver=approver,
            created_by=requester,
        )
        if approver:
            approvers.append(approver)
    notify_approvers(instance, approvers)
    return instance


def notify_approvers(approval_request, approvers):
    for approver in approvers:
        Notification.objects.get_or_create(
            organization=approval_request.organization,
            recipient=approver,
            dedupe_key=f"approval:{approval_request.pk}:{approval_request.current_step}",
            defaults={
                "title": "Approval requested",
                "body": f'An approval request for {approval_request.entity_type} is awaiting your decision.',
                "level": "info",
                "category": "approval",
                "related_url": f"/workflows/approvals/{approval_request.pk}",
            },
        )


def decide_approval(approval_request, user, role, decision, comment=""):
    if decision not in {"approve", "reject"}:
        raise ValidationError({"decision": "Decision must be approve or reject."})
    step = approval_request.steps.filter(status="pending").order_by("step_order").first()
    if not step:
        raise ValidationError({"detail": "No pending approval step."})
    is_admin = role == "administrator"
    if step.approver and step.approver_id != user.pk and not is_admin:
        raise PermissionDenied("You are not the assigned approver.")
    if not step.approver and step.approver_role != role and not is_admin:
        raise PermissionDenied("You are not authorized for this approval step.")

    step.status = "approved" if decision == "approve" else "rejected"
    step.decision = comment
    step.decided_at = timezone.now()
    step.save(update_fields=["status", "decision", "decided_at", "updated_at"])

    if decision == "reject":
        approval_request.status = "rejected"
        approval_request.decided_at = timezone.now()
        approval_request.save(update_fields=["status", "decided_at", "updated_at"])
        if approval_request.requester:
            Notification.objects.create(
                organization=approval_request.organization,
                recipient=approval_request.requester,
                title="Approval rejected",
                body=comment or f'Your {approval_request.entity_type} approval was rejected.',
                level="danger",
                category="approval",
                related_url=f"/workflows/approvals/{approval_request.pk}",
            )
        return approval_request

    next_step = approval_request.steps.filter(status="pending").order_by("step_order").first()
    if next_step:
        approval_request.current_step = next_step.step_order
        approval_request.save(update_fields=["current_step", "updated_at"])
        if next_step.approver:
            notify_approvers(approval_request, [next_step.approver])
    else:
        approval_request.status = "approved"
        approval_request.decided_at = timezone.now()
        approval_request.save(update_fields=["status", "decided_at", "updated_at"])
        if approval_request.requester:
            Notification.objects.create(
                organization=approval_request.organization,
                recipient=approval_request.requester,
                title="Approval completed",
                body=f'Your {approval_request.entity_type} approval was approved.',
                level="success",
                category="approval",
                related_url=f"/workflows/approvals/{approval_request.pk}",
            )
    return approval_request


def role_members(organization, role):
    return [
        membership.user
        for membership in Membership.objects.filter(
            organization=organization,
            role=role,
            is_active=True,
        ).select_related("user")
    ]
