from celery import shared_task
from django.utils import timezone


@shared_task
def process_overdue_items():
    from apps.actions.models import CorrectiveAction
    from apps.audits.models import Finding
    from apps.policies.models import ReviewSchedule
    from apps.vendors.models import VendorAssessment
    from apps.workflows.models import Notification, TaskAssignment

    today = timezone.localdate()
    created = 0
    task_items = TaskAssignment.objects.filter(
        due_date__lt=today,
        status__in=["pending", "in_progress"],
    ).select_related("organization", "assigned_to")
    for task in task_items:
        _, was_created = Notification.objects.get_or_create(
            organization=task.organization,
            recipient=task.assigned_to,
            dedupe_key=f"task:{task.id}:{today.isoformat()}",
            defaults={
                "title": "Task overdue",
                "body": f'"{task.title}" was due on {task.due_date.isoformat()}.',
                "level": "warning",
                "category": "overdue",
                "related_url": f"/workflows/tasks/{task.id}",
            },
        )
        created += int(was_created)

    action_items = CorrectiveAction.objects.filter(
        due_date__lt=today,
        status__in=["open", "in_progress", "escalated"],
    ).select_related("organization", "owner")
    for action in action_items:
        if not action.owner:
            continue
        _, was_created = Notification.objects.get_or_create(
            organization=action.organization,
            recipient=action.owner,
            dedupe_key=f"action:{action.id}:{today.isoformat()}",
            defaults={
                "title": "Corrective action overdue",
                "body": f'"{action.title}" was due on {action.due_date.isoformat()}.',
                "level": "danger",
                "category": "overdue",
                "related_url": f"/actions/{action.id}",
            },
        )
        created += int(was_created)

    finding_items = Finding.objects.filter(
        due_date__lt=today,
        status__in=["open", "in_progress"],
    ).select_related("organization", "owner")
    for finding in finding_items:
        if not finding.owner:
            continue
        _, was_created = Notification.objects.get_or_create(
            organization=finding.organization,
            recipient=finding.owner,
            dedupe_key=f"finding:{finding.id}:{today.isoformat()}",
            defaults={
                "title": "Audit finding overdue",
                "body": f'"{finding.title}" was due on {finding.due_date.isoformat()}.',
                "level": "danger",
                "category": "overdue",
                "related_url": f"/audits/findings/{finding.id}",
            },
        )
        created += int(was_created)

    review_items = ReviewSchedule.objects.filter(
        due_date__lt=today,
        status__in=["pending", "in_progress"],
    ).select_related("organization", "reviewer")
    for review in review_items:
        if not review.reviewer:
            continue
        _, was_created = Notification.objects.get_or_create(
            organization=review.organization,
            recipient=review.reviewer,
            dedupe_key=f"review:{review.id}:{today.isoformat()}",
            defaults={
                "title": "Policy review overdue",
                "body": f'Review for "{review.policy.title}" was due on {review.due_date.isoformat()}.',
                "level": "warning",
                "category": "overdue",
                "related_url": f"/policies/{review.policy_id}",
            },
        )
        created += int(was_created)

    assessment_items = VendorAssessment.objects.filter(
        review_date__lt=today,
        status="completed",
    ).select_related("organization", "assessed_by")
    for assessment in assessment_items:
        if not assessment.assessed_by:
            continue
        _, was_created = Notification.objects.get_or_create(
            organization=assessment.organization,
            recipient=assessment.assessed_by,
            dedupe_key=f"vendor:{assessment.id}:{today.isoformat()}",
            defaults={
                "title": "Vendor reassessment due",
                "body": f'"{assessment.vendor.name}" is due for reassessment.',
                "level": "info",
                "category": "vendor",
                "related_url": f"/vendors/{assessment.vendor_id}",
            },
        )
        created += int(was_created)

    return {"notifications_created": created}


@shared_task
def send_management_digest():
    from django.db.models import Count

    from apps.risks.models import Risk
    from apps.workflows.models import Notification
    from apps.tenancy.models import Membership

    digest = []
    for organization in Membership.objects.values_list("organization", flat=True).distinct():
        critical_risks = Risk.objects.filter(
            organization_id=organization,
            status__in=["open", "assessing", "mitigating"],
            inherent_level="critical",
        ).count()
        digest.append((organization, critical_risks))

    created = 0
    for organization_id, critical_risks in digest:
        admins = Membership.objects.filter(
            organization_id=organization_id,
            role="administrator",
            is_active=True,
        ).select_related("user")
        for membership in admins:
            _, was_created = Notification.objects.get_or_create(
                organization_id=organization_id,
                recipient=membership.user,
                dedupe_key=f"digest:{organization_id}:{timezone.localdate().isoformat()}",
                defaults={
                    "title": "Daily GRC digest",
                    "body": f"Critical risks requiring attention: {critical_risks}.",
                    "level": "info",
                    "category": "digest",
                    "related_url": "/analytics",
                },
            )
            created += int(was_created)
    return {"digest_notifications_created": created}
