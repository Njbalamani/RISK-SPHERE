from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.tenancy.models import Membership, RoleChoices

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "is_active",
            "is_staff",
            "date_joined",
        ]
        read_only_fields = ["id", "is_staff", "date_joined"]

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.get_username()


class TenantUserSerializer(UserSerializer):
    role = serializers.SerializerMethodField()
    role_label = serializers.SerializerMethodField()
    department = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ["role", "role_label", "department"]

    def get_membership(self, obj):
        organization = self.context.get("organization")
        if not organization:
            return None
        return obj.memberships.filter(organization=organization, is_active=True).first()

    def get_role(self, obj):
        membership = self.get_membership(obj)
        return membership.role if membership else None

    def get_role_label(self, obj):
        membership = self.get_membership(obj)
        return membership.get_role_display() if membership else ""

    def get_department(self, obj):
        membership = self.get_membership(obj)
        return membership.department.name if membership and membership.department else ""


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs):
        user = authenticate(
            self.context.get("request"),
            username=attrs.get("username"),
            password=attrs.get("password"),
        )
        if not user or not user.is_active:
            raise serializers.ValidationError("Invalid username or password.")
        attrs["user"] = user
        return attrs


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "password", "password_confirm"]

    def validate(self, attrs):
        if attrs.get("password") != attrs.get("password_confirm"):
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        user = User(**validated_data)
        try:
            validate_password(password, user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        user.set_password(password)
        user.save()
        return user


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({"current_password": "Incorrect password."})
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError({"new_password_confirm": "Passwords do not match."})
        return attrs

    def save(self):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class OrganizationAccessSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="organization.name", read_only=True)
    slug = serializers.CharField(source="organization.slug", read_only=True)
    role_choices = serializers.SerializerMethodField()

    class Meta:
        model = Membership
        fields = ["id", "organization", "name", "slug", "role", "role_choices", "is_default", "is_active"]
        read_only_fields = ["id", "organization", "name", "slug", "role", "role_choices"]

    def get_role_choices(self, obj):
        return [{"value": value, "label": label} for value, label in RoleChoices.choices]
