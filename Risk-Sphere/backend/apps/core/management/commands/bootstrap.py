from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from apps.compliance.models import Control, ControlMapping, Framework, Requirement
from apps.tenancy.models import Membership, Organization, RoleChoices

User = get_user_model()

DEFAULT_FRAMEWORKS = {
    "ISO 27001": {
        "code": "ISO27001",
        "version": "2022",
        "category": "Information Security",
        "requirements": [
            ("A.5.1", "Policies for information security", "Information security policies are defined and approved."),
            ("A.5.2", "Information security roles and responsibilities", "Roles and responsibilities are assigned."),
            ("A.8.1", "User endpoint devices", "Endpoint devices are secured and monitored."),
            ("A.8.12", "Data leakage prevention", "Controls prevent unauthorized data leakage."),
        ],
        "controls": [
            ("CTRL-SEC-01", "Annual policy review", "Review information security policies annually.", "annually"),
            ("CTRL-SEC-02", "Access control review", "Review privileged access quarterly.", "quarterly"),
            ("CTRL-SEC-03", "Endpoint hardening", "Maintain hardened endpoint configurations.", "monthly"),
        ],
        "mappings": [
            ("A.5.1", "CTRL-SEC-01"),
            ("A.5.2", "CTRL-SEC-02"),
            ("A.8.1", "CTRL-SEC-03"),
            ("A.8.12", "CTRL-SEC-03"),
        ],
    },
    "SOC 2 Trust Services": {
        "code": "SOC2",
        "version": "2017",
        "category": "Assurance",
        "requirements": [
            ("CC1.1", "Control environment", "The entity demonstrates a commitment to integrity."),
            ("CC2.1", "Communication and information", "Quality information is generated and maintained."),
            ("CC6.1", "Logical access controls", "Logical access is restricted to authorized users."),
            ("CC7.1", "Monitoring", "Monitoring detects anomalies and security events."),
        ],
        "controls": [
            ("CTRL-SOC-01", "Risk assessment", "Perform an annual enterprise risk assessment.", "annually"),
            ("CTRL-SOC-02", "Access provisioning", "Review access provisioning records monthly.", "monthly"),
            ("CTRL-SOC-03", "Security monitoring", "Review security alerts daily.", "daily"),
        ],
        "mappings": [
            ("CC1.1", "CTRL-SOC-01"),
            ("CC2.1", "CTRL-SOC-01"),
            ("CC6.1", "CTRL-SOC-02"),
            ("CC7.1", "CTRL-SOC-03"),
        ],
    },
    "GDPR": {
        "code": "GDPR",
        "version": "2018",
        "category": "Privacy",
        "requirements": [
            ("ART-5", "Lawfulness and fairness", "Personal data is processed lawfully and transparently."),
            ("ART-25", "Data protection by design", "Privacy controls are embedded in systems."),
            ("ART-32", "Security of processing", "Appropriate technical controls protect personal data."),
            ("ART-33", "Breach notification", "Personal data breaches are reported within 72 hours."),
        ],
        "controls": [
            ("CTRL-PRIV-01", "Privacy impact assessment", "Complete privacy impact assessments for new processing.", "as_needed"),
            ("CTRL-PRIV-02", "Data inventory", "Maintain a current personal data inventory.", "quarterly"),
            ("CTRL-PRIV-03", "Incident response", "Test the breach response plan annually.", "annually"),
        ],
        "mappings": [
            ("ART-5", "CTRL-PRIV-02"),
            ("ART-25", "CTRL-PRIV-01"),
            ("ART-32", "CTRL-PRIV-02"),
            ("ART-33", "CTRL-PRIV-03"),
        ],
    },
}


class Command(BaseCommand):
    help = "Create the first organization, administrator account, and default compliance frameworks."

    def add_arguments(self, parser):
        parser.add_argument("--organization", default="Acme Enterprise")
        parser.add_argument("--slug", default="acme")
        parser.add_argument("--email", default="admin@risksphere.local")
        parser.add_argument("--password", default="ChangeMe123!")
        parser.add_argument("--frameworks", action="store_true", dest="frameworks", default=True)
        parser.add_argument("--no-frameworks", action="store_false", dest="frameworks")

    def handle(self, *args, **options):
        slug = slugify(options["slug"])
        organization, org_created = Organization.objects.get_or_create(
            slug=slug,
            defaults={
                "name": options["organization"],
                "description": "RiskSphere enterprise workspace",
                "industry": "Enterprise",
                "settings": {"framework_disclaimer": "RiskSphere supports compliance monitoring and does not certify compliance."},
            },
        )
        email = options["email"]
        user, user_created = User.objects.get_or_create(
            username=email,
            defaults={
                "email": email,
                "first_name": "Enterprise",
                "last_name": "Administrator",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        user.email = email
        user.is_staff = True
        user.is_superuser = True
        user.set_password(options["password"])
        user.save()
        Membership.objects.update_or_create(
            organization=organization,
            user=user,
            defaults={
                "role": RoleChoices.ADMINISTRATOR,
                "is_default": True,
                "is_active": True,
                "title": "GRC Administrator",
            },
        )
        if options["frameworks"]:
            self.seed_frameworks(organization, user)
        self.stdout.write(
            self.style.SUCCESS(
                f"Organization: {organization.name} ({slug}); Administrator: {email}; Password set from --password."
            )
        )

    def seed_frameworks(self, organization, user):
        for name, definition in DEFAULT_FRAMEWORKS.items():
            framework, _ = Framework.objects.get_or_create(
                organization=organization,
                code=definition["code"],
                version=definition["version"],
                defaults={
                    "name": name,
                    "category": definition["category"],
                    "description": f"Configurable {name} requirement and control library.",
                    "is_active": True,
                    "config": {"source": "RiskSphere default library", "scoring": {"compliant": 100, "partial": 50}},
                    "created_by": user,
                },
            )
            requirements = {}
            for code, title, description in definition["requirements"]:
                requirement, _ = Requirement.objects.get_or_create(
                    organization=organization,
                    framework=framework,
                    code=code,
                    defaults={
                        "title": title,
                        "description": description,
                        "category": definition["category"],
                        "mandatory": True,
                        "weight": 1,
                        "created_by": user,
                    },
                )
                requirements[code] = requirement
            controls = {}
            for code, title, description, frequency in definition["controls"]:
                control, _ = Control.objects.get_or_create(
                    organization=organization,
                    code=code,
                    defaults={
                        "title": title,
                        "description": description,
                        "category": definition["category"],
                        "frequency": frequency,
                        "owner": user,
                        "created_by": user,
                    },
                )
                controls[code] = control
            for requirement_code, control_code in definition["mappings"]:
                ControlMapping.objects.get_or_create(
                    organization=organization,
                    requirement=requirements[requirement_code],
                    control=controls[control_code],
                    defaults={"coverage": "full", "created_by": user},
                )
