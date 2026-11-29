from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.actions.models import CorrectiveAction
from apps.audits.models import Audit, AuditAssignment, AuditChecklist, AuditReport, Finding
from apps.compliance.models import (
    AssessmentResponse,
    ComplianceAssessment,
    Control,
    ControlMapping,
    Evidence,
    Framework,
    MonitoringPlan,
    Requirement,
)
from apps.documents.models import Document
from apps.incidents.models import ControlFailure, Escalation, Incident
from apps.policies.models import Policy, PolicyAcknowledgment, PolicyVersion, ReviewSchedule
from apps.risks.models import Risk, RiskCategory, RiskTreatment
from apps.tenancy.models import Department, Membership, Organization, RoleChoices
from apps.vendors.models import QuestionnaireTemplate, SecurityQuestionnaire, Vendor, VendorAssessment, VendorReview
from apps.workflows.models import ApprovalRequest, ApprovalWorkflow, EscalationRule, Notification, TaskAssignment
from apps.workflows.services import create_approval_request

User = get_user_model()


class Command(BaseCommand):
    help = "Create a realistic demo data set for the selected organization."

    def add_arguments(self, parser):
        parser.add_argument("--slug", default="acme")
        parser.add_argument("--admin-email", default="admin@risksphere.local")

    def handle(self, *args, **options):
        organization = Organization.objects.get(slug=options["slug"])
        admin = User.objects.get(username=options["admin_email"])
        today = timezone.localdate()
        users = {}
        for username, role, first, last in (
            ("auditor@risksphere.local", RoleChoices.AUDITOR, "Alex", "Auditor"),
            ("risk@risksphere.local", RoleChoices.RISK_MANAGER, "Riley", "Risk Manager"),
            ("manager@risksphere.local", RoleChoices.DEPARTMENT_MANAGER, "Morgan", "Manager"),
        ):
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={"email": username, "first_name": first, "last_name": last},
            )
            user.set_password("DemoPass123!")
            user.save()
            Membership.objects.update_or_create(
                organization=organization,
                user=user,
                defaults={"role": role, "is_active": True, "is_default": True},
            )
            users[role] = user

        departments = {}
        for name, code, manager in (
            ("Technology", "TECH", users[RoleChoices.DEPARTMENT_MANAGER]),
            ("Finance", "FIN", admin),
            ("Operations", "OPS", users[RoleChoices.RISK_MANAGER]),
        ):
            department, _ = Department.objects.get_or_create(
                organization=organization,
                code=code,
                defaults={"name": name, "manager": manager, "description": f"{name} department"},
            )
            departments[name] = department

        categories = {}
        for name, code in (
            ("Operational", "OPS"),
            ("Technology", "TECH"),
            ("Compliance", "COMP"),
            ("Third Party", "TPRM"),
        ):
            category, _ = RiskCategory.objects.get_or_create(
                organization=organization,
                code=code,
                defaults={"name": name, "description": f"{name} risk category", "created_by": admin},
            )
            categories[name] = category

        risk_definitions = [
            ("R-001", "Cloud service outage", categories["Technology"], departments["Technology"], 4, 5, 2, 3),
            ("R-002", "Regulatory reporting error", categories["Compliance"], departments["Finance"], 3, 5, 1, 4),
            ("R-003", "Vendor data breach", categories["Third Party"], departments["Technology"], 3, 4, 2, 4),
            ("R-004", "Privileged access misuse", categories["Technology"], departments["Technology"], 2, 5, 1, 3),
            ("R-005", "Business continuity gap", categories["Operational"], departments["Operations"], 4, 4, 2, 2),
            ("R-006", "Policy acknowledgment gap", categories["Compliance"], departments["Operations"], 3, 3, 1, 2),
            ("R-007", "Manual reconciliation error", categories["Operational"], departments["Finance"], 2, 3, 1, 2),
            ("R-008", "Cyber incident response delay", categories["Technology"], departments["Technology"], 4, 5, 3, 4),
        ]
        risks = {}
        for code, title, category, department, probability, impact, residual_p, residual_i in risk_definitions:
            risk, _ = Risk.objects.update_or_create(
                organization=organization,
                code=code,
                defaults={
                    "title": title,
                    "description": f"Enterprise risk: {title}.",
                    "category": category,
                    "department": department,
                    "owner": users[RoleChoices.RISK_MANAGER],
                    "status": "mitigating" if code in {"R-001", "R-003", "R-008"} else "monitoring",
                    "inherent_probability": probability,
                    "inherent_impact": impact,
                    "residual_probability": residual_p,
                    "residual_impact": residual_i,
                    "treatment_strategy": "mitigate",
                    "treatment_plan": f"Implement controls and monitor residual exposure for {title}.",
                    "target_date": today + timedelta(days=60),
                    "review_date": today + timedelta(days=30),
                    "created_by": admin,
                },
            )
            risks[code] = risk

        for code, action, progress, status in (
            ("R-001", "Implement cloud failover and resilience testing", 65, "in_progress"),
            ("R-003", "Complete enhanced vendor security review", 40, "in_progress"),
            ("R-008", "Update and rehearse incident response playbook", 25, "planned"),
        ):
            RiskTreatment.objects.get_or_create(
                organization=organization,
                risk=risks[code],
                action=action,
                defaults={
                    "owner": users[RoleChoices.RISK_MANAGER],
                    "due_date": today + timedelta(days=30),
                    "status": status,
                    "progress": progress,
                    "created_by": admin,
                },
            )

        document = self.document(
            organization,
            admin,
            "Evidence Pack - GRC Demo",
            b"RiskSphere demonstration evidence package. This is a synthetic document.\n",
        )
        framework = Framework.objects.filter(organization=organization).order_by("name").first()
        requirements = list(Requirement.objects.filter(organization=organization, framework=framework)[:4])
        controls = list(Control.objects.filter(organization=organization)[:3])
        if framework and requirements:
            for index, requirement in enumerate(requirements):
                ControlMapping.objects.get_or_create(
                    organization=organization,
                    requirement=requirement,
                    control=controls[index % len(controls)],
                    defaults={"coverage": "full", "created_by": admin},
                )
            assessment, _ = ComplianceAssessment.objects.get_or_create(
                organization=organization,
                framework=framework,
                title=f"{framework.name} Readiness Assessment",
                defaults={
                    "status": "in_progress",
                    "assessed_by": users[RoleChoices.AUDITOR],
                    "assessment_date": today,
                    "due_date": today + timedelta(days=14),
                    "notes": "Demonstration assessment with configurable statuses.",
                    "created_by": admin,
                },
            )
            statuses = ["compliant", "partial", "non_compliant", "compliant"]
            for requirement, response_status in zip(requirements, statuses):
                AssessmentResponse.objects.update_or_create(
                    organization=organization,
                    assessment=assessment,
                    requirement=requirement,
                    defaults={
                        "control": controls[requirements.index(requirement) % len(controls)],
                        "status": response_status,
                        "rating": 4 if response_status == "compliant" else 2,
                        "evidence": document,
                        "comments": "Synthetic demonstration response.",
                        "created_by": admin,
                    },
                )
            assessment.save()
            Evidence.objects.get_or_create(
                organization=organization,
                title="Control evidence register",
                defaults={
                    "document": document,
                    "requirement": requirements[0],
                    "control": controls[0],
                    "collected_by": users[RoleChoices.AUDITOR],
                    "valid_until": today + timedelta(days=180),
                    "source": "Internal evidence collection",
                    "created_by": admin,
                },
            )
            MonitoringPlan.objects.get_or_create(
                organization=organization,
                framework=framework,
                title=f"{framework.name} continuous monitoring",
                defaults={
                    "owner": users[RoleChoices.RISK_MANAGER],
                    "frequency": "quarterly",
                    "next_check_date": today + timedelta(days=45),
                    "status": "active",
                    "created_by": admin,
                },
            )

        audit, _ = Audit.objects.get_or_create(
            organization=organization,
            code="A-2026-001",
            defaults={
                "title": "Annual Internal Controls Audit",
                "description": "Independent review of key GRC controls.",
                "audit_type": "internal",
                "status": "in_progress",
                "scope": "Technology, Finance, and Operations",
                "objective": "Evaluate control design and operating effectiveness.",
                "framework": framework,
                "lead_auditor": users[RoleChoices.AUDITOR],
                "start_date": today - timedelta(days=10),
                "end_date": today + timedelta(days=10),
                "created_by": admin,
            },
        )
        AuditAssignment.objects.get_or_create(
            organization=organization,
            audit=audit,
            auditor=users[RoleChoices.AUDITOR],
            defaults={"assignment_role": "Lead Auditor", "status": "in_progress", "due_date": today + timedelta(days=7)},
        )
        for index, (title, status, result) in enumerate(
            (
                ("Policy approval evidence", "completed", "pass"),
                ("Access review evidence", "completed", "pass"),
                ("Incident response evidence", "in_progress", "pending"),
                ("Vendor due diligence evidence", "pending", "pending"),
            )
        ):
            AuditChecklist.objects.get_or_create(
                organization=organization,
                audit=audit,
                title=title,
                defaults={
                    "description": "Verify supporting evidence and operating effectiveness.",
                    "requirement": requirements[index % len(requirements)] if requirements else None,
                    "control": controls[index % len(controls)] if controls else None,
                    "status": status,
                    "result": result,
                    "completed_by": users[RoleChoices.AUDITOR] if status == "completed" else None,
                    "completed_at": timezone.now() if status == "completed" else None,
                    "created_by": admin,
                },
            )
        findings = []
        for code, title, severity in (
            ("F-001", "Access review evidence incomplete", "high"),
            ("F-002", "Vendor due diligence approval missing", "medium"),
        ):
            finding, _ = Finding.objects.get_or_create(
                organization=organization,
                code=code,
                defaults={
                    "audit": audit,
                    "title": title,
                    "description": f"Audit finding: {title}.",
                    "severity": severity,
                    "status": "in_progress",
                    "owner": users[RoleChoices.RISK_MANAGER],
                    "due_date": today + timedelta(days=14),
                    "recommendation": "Implement a documented remediation plan and provide evidence.",
                    "evidence": document,
                    "created_by": admin,
                },
            )
            findings.append(finding)
        AuditReport.objects.get_or_create(
            organization=organization,
            audit=audit,
            title="Annual Internal Controls Audit Report",
            defaults={
                "executive_summary": "The audit identified control improvements across access and vendor due diligence.",
                "status": "draft",
                "report_document": document,
                "prepared_by": users[RoleChoices.AUDITOR],
                "created_by": admin,
            },
        )

        policy, _ = Policy.objects.get_or_create(
            organization=organization,
            code="POL-001",
            defaults={
                "title": "Information Security Policy",
                "category": "Security",
                "description": "Defines information security responsibilities and control expectations.",
                "status": "draft",
                "owner": users[RoleChoices.RISK_MANAGER],
                "review_frequency_days": 365,
                "created_by": admin,
            },
        )
        version, _ = PolicyVersion.objects.get_or_create(
            policy=policy,
            version_number=1,
            defaults={
                "organization": organization,
                "title": "Information Security Policy v1",
                "content": "Synthetic policy content for demonstration.",
                "document": document,
                "status": "submitted",
                "change_summary": "Initial version",
                "created_by": admin,
            },
        )
        for user in [admin, users[RoleChoices.AUDITOR], users[RoleChoices.DEPARTMENT_MANAGER]]:
            acknowledgment, _ = PolicyAcknowledgment.objects.get_or_create(
                organization=organization,
                version=version,
                user=user,
                defaults={
                    "policy": policy,
                    "status": "acknowledged" if user != users[RoleChoices.DEPARTMENT_MANAGER] else "pending",
                    "acknowledged_at": timezone.now() if user != users[RoleChoices.DEPARTMENT_MANAGER] else None,
                    "due_date": today + timedelta(days=7),
                    "created_by": admin,
                },
            )
            acknowledgment.save()
        ReviewSchedule.objects.get_or_create(
            organization=organization,
            policy=policy,
            reviewer=users[RoleChoices.RISK_MANAGER],
            due_date=today + timedelta(days=30),
            defaults={"frequency_days": 365, "status": "pending", "created_by": admin},
        )

        vendor, _ = Vendor.objects.get_or_create(
            organization=organization,
            code="V-001",
            defaults={
                "name": "Northwind Cloud Services",
                "legal_name": "Northwind Cloud Services Ltd.",
                "category": "Cloud Infrastructure",
                "service_type": "Hosting",
                "contact_name": "Jordan Vendor",
                "contact_email": "vendor@northwind.example",
                "status": "under_review",
                "criticality": "high",
                "owner": users[RoleChoices.RISK_MANAGER],
                "next_review_date": today + timedelta(days=90),
                "created_by": admin,
            },
        )
        template, _ = QuestionnaireTemplate.objects.get_or_create(
            organization=organization,
            name="Standard Security Questionnaire",
            version="1.0",
            defaults={
                "questions": [
                    {"key": "soc2", "question": "Do you maintain a current SOC 2 report?", "type": "boolean"},
                    {"key": "encryption", "question": "Is data encrypted at rest and in transit?", "type": "boolean"},
                    {"key": "incident", "question": "Can you meet a 24-hour incident notification SLA?", "type": "boolean"},
                ],
                "is_active": True,
                "created_by": admin,
            },
        )
        assessment, _ = VendorAssessment.objects.get_or_create(
            organization=organization,
            vendor=vendor,
            title="Northwind Initial Risk Assessment",
            defaults={
                "status": "completed",
                "assessed_by": users[RoleChoices.RISK_MANAGER],
                "assessment_date": today - timedelta(days=5),
                "likelihood": 3,
                "impact": 5,
                "review_date": today + timedelta(days=180),
                "strengths": "SOC 2 Type II report provided.",
                "concerns": "Subprocessor transparency requires improvement.",
                "created_by": admin,
            },
        )
        SecurityQuestionnaire.objects.get_or_create(
            organization=organization,
            vendor=vendor,
            title="Northwind Security Questionnaire",
            defaults={
                "assessment": assessment,
                "template": template,
                "status": "completed",
                "responses": [
                    {"key": "soc2", "answer": True},
                    {"key": "encryption", "answer": True},
                    {"key": "incident", "answer": False},
                ],
                "completed_at": timezone.now(),
                "created_by": admin,
            },
        )
        VendorReview.objects.get_or_create(
            organization=organization,
            vendor=vendor,
            reviewer=users[RoleChoices.RISK_MANAGER],
            review_date=today - timedelta(days=2),
            defaults={
                "assessment": assessment,
                "rating": 3,
                "decision": "conditional",
                "strengths": "Strong encryption posture.",
                "concerns": "Confirm incident notification SLA.",
                "next_review_date": today + timedelta(days=90),
                "created_by": admin,
            },
        )

        control = controls[0] if controls else None
        failure, _ = ControlFailure.objects.get_or_create(
            organization=organization,
            code="CF-001",
            defaults={
                "title": "Access review control failure",
                "description": "Quarterly access review was not completed within the required window.",
                "control": control,
                "severity": "high",
                "status": "remediating",
                "owner": users[RoleChoices.RISK_MANAGER],
                "impact": "Unreviewed privileged access may persist.",
                "evidence": document,
                "created_by": admin,
            },
        )
        incident, _ = Incident.objects.get_or_create(
            organization=organization,
            code="INC-001",
            defaults={
                "title": "Late privileged access review",
                "incident_type": "control_failure",
                "severity": "high",
                "status": "investigating",
                "description": "Access review exceeded the defined service level.",
                "reported_by": users[RoleChoices.AUDITOR],
                "owner": users[RoleChoices.RISK_MANAGER],
                "control": control,
                "control_failure": failure,
                "impact": "Potential unauthorized access exposure.",
                "evidence": document,
                "created_by": admin,
            },
        )
        Escalation.objects.get_or_create(
            organization=organization,
            incident=incident,
            level=1,
            defaults={
                "escalated_to": admin,
                "reason": "High-severity incident exceeded initial response window.",
                "status": "acknowledged",
                "acknowledged_at": timezone.now(),
                "created_by": admin,
            },
        )
        for finding in findings:
            CorrectiveAction.objects.get_or_create(
                organization=organization,
                finding=finding,
                title=f"Remediate: {finding.title}",
                defaults={
                    "description": "Develop and execute a documented remediation plan.",
                    "owner": users[RoleChoices.RISK_MANAGER],
                    "due_date": today + timedelta(days=10),
                    "status": "in_progress",
                    "priority": finding.severity,
                    "progress": 35,
                    "created_by": admin,
                },
            )
        CorrectiveAction.objects.get_or_create(
            organization=organization,
            incident=incident,
            title="Complete privileged access recertification",
            defaults={
                "description": "Recertify all privileged accounts and attach evidence.",
                "owner": users[RoleChoices.RISK_MANAGER],
                "due_date": today - timedelta(days=2),
                "status": "in_progress",
                "priority": "high",
                "progress": 60,
                "created_by": admin,
            },
        )

        workflow, _ = ApprovalWorkflow.objects.get_or_create(
            organization=organization,
            code="POLICY-APPROVAL",
            defaults={
                "name": "Policy Approval Workflow",
                "entity_type": "policy_version",
                "description": "Two-step approval for policy versions.",
                "steps": [{"role": "risk_manager"}, {"role": "administrator"}],
                "created_by": admin,
            },
        )
        ApprovalRequest.objects.filter(
            organization=organization,
            entity_type="policy_version",
            entity_id=version.pk,
        ).delete()
        create_approval_request(
            organization=organization,
            entity_type="policy_version",
            entity_id=version.pk,
            requester=users[RoleChoices.RISK_MANAGER],
            workflow=workflow,
            due_date=today + timedelta(days=7),
            notes="Approve Information Security Policy v1.",
        )
        task, _ = TaskAssignment.objects.get_or_create(
            organization=organization,
            title="Attach approval evidence",
            defaults={
                "description": "Upload the signed approval record for the policy version.",
                "assigned_to": users[RoleChoices.DEPARTMENT_MANAGER],
                "assigned_by": admin,
                "due_date": today - timedelta(days=1),
                "status": "pending",
                "priority": "high",
                "created_by": admin,
            },
        )
        Notification.objects.get_or_create(
            organization=organization,
            recipient=users[RoleChoices.DEPARTMENT_MANAGER],
            dedupe_key=f"demo-task:{task.pk}",
            defaults={
                "title": "Demo task requires attention",
                "body": "Attach approval evidence for the information security policy.",
                "level": "warning",
                "category": "task",
                "related_url": "/workflows/tasks",
            },
        )
        EscalationRule.objects.get_or_create(
            organization=organization,
            name="Escalate overdue high actions",
            defaults={
                "entity_type": "corrective_action",
                "condition_days": 5,
                "escalate_to_role": "administrator",
                "action_type": "notification",
                "is_active": True,
                "created_by": admin,
            },
        )
        self.stdout.write(self.style.SUCCESS("Demo data created for organization " + organization.name))

    def document(self, organization, user, title, content):
        upload = SimpleUploadedFile("grc-evidence.txt", content, content_type="text/plain")
        import hashlib

        document, _ = Document.objects.get_or_create(
            organization=organization,
            title=title,
            defaults={
                "file": upload,
                "original_name": "grc-evidence.txt",
                "content_type": "text/plain",
                "size": len(content),
                "checksum": hashlib.sha256(content).hexdigest(),
                "classification": "confidential",
                "tags": ["demo", "evidence"],
                "created_by": user,
            },
        )
        return document
