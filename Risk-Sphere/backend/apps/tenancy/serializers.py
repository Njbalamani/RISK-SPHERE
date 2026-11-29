from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Department, Membership, Organization, RoleChoices

User = get_user_model()


class OrganizationSerializer(serializers.ModelSerializer):
    member_count = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "website",
            "industry",
            "timezone",
            "settings",
            "is_active",
            "member_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "member_count", "created_at", "updated_at"]

    def get_member_count(self, obj):
        return Membership.objects.filter(organization=obj, is_active=True).count()


class DepartmentSerializer(serializers.ModelSerializer):
    manager_name = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = [
            "id",
            "organization",
            "name",
            "code",
            "description",
            "manager",
            "manager_name",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "organization", "manager_name", "created_at", "updated_at"]

    def get_manager_name(self, obj):
        return obj.manager.get_full_name() or obj.manager.get_username() if obj.manager else ""

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        manager = attrs.get("manager")
        if manager and not Membership.objects.filter(
            user=manager,
            organization=organization,
            is_active=True,
        ).exists():
            raise serializers.ValidationError({"manager": "Manager must be an active member of this organization."})
        return attrs


class MembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_name = serializers.SerializerMethodField()
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True, allow_null=True)
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    role_choices = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = [
            "id",
            "organization",
            "organization_name",
            "user",
            "user_email",
            "user_name",
            "role",
            "role_label",
            "role_choices",
            "title",
            "department",
            "department_name",
            "is_default",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "organization",
            "organization_name",
            "user_email",
            "user_name",
            "role_label",
            "role_choices",
            "department_name",
            "created_at",
            "updated_at",
        ]

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.get_username()

    def get_role_choices(self, obj):
        return [{"value": value, "label": label} for value, label in RoleChoices.choices]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        organization = self.context.get("organization")
        user = attrs.get("user")
        department = attrs.get("department")
        if user and not user.is_active:
            raise serializers.ValidationError({"user": "User account is inactive."})
        if department and department.organization_id != organization.id:
            raise serializers.ValidationError({"department": "Invalid tenant reference."})
        return attrs
