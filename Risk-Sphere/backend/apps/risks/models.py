from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import TenantModel
from apps.core.scoring import RISK_LEVELS, calculate_score, risk_level
from apps.documents.models import Document
from apps.tenancy.models import Department


class RiskStatus(models.TextChoices):
    IDENTIFIED = "identified", "Identified"
    ASSESSING = "assessing", "Assessing"
    MITIGATING = "mitigating", "Mitigating"
    MONITORING = "monitoring", "Monitoring"
    CLOSED = "closed", "Closed"


class TreatmentStrategy(models.TextChoices):
    ACCEPT = "accept", "Accept"
    AVOID = "avoid", "Avoid"
    MITIGATE = "mitigate", "Mitigate"
    TRANSFER = "transfer", "Transfer"


class RiskCategory(TenantModel):
    name = models.CharField(max_length=180)
    code = models.CharField(max_length=32)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["organization", "code"], name="uniq_risk_category_org_code"),
            models.UniqueConstraint(fields=["organization", "name"], name="uniq_risk_category_org_name"),
        ]

    def __str__(self):
        return self.name


class Risk(TenantModel):
    code = models.CharField(max_length=32, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.ForeignKey(RiskCategory, on_delete=models.PROTECT, related_name="risks")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_risks",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="risks",
    )
    status = models.CharField(max_length=24, choices=RiskStatus.choices, default=RiskStatus.IDENTIFIED)
    inherent_probability = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    inherent_impact = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    residual_probability = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    residual_impact = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    inherent_score = models.PositiveSmallIntegerField(default=9)
    residual_score = models.PositiveSmallIntegerField(default=9)
    inherent_level = models.CharField(max_length=16, choices=RISK_LEVELS, default="medium")
    residual_level = models.CharField(max_length=16, choices=RISK_LEVELS, default="medium")
    treatment_strategy = models.CharField(
        max_length=24,
        choices=TreatmentStrategy.choices,
        default=TreatmentStrategy.MITIGATE,
    )
    treatment_plan = models.TextField(blank=True)
    target_date = models.DateField(null=True, blank=True)
    review_date = models.DateField(null=True, blank=True)
    evidence = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="risks",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "code"],
                name="uniq_risk_org_code",
                condition=~models.Q(code=""),
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "inherent_level"]),
            models.Index(fields=["organization", "department"]),
        ]

    def save(self, *args, **kwargs):
        self.inherent_score = calculate_score(self.inherent_probability, self.inherent_impact)
        self.residual_score = calculate_score(self.residual_probability, self.residual_impact)
        self.inherent_level = risk_level(self.inherent_score)
        self.residual_level = risk_level(self.residual_score)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class RiskTreatment(TenantModel):
    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        OVERDUE = "overdue", "Overdue"
        CANCELLED = "cancelled", "Cancelled"

    risk = models.ForeignKey(Risk, on_delete=models.CASCADE, related_name="treatments")
    action = models.TextField()
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="risk_treatments",
    )
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PLANNED)
    progress = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(100)])
    notes = models.TextField(blank=True)
    evidence = models.ForeignKey(
        Document,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="risk_treatments",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "status"])]

    def __str__(self):
        return f"{self.risk.title} treatment"
