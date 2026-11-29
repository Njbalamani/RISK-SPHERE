from django.conf import settings
from django.db import models

from apps.compliance.models import Control, Framework, Requirement
from apps.core.models import TenantModel
from apps.documents.models import Document


class AuditType(models.TextChoices):
    INTERNAL = "internal", "Internal"
    EXTERNAL = "external", "External"
    REGULATORY = "regulatory", "Regulatory"
    FOLLOW_UP = "follow_up", "Follow-up"


class AuditStatus(models.TextChoices):
    PLANNED = "planned", "Planned"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class FindingSeverity(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class FindingStatus(models.TextChoices):
    OPEN = "open", "Open"
    IN_PROGRESS = "in_progress", "In Progress"
    RESOLVED = "resolved", "Resolved"
    CLOSED = "closed", "Closed"


class ChecklistResult(models.TextChoices):
    PASS = "pass", "Pass"
    FAIL = "fail", "Fail"
    NOT_APPLICABLE = "not_applicable", "Not Applicable"
    PENDING = "pending", "Pending"


class Audit(TenantModel):
    code = models.CharField(max_length=32, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    audit_type = models.CharField(max_length=24, choices=AuditType.choices, default=AuditType.INTERNAL)
    status = models.CharField(max_length=24, choices=AuditStatus.choices, default=AuditStatus.PLANNED)
    scope = models.TextField(blank=True)
    objective = models.TextField(blank=True)
    framework = models.ForeignKey(
        Framework,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audits",
    )
    lead_auditor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="led_audits",
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="uniq_audit_org_code",
                condition=~models.Q(code=""),
            ),
        ]
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self):
        return self.title


class AuditAssignment(TenantModel):
    class Status(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        DECLINED = "declined", "Declined"

    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="assignments")
    auditor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_assignments",
    )
    assignment_role = models.CharField(max_length=120, default="Auditor")
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.ASSIGNED)
    assigned_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]


class AuditChecklist(TenantModel):
    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="checklists")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    requirement = models.ForeignKey(
        Requirement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_checklists",
    )
    control = models.ForeignKey(
        Control,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_checklists",
    )
    status = models.CharField(max_length=24, default="pending")
    result = models.CharField(max_length=24, choices=ChecklistResult.choices, default=ChecklistResult.PENDING)
    notes = models.TextField(blank=True)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="completed_checklists",
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class Finding(TenantModel):
    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="findings")
    checklist = models.ForeignKey(
        AuditChecklist,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="findings",
    )
    code = models.CharField(max_length=32, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    severity = models.CharField(max_length=16, choices=FindingSeverity.choices, default=FindingSeverity.MEDIUM)
    status = models.CharField(max_length=24, choices=FindingStatus.choices, default=FindingStatus.OPEN)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_findings",
    )
    due_date = models.DateField(null=True, blank=True)
    root_cause = models.TextField(blank=True)
    recommendation = models.TextField(blank=True)
    evidence = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_findings",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="uniq_finding_org_code",
                condition=~models.Q(code=""),
            ),
        ]
        indexes = [models.Index(fields=["organization", "severity", "status"])]

    def save(self, *args, **kwargs):
        if self.status in {FindingStatus.RESOLVED, FindingStatus.CLOSED} and not self.resolved_at:
            from django.utils import timezone

            self.resolved_at = timezone.now()
        if self.status in {FindingStatus.OPEN, FindingStatus.IN_PROGRESS}:
            self.resolved_at = None
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class AuditReport(TenantModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        FINAL = "final", "Final"

    audit = models.ForeignKey(Audit, on_delete=models.CASCADE, related_name="reports")
    title = models.CharField(max_length=255)
    executive_summary = models.TextField(blank=True)
    scope = models.TextField(blank=True)
    conclusion = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    report_document = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_reports",
    )
    prepared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="prepared_audit_reports",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_audit_reports",
    )
    generated_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-generated_at"]

    def __str__(self):
        return self.title
