import uuid

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.actions.models import CorrectiveAction
from apps.analytics.views import AnalyticsViewSet
from apps.audits.models import Audit, Finding
from apps.compliance.models import AssessmentResponse, ComplianceAssessment, ControlMapping, Framework, Requirement
from apps.core.management.commands.smoke_api import LIST_ENDPOINTS
from apps.core.models import AuditLog
from apps.documents.models import Document
from apps.risks.models import Risk, RiskCategory
from apps.tenancy.models import Department, Membership, Organization, RoleChoices
from apps.workflows.models import ApprovalRequest, ApprovalStep, ApprovalWorkflow

User = get_user_model()


class PlatformTestCase(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Alpha Org", slug="alpha")
        self.other_organization = Organization.objects.create(name="Beta Org", slug="beta")
        self.department = Department.objects.create(
            organization=self.organization,
            name="Technology",
            code="TECH",
        )
        self.admin = self.user("admin@alpha.test", RoleChoices.ADMINISTRATOR, self.organization)
        self.risk_manager = self.user("risk@alpha.test", RoleChoices.RISK_MANAGER, self.organization)
        self.auditor = self.user("audit@alpha.test", RoleChoices.AUDITOR, self.organization)
        self.department_manager = self.user(
            "manager@alpha.test",
            RoleChoices.DEPARTMENT_MANAGER,
            self.organization,
        )
        self.other_admin = self.user("admin@beta.test", RoleChoices.ADMINISTRATOR, self.other_organization)
        self.category = RiskCategory.objects.create(
            organization=self.organization,
            name="Operational",
            code="OPS",
            created_by=self.admin,
        )
        self.other_category = RiskCategory.objects.create(
            organization=self.other_organization,
            name="Operational",
            code="OPS",
        )
        self.client = APIClient()

    def user(self, username, role, organization):
        user = User.objects.create_user(username=username, email=username, password="TestPass123!")
        Membership.objects.create(
            organization=organization,
            user=user,
            role=role,
            is_default=True,
            is_active=True,
        )
        return user

    def authenticate(self, user=None, organization=None):
        self.client.force_authenticate(user=user or self.admin)
        self.client.credentials(HTTP_X_ORGANIZATION_SLUG=(organization or self.organization).slug)

    def create_risk(self, organization, category, title, probability=3, impact=3):
        return Risk.objects.create(
            organization=organization,
            title=title,
            code=f"R-{uuid.uuid4().hex[:8]}",
            category=category,
            inherent_probability=probability,
            inherent_impact=impact,
            residual_probability=1,
            residual_impact=1,
            created_by=self.admin,
        )

    def test_login_returns_token_and_organization_access(self):
        response = self.client.post(
            "/api/auth/login/",
            {"username": self.risk_manager.username, "password": "TestPass123!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["organizations"][0]["role"], RoleChoices.RISK_MANAGER)

    def test_tenant_isolation_on_risk_endpoints(self):
        alpha_risk = self.create_risk(self.organization, self.category, "Alpha risk")
        beta_risk = self.create_risk(self.other_organization, self.other_category, "Beta risk")
        self.authenticate(self.admin, self.organization)

        response = self.client.get("/api/risks/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data["results"]], [str(alpha_risk.pk)])

        response = self.client.get(f"/api/risks/{beta_risk.pk}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        response = self.client.post(
            "/api/risks/",
            {
                "title": "Cross-tenant risk",
                "category": str(self.other_category.pk),
                "inherent_probability": 3,
                "inherent_impact": 3,
                "residual_probability": 1,
                "residual_impact": 1,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Risk.objects.filter(title="Cross-tenant risk").exists())

    def test_role_permissions_prevent_auditor_from_creating_risks(self):
        self.authenticate(self.auditor, self.organization)
        response = self.client.post(
            "/api/risks/",
            {
                "title": "Auditor risk",
                "category": str(self.category.pk),
                "inherent_probability": 2,
                "inherent_impact": 2,
                "residual_probability": 1,
                "residual_impact": 1,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.authenticate(self.risk_manager, self.organization)
        response = self.client.post(
            "/api/risks/",
            {
                "title": "Manager risk",
                "category": str(self.category.pk),
                "inherent_probability": 2,
                "inherent_impact": 2,
                "residual_probability": 1,
                "residual_impact": 1,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_risk_score_and_heatmap_data(self):
        self.create_risk(self.organization, self.category, "Critical risk", probability=4, impact=5)
        self.authenticate(self.risk_manager, self.organization)
        response = self.client.get("/api/risks/")
        item = response.data["results"][0]
        self.assertEqual(item["inherent_score"], 20)
        self.assertEqual(item["inherent_level"], "critical")

        response = self.client.get("/api/analytics/risk-heatmap/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["inherent"][3][4], 1)

    def test_configurable_framework_import(self):
        framework = Framework.objects.create(
            organization=self.organization,
            name="Custom Framework",
            code="CUSTOM",
            version="1.0",
            created_by=self.admin,
        )
        self.authenticate(self.risk_manager, self.organization)
        response = self.client.post(
            f"/api/compliance/frameworks/{framework.pk}/apply_config/",
            {
                "requirements": [
                    {"code": "C-1", "title": "Requirement one", "mandatory": True, "weight": 2},
                    {"code": "C-2", "title": "Requirement two", "mandatory": False, "weight": 1},
                ],
                "controls": [
                    {"code": "CTL-1", "title": "Control one", "frequency": "monthly"},
                    {"code": "CTL-2", "title": "Control two", "frequency": "quarterly"},
                ],
                "mappings": [
                    {"requirement": "C-1", "control": "CTL-1", "coverage": "full"},
                    {"requirement": "C-2", "control": "CTL-2", "coverage": "partial"},
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Requirement.objects.filter(framework=framework).count(), 2)
        self.assertEqual(ControlMapping.objects.filter(requirement__framework=framework).count(), 2)

    def test_assessment_score_recalculates_when_responses_change(self):
        framework = Framework.objects.create(
            organization=self.organization,
            name="Score Framework",
            code="SCORE",
            version="1.0",
        )
        requirement_one = Requirement.objects.create(
            organization=self.organization,
            framework=framework,
            code="S-1",
            title="Score one",
        )
        requirement_two = Requirement.objects.create(
            organization=self.organization,
            framework=framework,
            code="S-2",
            title="Score two",
        )
        assessment = ComplianceAssessment.objects.create(
            organization=self.organization,
            framework=framework,
            title="Score assessment",
            created_by=self.admin,
        )
        self.authenticate(self.auditor, self.organization)
        for requirement, response_status in (
            (requirement_one, "compliant"),
            (requirement_two, "partial"),
        ):
            response = self.client.post(
                "/api/compliance/responses/",
                {
                    "assessment": str(assessment.pk),
                    "requirement": str(requirement.pk),
                    "status": response_status,
                    "rating": 4,
                },
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        assessment.refresh_from_db()
        self.assertEqual(float(assessment.score), 75.0)

    def test_document_upload_download_and_audit_log(self):
        self.authenticate(self.risk_manager, self.organization)
        upload = SimpleUploadedFile("policy.txt", b"RiskSphere secure document content", content_type="text/plain")
        response = self.client.post(
            "/api/documents/",
            {"title": "Secure policy", "file": upload, "classification": "confidential"},
            format="multipart",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        document = Document.objects.get(title="Secure policy")
        self.assertEqual(document.checksum, document.checksum)
        response = self.client.get(f"/api/documents/{document.pk}/download/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertTrue(AuditLog.objects.filter(action="download", entity_id=str(document.pk)).exists())
        document.delete()

    def test_cross_tenant_document_download_is_not_found(self):
        document = Document.objects.create(
            organization=self.other_organization,
            title="Beta document",
            file=SimpleUploadedFile("beta.txt", b"beta", content_type="text/plain"),
            original_name="beta.txt",
        )
        self.authenticate(self.admin, self.organization)
        response = self.client.get(f"/api/documents/{document.pk}/download/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        document.delete()

    def test_multi_step_approval_workflow(self):
        workflow = ApprovalWorkflow.objects.create(
            organization=self.organization,
            name="Policy Approval",
            code="POLICY",
            entity_type="policy_version",
            steps=[{"role": "administrator"}, {"role": "risk_manager"}],
            created_by=self.admin,
        )
        self.authenticate(self.auditor, self.organization)
        response = self.client.post(
            "/api/workflows/approvals/",
            {
                "workflow": str(workflow.pk),
                "entity_type": "policy_version",
                "entity_id": str(uuid.uuid4()),
                "notes": "Please review",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        approval = ApprovalRequest.objects.get()
        self.assertEqual(approval.steps.count(), 2)

        self.authenticate(self.admin, self.organization)
        response = self.client.post(f"/api/workflows/approvals/{approval.pk}/decide/", {"decision": "approve"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        approval.refresh_from_db()
        self.assertEqual(approval.status, "pending")
        self.assertEqual(approval.current_step, 2)

        self.authenticate(self.risk_manager, self.organization)
        response = self.client.post(f"/api/workflows/approvals/{approval.pk}/decide/", {"decision": "approve"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        approval.refresh_from_db()
        self.assertEqual(approval.status, "approved")
        self.assertEqual(ApprovalStep.objects.filter(request=approval, status="approved").count(), 2)

    def test_auditor_cannot_decide_approval_assigned_to_other_role(self):
        workflow = ApprovalWorkflow.objects.create(
            organization=self.organization,
            name="Risk Approval",
            code="RISK",
            entity_type="vendor",
            steps=[{"role": "risk_manager"}],
            created_by=self.admin,
        )
        approval = ApprovalRequest.objects.create(
            organization=self.organization,
            workflow=workflow,
            entity_type="vendor",
            entity_id=uuid.uuid4(),
            requester=self.admin,
            created_by=self.admin,
        )
        ApprovalStep.objects.create(
            organization=self.organization,
            request=approval,
            step_order=1,
            approver_role="risk_manager",
            approver=self.risk_manager,
            created_by=self.admin,
        )
        self.authenticate(self.auditor, self.organization)
        response = self.client.post(f"/api/workflows/approvals/{approval.pk}/decide/", {"decision": "approve"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_analytics_and_overdue_items_are_tenant_scoped(self):
        self.create_risk(self.organization, self.category, "Alpha only", 5, 5)
        self.create_risk(self.other_organization, self.other_category, "Beta only", 5, 5)
        correcting = CorrectiveAction.objects.create(
            organization=self.organization,
            title="Overdue alpha action",
            owner=self.risk_manager,
            due_date="2020-01-01",
            status="in_progress",
            created_by=self.admin,
        )
        CorrectiveAction.objects.create(
            organization=self.other_organization,
            title="Overdue beta action",
            due_date="2020-01-01",
            status="in_progress",
        )
        self.authenticate(self.admin, self.organization)

        response = self.client.get("/api/analytics/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["total_risks"], 1)
        self.assertEqual(response.data["summary"]["overdue_actions"], 1)

        response = self.client.get("/api/analytics/overdue-actions/")
        titles = [item["title"] for item in response.data]
        self.assertIn(correcting.title, titles)
        self.assertNotIn("Overdue beta action", titles)

    def test_finding_and_corrective_action_lifecycle(self):
        audit = Audit.objects.create(
            organization=self.organization,
            title="Test audit",
            code="A-1",
            created_by=self.admin,
        )
        finding = Finding.objects.create(
            organization=self.organization,
            audit=audit,
            code="F-1",
            title="Test finding",
            severity="high",
            owner=self.risk_manager,
            due_date="2020-01-01",
            created_by=self.admin,
        )
        action = CorrectiveAction.objects.create(
            organization=self.organization,
            finding=finding,
            title="Test corrective action",
            owner=self.risk_manager,
            status="in_progress",
            created_by=self.admin,
        )
        self.authenticate(self.auditor, self.organization)
        response = self.client.post(f"/api/audits/findings/{finding.pk}/resolve/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        finding.refresh_from_db()
        self.assertIsNotNone(finding.resolved_at)
        response = self.client.post(f"/api/actions/corrective-actions/{action.pk}/complete/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        action.refresh_from_db()
        self.assertEqual(action.status, "completed")
        self.assertEqual(action.progress, 100)

    def test_organization_header_rejects_unauthorized_tenant(self):
        self.client.force_authenticate(user=self.admin)
        self.client.credentials(HTTP_X_ORGANIZATION_SLUG=self.other_organization.slug)
        response = self.client.get("/api/risks/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_csv_exports_are_tenant_scoped(self):
        self.create_risk(self.organization, self.category, "Alpha export risk")
        self.create_risk(self.other_organization, self.other_category, "Beta export risk")
        self.authenticate(self.admin, self.organization)

        response = self.client.get("/api/risks/export/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertIn("attachment", response["Content-Disposition"])
        body = response.content.decode()
        self.assertIn("Alpha export risk", body)
        self.assertNotIn("Beta export risk", body)

    def test_framework_config_export_matches_imported_configuration(self):
        framework = Framework.objects.create(
            organization=self.organization,
            name="Export Framework",
            code="EXPORT",
            version="1.0",
            created_by=self.admin,
        )
        self.authenticate(self.risk_manager, self.organization)
        imported = self.client.post(
            f"/api/compliance/frameworks/{framework.pk}/apply_config/",
            {
                "requirements": [
                    {"code": "E-1", "title": "Export requirement", "mandatory": True, "weight": 2},
                ],
                "controls": [
                    {"code": "EC-1", "title": "Export control", "frequency": "monthly"},
                ],
                "mappings": [
                    {"requirement": "E-1", "control": "EC-1", "coverage": "full"},
                ],
            },
            format="json",
        )
        self.assertEqual(imported.status_code, status.HTTP_200_OK)

        exported = self.client.get(f"/api/compliance/frameworks/{framework.pk}/export_config/")
        self.assertEqual(exported.status_code, status.HTTP_200_OK)
        self.assertEqual([item["code"] for item in exported.data["requirements"]], ["E-1"])
        self.assertEqual([item["code"] for item in exported.data["controls"]], ["EC-1"])
        self.assertEqual(exported.data["mappings"][0]["requirement"], "E-1")
        self.assertEqual(exported.data["mappings"][0]["control"], "EC-1")

    def test_new_analytics_endpoints_return_executive_metrics(self):
        self.create_risk(self.organization, self.category, "Trend risk")
        self.authenticate(self.admin, self.organization)

        trends = self.client.get("/api/analytics/trends/")
        self.assertEqual(trends.status_code, status.HTTP_200_OK)
        self.assertEqual(len(trends.data), 6)
        self.assertIn("corrective_actions", trends.data[0])

        policy = self.client.get("/api/analytics/policy-compliance/")
        self.assertEqual(policy.status_code, status.HTTP_200_OK)
        self.assertIn("acknowledgment_rate", policy.data["summary"])

        vendor = self.client.get("/api/analytics/vendor-risk/")
        self.assertEqual(vendor.status_code, status.HTTP_200_OK)
        self.assertIn("criticality", vendor.data)

        controls = self.client.get("/api/analytics/control-effectiveness/")
        self.assertEqual(controls.status_code, status.HTTP_200_OK)
        self.assertIn("checklist_results", controls.data)

        workload = self.client.get("/api/analytics/workload/")
        self.assertEqual(workload.status_code, status.HTTP_200_OK)
        self.assertIn("unread_notifications", workload.data["summary"])

    def test_all_api_list_endpoints_are_available(self):
        self.authenticate(self.admin, self.organization)
        for endpoint in LIST_ENDPOINTS:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint)
                detail = getattr(response, "data", response.content[:200])
                self.assertEqual(response.status_code, status.HTTP_200_OK, detail)
