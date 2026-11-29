from django.conf import settings
from django.db import models

from apps.core.models import TenantModel
from apps.core.scoring import compliance_score
from apps.documents.models import Document


class AssessmentStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"


class ResponseStatus(models.TextChoices):
    COMPLIANT = "compliant", "Compliant"
    PARTIAL = "partial", "Partially Compliant"
    NON_COMPLIANT = "non_compliant", "Non Compliant"
    NOT_APPLICABLE = "not_applicable", "Not Applicable"


class ControlFrequency(models.TextChoices):
    DAILY = "daily", "Daily"
    WEEKLY = "weekly", "Weekly"
    MONTHLY = "monthly", "Monthly"
    QUARTERLY = "quarterly", "Quarterly"
    ANNUALLY = "annually", "Annually"
    AS_NEEDED = "as_needed", "As Needed"


class CoverageLevel(models.TextChoices):
    FULL = "full", "Full"
    PARTIAL = "partial", "Partial"
    NONE = "none", "None"


class Framework(TenantModel):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=64)
    version = models.CharField(max_length=32, default="1.0")
    description = models.TextField(blank=True)
    category = models.CharField(max_length=120, blank=True)
    source_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    effective_date = models.DateField(null=True, blank=True)
    config = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code", "version"],
                name="uniq_framework_org_code_version",
            ),
        ]

    def __str__(self):
        return f"{self.name} {self.version}"


class Requirement(TenantModel):
    framework = models.ForeignKey(Framework, on_delete=models.CASCADE, related_name="requirements")
    code = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=120, blank=True)
    mandatory = models.BooleanField(default=True)
    weight = models.PositiveSmallIntegerField(default=1)
    guidance = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["framework", "code"], name="uniq_requirement_framework_code"),
        ]

    def __str__(self):
        return f"{self.code} {self.title}"


class Control(TenantModel):
    code = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=120, blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="controls",
    )
    frequency = models.CharField(max_length=24, choices=ControlFrequency.choices, default=ControlFrequency.MONTHLY)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["organization", "code"], name="uniq_control_org_code"),
        ]

    def __str__(self):
        return f"{self.code} {self.title}"


class ControlMapping(TenantModel):
    requirement = models.ForeignKey(Requirement, on_delete=models.CASCADE, related_name="control_mappings")
    control = models.ForeignKey(Control, on_delete=models.CASCADE, related_name="requirement_mappings")
    coverage = models.CharField(max_length=16, choices=CoverageLevel.choices, default=CoverageLevel.FULL)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["requirement", "control"], name="uniq_requirement_control_mapping"),
        ]


class ComplianceAssessment(TenantModel):
    framework = models.ForeignKey(Framework, on_delete=models.CASCADE, related_name="assessments")
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=24, choices=AssessmentStatus.choices, default=AssessmentStatus.DRAFT)
    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="compliance_assessments",
    )
    assessment_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "framework", "status"])]

    def save(self, *args, **kwargs):
        statuses = list(self.responses.values_list("status", flat=True)) if self.pk else []
        self.score = compliance_score(statuses)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class AssessmentResponse(TenantModel):
    assessment = models.ForeignKey(ComplianceAssessment, on_delete=models.CASCADE, related_name="responses")
    requirement = models.ForeignKey(Requirement, on_delete=models.CASCADE, related_name="responses")
    control = models.ForeignKey(
        Control,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="responses",
    )
    status = models.CharField(max_length=24, choices=ResponseStatus.choices, default=ResponseStatus.PARTIAL)
    rating = models.PositiveSmallIntegerField(default=3)
    evidence = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assessment_responses",
    )
    comments = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["assessment", "requirement"], name="uniq_assessment_requirement"),
        ]


class Evidence(TenantModel):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    document = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="compliance_evidence",
    )
    requirement = models.ForeignKey(
        Requirement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evidence",
    )
    control = models.ForeignKey(
        Control,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="evidence",
    )
    collected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="collected_evidence",
    )
    collected_at = models.DateTimeField(auto_now_add=True)
    valid_until = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=180, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class MonitoringPlan(TenantModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        OVERDUE = "overdue", "Overdue"
        COMPLETED = "completed", "Completed"

    framework = models.ForeignKey(Framework, on_delete=models.CASCADE, related_name="monitoring_plans")
    requirement = models.ForeignKey(
        Requirement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="monitoring_plans",
    )
    title = models.CharField(max_length=255)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="monitoring_plans",
    )
    frequency = models.CharField(max_length=24, choices=ControlFrequency.choices, default=ControlFrequency.MONTHLY)
    next_check_date = models.DateField(null=True, blank=True)
    last_check_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.ACTIVE)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["next_check_date"]
