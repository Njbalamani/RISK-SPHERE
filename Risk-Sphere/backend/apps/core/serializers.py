from rest_framework import serializers

from .models import AuditLog


def choice_list(choices):
    return [{"value": value, "label": label} for value, label in choices]


class AuditLogSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "organization",
            "user",
            "user_name",
            "action",
            "entity_type",
            "entity_id",
            "changes",
            "ip_address",
            "user_agent",
            "created_at",
        ]
        read_only_fields = fields

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.get_username() if obj.user else ""


def ensure_tenant_user(user, organization, field_name):
    from apps.tenancy.models import Membership

    if user and organization and not Membership.objects.filter(
        user=user,
        organization=organization,
        is_active=True,
    ).exists():
        raise serializers.ValidationError({field_name: "User must be an active member of this organization."})


class TenantReferenceValidationMixin:
    tenant_fks = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        organization = self.context.get("organization")
        for field_name, model in self.tenant_fks.items():
            if model is None:
                continue
            field = self.fields.get(field_name)
            if field and hasattr(field, "queryset"):
                field.queryset = model.objects.filter(organization=organization) if organization else model.objects.none()

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        if not organization:
            return attrs
        for field_name, model in self.tenant_fks.items():
            if model is None:
                continue
            value = attrs.get(field_name)
            if not value:
                continue
            pk = value.pk if hasattr(value, "pk") else value
            if not model.objects.filter(pk=pk, organization=organization).exists():
                raise serializers.ValidationError({field_name: "Invalid tenant reference."})
        return attrs
