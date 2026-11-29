import hashlib
import os

from django.conf import settings
from rest_framework import serializers

from .models import ClassificationChoices, Document
from .storage import private_storage


def apply_upload_metadata(document, upload):
    document.original_name = os.path.basename(upload.name)
    document.content_type = getattr(upload, "content_type", "") or ""
    document.size = upload.size
    upload.seek(0)
    document.checksum = hashlib.sha256(upload.read()).hexdigest()
    upload.seek(0)


def remove_stored_file(name):
    if not name:
        return
    path = private_storage.path(name)
    if os.path.exists(path):
        os.remove(path)


class DocumentSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()
    file_name = serializers.CharField(source="original_name", read_only=True)
    classification_choices = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id",
            "title",
            "description",
            "file",
            "file_name",
            "original_name",
            "content_type",
            "size",
            "checksum",
            "classification",
            "classification_choices",
            "tags",
            "download_url",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        ]
        read_only_fields = [
            "id",
            "file_name",
            "original_name",
            "content_type",
            "size",
            "checksum",
            "download_url",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        ]
        extra_kwargs = {"file": {"write_only": True}}

    def get_classification_choices(self, obj):
        return [{"value": value, "label": label} for value, label in ClassificationChoices.choices]

    def get_download_url(self, obj):
        path = f"/api/documents/{obj.pk}/download/"
        request = self.context.get("request")
        return request.build_absolute_uri(path) if request else path

    def validate_file(self, value):
        name = value.name or ""
        extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if extension not in settings.RISKSPHERE_ALLOWED_EXTENSIONS:
            raise serializers.ValidationError("Unsupported file type.")
        if value.size > settings.RISKSPHERE_MAX_DOCUMENT_SIZE:
            raise serializers.ValidationError("File exceeds the configured size limit.")
        return value

    def validate_tags(self, value):
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise serializers.ValidationError("Tags must be a list of strings.")
        return value

    def create(self, validated_data):
        upload = validated_data.get("file")
        document = Document(**validated_data)
        if upload:
            apply_upload_metadata(document, upload)
        document.save()
        return document

    def update(self, instance, validated_data):
        upload = validated_data.pop("file", None)
        previous_name = instance.file.name if instance.file else None
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if upload:
            apply_upload_metadata(instance, upload)
        instance.save()
        if upload and previous_name and previous_name != instance.file.name:
            remove_stored_file(previous_name)
        return instance
