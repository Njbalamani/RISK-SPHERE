from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.utils import timezone

from apps.audits.models import Finding
from apps.core.models import TenantModel
from apps.documents.models import Document
from apps.incidents.models import ControlFailure, Incident


class CorrectiveActionStatus(models.TextChoices):
    OPEN = "open", "Open"
    IN_PROGRESS = "in_progress", "In Progress"
    ESCALATED = "escalated", "Escalated"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class CorrectiveActionPriority(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class CorrectiveAction(TenantModel):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    action_plan = models.TextField(blank=True)
    finding = models.ForeignKey(
        Finding,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="corrective_actions",
    )
    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="corrective_actions",
    )
    control_failure = models.ForeignKey(
        ControlFailure,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="corrective_actions",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="corrective_actions",
    )
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=CorrectiveActionStatus.choices, default=CorrectiveActionStatus.OPEN)
    priority = models.CharField(max_length=16, choices=CorrectiveActionPriority.choices, default=CorrectiveActionPriority.MEDIUM)
    progress = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(100)])
    root_cause = models.TextField(blank=True)
    evidence = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="corrective_actions",
    )
    escalation_level = models.PositiveSmallIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "due_date"]),
        ]

    def save(self, *args, **kwargs):
        if self.status == CorrectiveActionStatus.COMPLETED:
            if not self.completed_at:
                self.completed_at = timezone.now()
            self.progress = 100
        else:
            self.completed_at = None
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title
