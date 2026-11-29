from django.conf import settings
from django.db import models

from apps.core.models import TenantModel


class ApprovalEntityType(models.TextChoices):
    POLICY_VERSION = "policy_version", "Policy Version"
    AUDIT_REPORT = "audit_report", "Audit Report"
    VENDOR = "vendor", "Vendor"
    RISK_TREATMENT = "risk_treatment", "Risk Treatment"
    CORRECTIVE_ACTION = "corrective_action", "Corrective Action"


class ApprovalWorkflow(TenantModel):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=64)
    description = models.TextField(blank=True)
    entity_type = models.CharField(max_length=32, choices=ApprovalEntityType.choices)
    is_active = models.BooleanField(default=True)
    steps = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["organization", "code"], name="uniq_approval_workflow_org_code"),
        ]

    def __str__(self):
        return self.name


class ApprovalRequest(TenantModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    workflow = models.ForeignKey(
        ApprovalWorkflow,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approval_requests",
    )
    entity_type = models.CharField(max_length=32, choices=ApprovalEntityType.choices)
    entity_id = models.UUIDField()
    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="submitted_approvals",
    )
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING)
    current_step = models.PositiveSmallIntegerField(default=1)
    due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "status"])]


class ApprovalStep(TenantModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        SKIPPED = "skipped", "Skipped"

    request = models.ForeignKey(ApprovalRequest, on_delete=models.CASCADE, related_name="steps")
    step_order = models.PositiveSmallIntegerField()
    approver_role = models.CharField(max_length=32, blank=True)
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approval_steps",
    )
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING)
    decision = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["step_order"]
        constraints = [
            models.UniqueConstraint(fields=["request", "step_order"], name="uniq_approval_request_step"),
        ]


class Notification(TenantModel):
    class Level(models.TextChoices):
        INFO = "info", "Info"
        WARNING = "warning", "Warning"
        DANGER = "danger", "Danger"
        SUCCESS = "success", "Success"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="risksphere_notifications",
    )
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True)
    level = models.CharField(max_length=16, choices=Level.choices, default=Level.INFO)
    category = models.CharField(max_length=64, blank=True)
    related_url = models.CharField(max_length=512, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    dedupe_key = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "recipient", "dedupe_key"],
                name="uniq_notification_dedupe",
                condition=~models.Q(dedupe_key=""),
            ),
        ]
        indexes = [models.Index(fields=["organization", "recipient", "is_read"])]


class TaskAssignment(TenantModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delegated_tasks",
    )
    task_type = models.CharField(max_length=64, blank=True)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING)
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    entity_type = models.CharField(max_length=64, blank=True)
    entity_id = models.CharField(max_length=64, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "status", "due_date"])]


class EscalationRule(TenantModel):
    name = models.CharField(max_length=255)
    entity_type = models.CharField(max_length=64)
    condition_days = models.PositiveIntegerField(default=7)
    escalate_to_role = models.CharField(max_length=32, default="administrator")
    action_type = models.CharField(max_length=64, default="notification")
    repeat = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
