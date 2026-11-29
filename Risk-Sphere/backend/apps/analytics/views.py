from collections import Counter

from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, Q
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from apps.actions.models import CorrectiveAction
from apps.audits.models import Audit, AuditChecklist, Finding
from apps.compliance.models import (
    AssessmentResponse,
    ComplianceAssessment,
    Control,
    ControlMapping,
    Framework,
    MonitoringPlan,
)
from apps.core.permissions import TenantReadOnlyPermission
from apps.core.tenant import get_request_organization
from apps.documents.models import Document
from apps.incidents.models import ControlFailure, Incident
from apps.policies.models import Policy, PolicyAcknowledgment, PolicyVersion, ReviewSchedule
from apps.risks.models import Risk
from apps.tenancy.models import Membership
from apps.vendors.models import Vendor, VendorAssessment, VendorReview
from apps.workflows.models import ApprovalRequest, ApprovalStep, Notification, TaskAssignment

User = get_user_model()


def organization_or_none(request):
    return get_request_organization(request)


def month_start(value, offset=0):
    index = value.year * 12 + value.month - 1 - offset
    year, month = divmod(index, 12)
    return value.replace(year=year, month=month + 1, day=1)


def counter_items(values, labels):
    counts = Counter(values)
    return [{"label": label, "count": counts.get(label, 0)} for label in labels]


