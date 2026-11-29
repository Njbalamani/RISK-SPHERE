from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import TenantModel
from apps.core.scoring import RISK_LEVELS, calculate_score, questionnaire_score, risk_level


class VendorStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    UNDER_REVIEW = "under_review", "Under Review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    SUSPENDED = "suspended", "Suspended"


class VendorCriticality(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class AssessmentStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"


class QuestionnaireStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SENT = "sent", "Sent"
    COMPLETED = "completed", "Completed"
    EXPIRED = "expired", "Expired"


class Vendor(TenantModel):
    code = models.CharField(max_length=32, blank=True)
    name = models.CharField(max_length=255)
    legal_name = models.CharField(max_length=255, blank=True)
    registration_number = models.CharField(max_length=120, blank=True)
    category = models.CharField(max_length=120, blank=True)
    service_type = models.CharField(max_length=120, blank=True)
    website = models.URLField(blank=True)
    contact_name = models.CharField(max_length=180, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)
    address = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=VendorStatus.choices, default=VendorStatus.PENDING)
    criticality = models.CharField(
        max_length=16,
        choices=VendorCriticality.choices,
        default=VendorCriticality.MEDIUM,
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_vendors",
    )
    description = models.TextField(blank=True)
    next_review_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="uniq_vendor_org_code",
                condition=~models.Q(code=""),
            ),
        ]
        indexes = [models.Index(fields=["organization", "status", "criticality"])]

    def __str__(self):
        return self.name


class QuestionnaireTemplate(TenantModel):
    name = models.CharField(max_length=255)
    version = models.CharField(max_length=32, default="1.0")
    description = models.TextField(blank=True)
    questions = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} {self.version}"


class VendorAssessment(TenantModel):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="assessments")
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=24, choices=AssessmentStatus.choices, default=AssessmentStatus.DRAFT)
    assessed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="vendor_assessments",
    )
    assessment_date = models.DateField(null=True, blank=True)
    likelihood = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    impact = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    risk_score = models.PositiveSmallIntegerField(default=9)
    risk_level = models.CharField(max_length=16, choices=RISK_LEVELS, default="medium")
    questionnaire_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    review_date = models.DateField(null=True, blank=True)
    strengths = models.TextField(blank=True)
    concerns = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "risk_level"])]

    def save(self, *args, **kwargs):
        self.risk_score = calculate_score(self.likelihood, self.impact)
        self.risk_level = risk_level(self.risk_score)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class SecurityQuestionnaire(TenantModel):
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="questionnaires")
    assessment = models.ForeignKey(
        VendorAssessment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="questionnaires",
    )
    template = models.ForeignKey(
        QuestionnaireTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="questionnaires",
    )
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=24, choices=QuestionnaireStatus.choices, default=QuestionnaireStatus.DRAFT)
    due_date = models.DateField(null=True, blank=True)
    responses = models.JSONField(default=list, blank=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    completed_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        self.score = questionnaire_score(self.responses)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class VendorReview(TenantModel):
    class Decision(models.TextChoices):
        APPROVE = "approve", "Approve"
        CONDITIONAL = "conditional", "Conditional Approval"
        REJECT = "reject", "Reject"
        REVIEW = "review", "Further Review"

    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="reviews")
    assessment = models.ForeignKey(
        VendorAssessment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="vendor_reviews",
    )
    review_date = models.DateField(null=True, blank=True)
    rating = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(5)])
    decision = models.CharField(max_length=24, choices=Decision.choices, default=Decision.REVIEW)
    strengths = models.TextField(blank=True)
    concerns = models.TextField(blank=True)
    next_review_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-review_date", "-created_at"]
