from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.compliance.models import Control
from apps.core.models import TenantModel
from apps.documents.models import Document


class IncidentType(models.TextChoices):
    CONTROL_FAILURE = "control_failure", "Control Failure"
    COMPLIANCE = "compliance", "Compliance"
    SECURITY = "security", "Security"
    PRIVACY = "privacy", "Privacy"
    OPERATIONAL = "operational", "Operational"


class IncidentSeverity(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class IncidentStatus(models.TextChoices):
    OPEN = "open", "Open"
    INVESTIGATING = "investigating", "Investigating"
    CONTAINED = "contained", "Contained"
    RESOLVED = "resolved", "Resolved"
    CLOSED = "closed", "Closed"


class ControlFailureStatus(models.TextChoices):
    DETECTED = "detected", "Detected"
    INVESTIGATING = "investigating", "Investigating"
    REMEDIATING = "remediating", "Remediating"
    RESOLVED = "resolved", "Resolved"


class ControlFailure(TenantModel):
    code = models.CharField(max_length=32, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    control = models.ForeignKey(Control, on_delete=models.PROTECT, related_name="failures")
    severity = models.CharField(max_length=16, choices=IncidentSeverity.choices, default=IncidentSeverity.MEDIUM)
    status = models.CharField(
        max_length=24,
        choices=ControlFailureStatus.choices,
        default=ControlFailureStatus.DETECTED,
    )
    detected_at = models.DateTimeField(default=timezone.now)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="control_failures",
    )
    impact = models.TextField(blank=True)
    root_cause = models.TextField(blank=True)
    evidence = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="control_failures",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-detected_at"]
        indexes = [models.Index(fields=["organization", "status", "severity"])]

    def __str__(self):
        return self.title


class Incident(TenantModel):
    code = models.CharField(max_length=32, blank=True)
    title = models.CharField(max_length=255)
    incident_type = models.CharField(
        max_length=24,
        choices=IncidentType.choices,
        default=IncidentType.COMPLIANCE,
    )
    severity = models.CharField(max_length=16, choices=IncidentSeverity.choices, default=IncidentSeverity.MEDIUM)
    status = models.CharField(max_length=24, choices=IncidentStatus.choices, default=IncidentStatus.OPEN)
    description = models.TextField(blank=True)
    detected_at = models.DateTimeField(default=timezone.now)
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reported_incidents",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_incidents",
    )
    control = models.ForeignKey(
        Control,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incidents",
    )
    control_failure = models.ForeignKey(
        ControlFailure,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incidents",
    )
    impact = models.TextField(blank=True)
    root_cause = models.TextField(blank=True)
    evidence = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incidents",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-detected_at"]
        indexes = [models.Index(fields=["organization", "status", "severity"])]

    def __str__(self):
        return self.title


class Escalation(TenantModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        RESOLVED = "resolved", "Resolved"

    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="escalations",
    )
    control_failure = models.ForeignKey(
        ControlFailure,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="escalations",
    )
    level = models.PositiveSmallIntegerField(default=1)
    escalated_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="received_escalations",
    )
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING)
    escalated_at = models.DateTimeField(default=timezone.now)
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-escalated_at"]
