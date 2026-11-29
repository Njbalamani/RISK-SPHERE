from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.audit import log_action
from apps.core.permissions import TenantReadOnlyPermission
from apps.core.tenant import get_request_organization
from apps.tenancy.models import Membership

from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    OrganizationAccessSerializer,
    RegisterSerializer,
    TenantUserSerializer,
    UserSerializer,
)

User = get_user_model()


def organization_payload(user):
    memberships = Membership.objects.filter(
        user=user,
        is_active=True,
        organization__is_active=True,
    ).select_related("organization")
    return OrganizationAccessSerializer(memberships, many=True).data


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "user": UserSerializer(user).data,
                "organizations": organization_payload(user),
            }
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        if not settings.RISKSPHERE_ALLOW_PUBLIC_REGISTRATION:
            return Response({"detail": "Registration is disabled."}, status=status.HTTP_403_FORBIDDEN)
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        organization = get_request_organization(request)
        membership = getattr(request, "risksphere_membership", None)
        return Response(
            {
                "user": UserSerializer(request.user).data,
                "organization": (
                    {"id": str(organization.id), "name": organization.name, "slug": organization.slug}
                    if organization
                    else None
                ),
                "role": membership.role if membership else None,
                "role_label": membership.get_role_display() if membership else "",
                "organizations": organization_payload(request.user),
            }
        )

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(request, "update", request.user)
        return Response(serializer.data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        Token.objects.filter(user=user).delete()
        token = Token.objects.create(user=user)
        return Response({"token": token.key})


@api_view(["GET"])
@permission_classes([IsAuthenticated, TenantReadOnlyPermission])
def user_choices(request):
    organization = get_request_organization(request)
    users = User.objects.filter(
        memberships__organization=organization,
        memberships__is_active=True,
        is_active=True,
    ).distinct()
    return Response(
        [
            {
                "id": user.pk,
                "label": user.get_full_name() or user.get_username(),
                "email": user.email,
            }
            for user in users
        ]
    )


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TenantUserSerializer
    permission_classes = [IsAuthenticated, TenantReadOnlyPermission]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["username", "first_name", "last_name", "email"]
    ordering_fields = ["username", "email", "date_joined"]

    def get_queryset(self):
        organization = get_request_organization(self.request)
        if not organization:
            return User.objects.none()
        return User.objects.filter(
            memberships__organization=organization,
            memberships__is_active=True,
        ).distinct().order_by("username")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["organization"] = get_request_organization(self.request)
        return context

    @action(detail=False, methods=["get"])
    def me(self, request):
        organization = get_request_organization(request)
        return Response(TenantUserSerializer(request.user, context={"organization": organization}).data)
