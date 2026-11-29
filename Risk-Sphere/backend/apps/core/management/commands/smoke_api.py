from django.core.management.base import BaseCommand, CommandError
from rest_framework.test import APIClient


LIST_ENDPOINTS = [
    "/api/audit-logs/",
    "/api/audit-logs/export/",
    "/api/organizations/",
    "/api/organizations/current/",
    "/api/departments/",
    "/api/memberships/",
    "/api/auth/users/",
    "/api/auth/users/choices/",
    "/api/documents/",
    "/api/documents/stats/",
    "/api/risks/",
    "/api/risks/export/",
    "/api/risks/categories/",
    "/api/risks/treatments/",
    "/api/compliance/frameworks/",
    "/api/compliance/frameworks/compliance_status/",
    "/api/compliance/requirements/",
    "/api/compliance/controls/",
    "/api/compliance/control-mappings/",
    "/api/compliance/assessments/",
    "/api/compliance/responses/",
    "/api/compliance/evidence/",
    "/api/compliance/monitoring/",
    "/api/audits/",
    "/api/audits/assignments/",
    "/api/audits/checklists/",
    "/api/audits/findings/",
    "/api/audits/findings/export/",
    "/api/audits/reports/",
    "/api/policies/",
    "/api/policies/versions/",
    "/api/policies/acknowledgments/",
    "/api/policies/reviews/",
    "/api/vendors/",
    "/api/vendors/export/",
    "/api/vendors/templates/",
    "/api/vendors/assessments/",
    "/api/vendors/questionnaires/",
    "/api/vendors/reviews/",
    "/api/incidents/",
    "/api/incidents/control-failures/",
    "/api/incidents/escalations/",
    "/api/actions/corrective-actions/",
    "/api/actions/corrective-actions/export/",
    "/api/workflows/workflows/",
    "/api/workflows/approvals/",
    "/api/workflows/notifications/",
    "/api/workflows/tasks/",
    "/api/workflows/escalation-rules/",
    "/api/analytics/",
    "/api/analytics/risk-heatmap/",
    "/api/analytics/compliance-scores/",
    "/api/analytics/audit-completion/",
    "/api/analytics/overdue-actions/",
    "/api/analytics/department-comparison/",
    "/api/analytics/trends/",
    "/api/analytics/policy-compliance/",
    "/api/analytics/vendor-risk/",
    "/api/analytics/control-effectiveness/",
    "/api/analytics/workload/",
]


class Command(BaseCommand):
    help = "Smoke test all API list endpoints against the configured database."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="admin@risksphere.local")
        parser.add_argument("--password", default="ChangeMe123!")
        parser.add_argument("--slug", default="risksphere-demo")

    def handle(self, *args, **options):
        client = APIClient()
        login = client.post(
            "/api/auth/login/",
            {"username": options["username"], "password": options["password"]},
            format="json",
        )
        if login.status_code != 200:
            raise CommandError(f"Login failed with status {login.status_code}: {login.data}")
        client.credentials(
            HTTP_AUTHORIZATION=f"Token {login.data['token']}",
            HTTP_X_ORGANIZATION_SLUG=options["slug"],
        )
        failures = []
        for endpoint in LIST_ENDPOINTS:
            response = client.get(endpoint)
            if response.status_code != 200:
                detail = getattr(response, "data", response.content[:200])
                failures.append(f"{endpoint}: {response.status_code} {detail}")
                self.stdout.write(self.style.ERROR(f"FAIL {endpoint} ({response.status_code})"))
            else:
                self.stdout.write(self.style.SUCCESS(f"OK   {endpoint}"))
        if failures:
            raise CommandError("API smoke test failed:\n" + "\n".join(failures))
        self.stdout.write(self.style.SUCCESS(f"All {len(LIST_ENDPOINTS)} API endpoints responded successfully."))
