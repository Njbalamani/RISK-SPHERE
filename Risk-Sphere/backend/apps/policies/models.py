from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TenantModel
from apps.documents.models import Document


class PolicyStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    IN_REVIEW = "in_review", "In Review"
    APPROVED = "approved", "Approved"
    ARCHIVED = "archived", "Archived"


class VersionStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SUBMITTED = "submitted", "Submitted"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    OBSOLETE = "obsolete", "Obsolete"


class AcknowledgmentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    ACKNOWLEDGED = "acknowledged", "Acknowledged"
    DECLINED = "declined", "Declined"


class Policy(TenantModel):
    code = models.CharField(max_length=32, blank=True)
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=PolicyStatus.choices, default=PolicyStatus.DRAFT)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_policies",
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_policies",
    )
    current_version = models.ForeignKey(
        "policies.PolicyVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    review_frequency_days = models.PositiveIntegerField(default=365)
    next_review_date = models.DateField(null=True, blank=True)
    effective_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="uniq_policy_org_code",
                condition=~models.Q(code=""),
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.next_review_date and self.review_frequency_days:
            self.next_review_date = timezone.localdate() + timedelta(days=self.review_frequency_days)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class PolicyVersion(TenantModel):
    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    content = models.TextField(blank=True)
    document = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="policy_versions",
    )
    status = models.CharField(max_length=24, choices=VersionStatus.choices, default=VersionStatus.DRAFT)
    change_summary = models.TextField(blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_policy_versions",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    effective_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["policy", "version_number"],
                name="uniq_policy_version_number",
            ),
        ]

    def __str__(self):
        return f"{self.policy.title} v{self.version_number}"


class PolicyAcknowledgment(TenantModel):
    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="acknowledgments")
    version = models.ForeignKey(PolicyVersion, on_delete=models.CASCADE, related_name="acknowledgments")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="policy_acknowledgments",
    )
    status = models.CharField(
        max_length=24,
        choices=AcknowledgmentStatus.choices,
        default=AcknowledgmentStatus.PENDING,
    )
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    comments = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["version", "user"], name="uniq_policy_acknowledgment"),
        ]
        indexes = [models.Index(fields=["organization", "status"])]


class ReviewSchedule(TenantModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        OVERDUE = "overdue", "Overdue"

    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="review_schedules")
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="policy_reviews",
    )
    due_date = models.DateField(null=True, blank=True)
    frequency_days = models.PositiveIntegerField(default=365)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING)
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["due_date"]
