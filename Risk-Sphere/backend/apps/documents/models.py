import os
import uuid

from django.db import models

from apps.core.models import TenantModel

from .storage import private_storage, private_storage_factory


class ClassificationChoices(models.TextChoices):
    PUBLIC = "public", "Public"
    INTERNAL = "internal", "Internal"
    CONFIDENTIAL = "confidential", "Confidential"
    RESTRICTED = "restricted", "Restricted"


def document_upload_path(instance, filename):
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return f"organizations/{instance.organization_id}/{uuid.uuid4().hex}.{extension}"


class Document(TenantModel):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to=document_upload_path, storage=private_storage_factory, max_length=512)
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=120, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    checksum = models.CharField(max_length=64, blank=True)
    classification = models.CharField(
        max_length=24,
        choices=ClassificationChoices.choices,
        default=ClassificationChoices.INTERNAL,
    )
    tags = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organization", "classification"]),
        ]

    def __str__(self):
        return self.title

    def delete(self, *args, **kwargs):
        file_name = self.file.name if self.file else None
        super().delete(*args, **kwargs)
        if file_name:
            path = private_storage.path(file_name)
            if os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