class AnalyticsViewSet(ViewSet):
    permission_classes = [TenantReadOnlyPermission]

    def list(self, request):
        organization = organization_or_none(request)
        if not organization:
            return Response({"detail": "No organization selected."}, status=403)

        risks = Risk.objects.filter(organization=organization)
        level_counts = Counter(risks.values_list("inherent_level", flat=True))
        status_counts = Counter(risks.values_list("status", flat=True))
        audits = Audit.objects.filter(organization=organization)
        completed_audits = audits.filter(status="completed").count()
        findings = Finding.objects.filter(organization=organization)
        actions = CorrectiveAction.objects.filter(organization=organization)
        today = timezone.localdate()
        frameworks = Framework.objects.filter(organization=organization)
        assessment_scores = [
            float(value)
            for value in ComplianceAssessment.objects.filter(organization=organization).values_list("score", flat=True)
        ]

        return Response(
            {
                "summary": {
                    "total_risks": risks.count(),
                    "open_risks": risks.exclude(status="closed").count(),
                    "critical_risks": risks.filter(inherent_level="critical").count(),
                    "frameworks": frameworks.count(),
                    "requirements": sum(framework.requirements.count() for framework in frameworks),
                    "control_mappings": ControlMapping.objects.filter(organization=organization).count(),
                    "average_compliance_score": (
                        round(sum(assessment_scores) / len(assessment_scores), 2) if assessment_scores else 0
                    ),
                    "total_audits": audits.count(),
                    "active_audits": audits.filter(status="in_progress").count(),
                    "completed_audits": completed_audits,
                    "open_findings": findings.filter(status__in=["open", "in_progress"]).count(),
                    "overdue_actions": actions.filter(due_date__lt=today).exclude(
                        status__in=["completed", "cancelled"]
                    ).count(),
                    "open_incidents": Incident.objects.filter(
                        organization=organization,
                        status__in=["open", "investigating", "contained"],
                    ).count(),
                    "vendors": Vendor.objects.filter(organization=organization).count(),
                    "high_risk_vendors": VendorAssessment.objects.filter(
                        organization=organization,
                        risk_level__in=["high", "critical"],
                    ).values("vendor").distinct().count(),
                    "documents": Document.objects.filter(organization=organization).count(),
                    "unread_notifications": Notification.objects.filter(
                        organization=organization,
                        recipient=request.user,
                        is_read=False,
                    ).count(),
                },
                "risk_levels": [
                    {"level": level, "count": level_counts.get(level, 0)}
                    for level in ["low", "medium", "high", "critical"]
                ],
                "risk_statuses": [
                    {"status": status, "count": count} for status, count in sorted(status_counts.items())
                ],
                "audit_completion": {
                    "completed": completed_audits,
                    "in_progress": audits.filter(status="in_progress").count(),
                    "planned": audits.filter(status="planned").count(),
                },
                "recent_risks": [
                    {
                        "id": str(risk.pk),
                        "title": risk.title,
                        "level": risk.inherent_level,
                        "score": risk.inherent_score,
                        "status": risk.status,
                    }
                    for risk in risks.select_related("category").order_by("-created_at")[:5]
                ],
                "recent_incidents": [
                    {
                        "id": str(incident.pk),
                        "title": incident.title,
                        "severity": incident.severity,
                        "status": incident.status,
                        "detected_at": incident.detected_at,
                    }
                    for incident in Incident.objects.filter(organization=organization).order_by("-detected_at")[:5]
                ],
            }
        )

    @action(detail=False, methods=["get"], url_path="risk-heatmap")
    def risk_heatmap(self, request):
        organization = organization_or_none(request)
        matrix = [[0 for _ in range(5)] for _ in range(5)]
        residual = [[0 for _ in range(5)] for _ in range(5)]
        inherent_rows = Risk.objects.filter(organization=organization).values(
            "inherent_probability", "inherent_impact"
        ).annotate(count=Count("id"))
        for row in inherent_rows:
            matrix[row["inherent_probability"] - 1][row["inherent_impact"] - 1] = row["count"]
        residual_rows = Risk.objects.filter(organization=organization).values(
            "residual_probability", "residual_impact"
        ).annotate(count=Count("id"))
        for row in residual_rows:
            residual[row["residual_probability"] - 1][row["residual_impact"] - 1] = row["count"]
        return Response({"inherent": matrix, "residual": residual, "axes": [1, 2, 3, 4, 5]})

    @action(detail=False, methods=["get"], url_path="compliance-scores")
    def compliance_scores(self, request):
        organization = organization_or_none(request)
        results = []
        for framework in Framework.objects.filter(organization=organization):
            responses = list(
                AssessmentResponse.objects.filter(
                    organization=organization,
                    assessment__framework=framework,
                ).values_list("status", flat=True)
            )
            counts = Counter(responses)
            applicable = [status for status in responses if status != "not_applicable"]
            weights = {"compliant": 100, "partial": 50, "non_compliant": 0}
            score = (
                round(sum(weights.get(status, 0) for status in applicable) / len(applicable), 2)
                if applicable
                else 0
            )
            results.append(
                {
                    "id": str(framework.pk),
                    "name": framework.name,
                    "code": framework.code,
                    "score": score,
                    "requirements": framework.requirements.count(),
                    "responses": len(responses),
                    "compliant": counts.get("compliant", 0),
                    "partial": counts.get("partial", 0),
                    "non_compliant": counts.get("non_compliant", 0),
                    "not_applicable": counts.get("not_applicable", 0),
                }
            )
        return Response(results)

    @action(detail=False, methods=["get"], url_path="audit-completion")
    def audit_completion(self, request):
        organization = organization_or_none(request)
        results = []
        for audit in Audit.objects.filter(organization=organization).prefetch_related("checklists"):
            total = audit.checklists.count()
            completed = audit.checklists.filter(status="completed").count()
            results.append(
                {
                    "id": str(audit.pk),
                    "title": audit.title,
                    "status": audit.status,
                    "total_checklists": total,
                    "completed_checklists": completed,
                    "completion": round(completed * 100 / total, 2) if total else 0,
                    "findings": audit.findings.count(),
                    "open_findings": audit.findings.filter(status__in=["open", "in_progress"]).count(),
                }
            )
        return Response(results)

    @action(detail=False, methods=["get"], url_path="overdue-actions")
    def overdue_actions(self, request):
        organization = organization_or_none(request)
        if not organization:
            return Response([])
        today = timezone.localdate()
        items = []
        for action in CorrectiveAction.objects.filter(
            organization=organization,
            due_date__lt=today,
        ).exclude(status__in=["completed", "cancelled"]):
            items.append(
                {
                    "id": str(action.pk),
                    "type": "corrective_action",
                    "title": action.title,
                    "due_date": action.due_date,
                    "owner": action.owner_id,
                    "priority": action.priority,
                    "status": action.status,
                }
            )
        for task in TaskAssignment.objects.filter(
            organization=organization,
            due_date__lt=today,
        ).exclude(status__in=["completed", "cancelled"]):
            items.append(
                {
                    "id": str(task.pk),
                    "type": "task",
                    "title": task.title,
                    "due_date": task.due_date,
                    "owner": task.assigned_to_id,
                    "priority": task.priority,
                    "status": task.status,
                }
            )
        for finding in Finding.objects.filter(organization=organization, due_date__lt=today).exclude(
            status__in=["resolved", "closed"]
        ):
            items.append(
                {
                    "id": str(finding.pk),
                    "type": "finding",
                    "title": finding.title,
                    "due_date": finding.due_date,
                    "owner": finding.owner_id,
                    "priority": finding.severity,
                    "status": finding.status,
                }
            )
        for review in ReviewSchedule.objects.filter(organization=organization, due_date__lt=today).exclude(
            status="completed"
        ):
            items.append(
                {
                    "id": str(review.pk),
                    "type": "policy_review",
                    "title": f"Review: {review.policy.title}",
                    "due_date": review.due_date,
                    "owner": review.reviewer_id,
                    "priority": "medium",
                    "status": review.status,
                }
            )
        items.sort(key=lambda item: item["due_date"] or today)
        return Response(items)

    @action(detail=False, methods=["get"], url_path="department-comparison")
    def department_comparison(self, request):
        organization = organization_or_none(request)
        results = []
        departments = Risk.objects.filter(organization=organization, department__isnull=False).values(
            "department_id", "department__name"
        ).annotate(
            risk_count=Count("id"),
            average_inherent=Avg("inherent_score"),
            average_residual=Avg("residual_score"),
            critical_count=Count("id", filter=Q(inherent_level="critical")),
        )
        for row in departments:
            results.append(
                {
                    "id": str(row["department_id"]),
                    "name": row["department__name"],
                    "risk_count": row["risk_count"],
                    "average_inherent": round(row["average_inherent"] or 0, 2),
                    "average_residual": round(row["average_residual"] or 0, 2),
                    "critical_count": row["critical_count"],
                    "overdue_actions": CorrectiveAction.objects.filter(
                        organization=organization,
                        due_date__lt=timezone.localdate(),
                        incident__owner__memberships__organization=organization,
                        incident__owner__memberships__department_id=row["department_id"],
                    ).count(),
                }
            )
        return Response(results)

    @action(detail=False, methods=["get"], url_path="trends")
    def trends(self, request):
        organization = organization_or_none(request)
        if not organization:
            return Response([])
        current = timezone.localdate().replace(day=1)
        months = [month_start(current, offset) for offset in range(5, -1, -1)]
        results = []
        for start in months:
            end = month_start(start, -1)
            period = {
                "risks": Risk,
                "incidents": Incident,
                "findings": Finding,
                "corrective_actions": CorrectiveAction,
                "vendors": Vendor,
            }
            counts = {
                name: model.objects.filter(
                    organization=organization,
                    created_at__date__gte=start,
                    created_at__date__lt=end,
                ).count()
                for name, model in period.items()
            }
            results.append({"month": start.strftime("%Y-%m"), **counts})
        return Response(results)

    @action(detail=False, methods=["get"], url_path="policy-compliance")
    def policy_compliance(self, request):
        organization = organization_or_none(request)
        if not organization:
            return Response({"summary": {}, "acknowledgment_statuses": [], "policies": []})
        policies = Policy.objects.filter(organization=organization)
        acknowledgments = PolicyAcknowledgment.objects.filter(organization=organization)
        versions = PolicyVersion.objects.filter(organization=organization)
        reviews = ReviewSchedule.objects.filter(organization=organization)
        today = timezone.localdate()
        acknowledged = acknowledgments.filter(status="acknowledged").count()
        total = acknowledgments.count()
        policy_rows = []
        for policy in policies:
            policy_acks = acknowledgments.filter(policy=policy)
            policy_total = policy_acks.count()
            policy_done = policy_acks.filter(status="acknowledged").count()
            policy_rows.append(
                {
                    "id": str(policy.pk),
                    "title": policy.title,
                    "status": policy.status,
                    "next_review_date": policy.next_review_date,
                    "acknowledgments": policy_total,
                    "acknowledged": policy_done,
                    "acknowledgment_rate": round(policy_done * 100 / policy_total, 2) if policy_total else 0,
                }
            )
        return Response(
            {
                "summary": {
                    "policies": policies.count(),
                    "approved_policies": policies.filter(status="approved").count(),
                    "approved_versions": versions.filter(status="approved").count(),
                    "acknowledgments": total,
                    "acknowledged": acknowledged,
                    "acknowledgment_rate": round(acknowledged * 100 / total, 2) if total else 0,
                    "overdue_reviews": reviews.filter(due_date__lt=today).exclude(status="completed").count(),
                },
                "acknowledgment_statuses": counter_items(
                    acknowledgments.values_list("status", flat=True),
                    ["pending", "acknowledged", "declined"],
                ),
                "policies": policy_rows,
            }
        )

    @action(detail=False, methods=["get"], url_path="vendor-risk")
    def vendor_risk(self, request):
        organization = organization_or_none(request)
        if not organization:
            return Response({"summary": {}, "criticality": [], "risk_levels": [], "statuses": [], "vendors": []})
        vendors = Vendor.objects.filter(organization=organization)
        assessments = VendorAssessment.objects.filter(organization=organization)
        latest = {}
        for assessment in assessments.order_by("vendor_id", "-assessment_date", "-created_at"):
            latest.setdefault(assessment.vendor_id, assessment)
        assessment_counts = Counter(assessments.values_list("vendor_id", flat=True))
        rows = []
        for vendor in vendors:
            current = latest.get(vendor.pk)
            rows.append(
                {
                    "id": str(vendor.pk),
                    "name": vendor.name,
                    "criticality": vendor.criticality,
                    "status": vendor.status,
                    "risk_level": current.risk_level if current else None,
                    "risk_score": current.risk_score if current else 0,
                    "assessments": assessment_counts.get(vendor.pk, 0),
                }
            )
        rows.sort(key=lambda item: item["risk_score"], reverse=True)
        return Response(
            {
                "summary": {
                    "vendors": vendors.count(),
                    "assessments": assessments.count(),
                    "reviews": VendorReview.objects.filter(organization=organization).count(),
                    "high_risk_vendors": sum(
                        1 for item in rows if item["risk_level"] in {"high", "critical"}
                    ),
                    "under_review": vendors.filter(status="under_review").count(),
                },
                "criticality": counter_items(
                    vendors.values_list("criticality", flat=True),
                    ["low", "medium", "high", "critical"],
                ),
                "risk_levels": counter_items(
                    assessments.values_list("risk_level", flat=True),
                    ["low", "medium", "high", "critical"],
                ),
                "statuses": counter_items(
                    vendors.values_list("status", flat=True),
                    ["pending", "under_review", "approved", "rejected", "suspended"],
                ),
                "vendors": rows[:10],
            }
        )

    @action(detail=False, methods=["get"], url_path="control-effectiveness")
    def control_effectiveness(self, request):
        organization = organization_or_none(request)
        if not organization:
            return Response({"summary": {}, "checklist_results": [], "findings": [], "failures": [], "coverage": []})
        controls = Control.objects.filter(organization=organization)
        mappings = ControlMapping.objects.filter(organization=organization)
        checklists = AuditChecklist.objects.filter(organization=organization)
        failures = ControlFailure.objects.filter(organization=organization)
        return Response(
            {
                "summary": {
                    "controls": controls.count(),
                    "active_controls": controls.filter(is_active=True).count(),
                    "mappings": mappings.count(),
                    "monitoring_plans": MonitoringPlan.objects.filter(organization=organization).count(),
                    "open_failures": failures.exclude(status__in=["resolved", "closed"]).count(),
                    "passed_checks": checklists.filter(result="pass").count(),
                    "failed_checks": checklists.filter(result="fail").count(),
                },
                "checklist_results": counter_items(
                    checklists.values_list("result", flat=True),
                    ["pending", "pass", "fail", "not_applicable"],
                ),
                "findings": counter_items(
                    Finding.objects.filter(organization=organization).values_list("severity", flat=True),
                    ["low", "medium", "high", "critical"],
                ),
                "failures": counter_items(
                    failures.values_list("status", flat=True),
                    ["detected", "investigating", "remediating", "resolved"],
                ),
                "coverage": counter_items(
                    mappings.values_list("coverage", flat=True),
                    ["full", "partial", "none"],
                ),
            }
        )

    @action(detail=False, methods=["get"], url_path="workload")
    def workload(self, request):
        organization = organization_or_none(request)
        if not organization:
            return Response({"summary": {}, "approvals": [], "tasks": [], "notifications": [], "team": []})
        membership = Membership.objects.filter(
            organization=organization,
            user=request.user,
            is_active=True,
        ).first()
        role = membership.role if membership else None
        pending_steps = Q(steps__status="pending") & (
            Q(steps__approver=request.user)
            | (Q(steps__approver__isnull=True) & Q(steps__approver_role=role))
        )
        approvals = ApprovalRequest.objects.filter(
            organization=organization,
            status="pending",
        ).filter(pending_steps).distinct()
        tasks = TaskAssignment.objects.filter(
            organization=organization,
            assigned_to=request.user,
        ).exclude(status__in=["completed", "cancelled"])
        notifications = Notification.objects.filter(
            organization=organization,
            recipient=request.user,
            is_read=False,
        )
        actions = CorrectiveAction.objects.filter(
            organization=organization,
            owner=request.user,
        ).exclude(status__in=["completed", "cancelled"])
        findings = Finding.objects.filter(
            organization=organization,
            owner=request.user,
        ).exclude(status__in=["resolved", "closed"])
        team = []
        members = User.objects.filter(
            memberships__organization=organization,
            memberships__is_active=True,
        ).distinct()
        for member in members:
            member_tasks = TaskAssignment.objects.filter(
                organization=organization,
                assigned_to=member,
            ).exclude(status__in=["completed", "cancelled"]).count()
            member_approvals = ApprovalStep.objects.filter(
                organization=organization,
                status="pending",
                approver=member,
            ).count()
            member_actions = CorrectiveAction.objects.filter(
                organization=organization,
                owner=member,
            ).exclude(status__in=["completed", "cancelled"]).count()
            team.append(
                {
                    "id": str(member.pk),
                    "name": f"{member.first_name} {member.last_name}".strip() or member.username,
                    "tasks": member_tasks,
                    "approvals": member_approvals,
                    "actions": member_actions,
                    "total": member_tasks + member_approvals + member_actions,
                }
            )
        team.sort(key=lambda item: item["total"], reverse=True)
        return Response(
            {
                "summary": {
                    "approvals": approvals.count(),
                    "tasks": tasks.count(),
                    "unread_notifications": notifications.count(),
                    "corrective_actions": actions.count(),
                    "findings": findings.count(),
                },
                "approvals": [
                    {
                        "id": str(item["id"]),
                        "entity_type": item["entity_type"],
                        "entity_id": str(item["entity_id"]),
                        "due_date": item["due_date"],
                        "created_at": item["created_at"],
                    }
                    for item in approvals.values("id", "entity_type", "entity_id", "due_date", "created_at")[:10]
                ],
                "tasks": [
                    {
                        "id": str(item["id"]),
                        "title": item["title"],
                        "priority": item["priority"],
                        "status": item["status"],
                        "due_date": item["due_date"],
                    }
                    for item in tasks.values("id", "title", "priority", "status", "due_date")[:10]
                ],
                "notifications": [
                    {
                        "id": str(item["id"]),
                        "title": item["title"],
                        "level": item["level"],
                        "related_url": item["related_url"],
                        "created_at": item["created_at"],
                    }
                    for item in notifications.values("id", "title", "level", "related_url", "created_at")[:10]
                ],
                "team": team[:10],
            }
        )
