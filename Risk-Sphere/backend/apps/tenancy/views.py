from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.permissions import ADMIN, AUDITOR, RISK_MANAGER, TenantAdminPermission
from apps.core.tenant import get_request_organization, get_request_role
from apps.core.views import TenantModelViewSet

from .models import Department, Membership, Organization
from .serializers import DepartmentSerializer, MembershipSerializer, OrganizationSerializer


class OrganizationViewSet(viewsets.ModelViewSet):
    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = []
    lookup_field = "id"

    def get_queryset(self):
        user = self.request.user
        return Organization.objects.filter(
            tenancy_membership_set__user=user,
            tenancy_membership_set__is_active=True,
        ).distinct()

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAuthenticated(), TenantAdminPermission()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        organization = serializer.save()
        log_action(self.request, "create", organization)

    def perform_update(self, serializer):
        organization = serializer.save()
        log_action(self.request, "update", organization)

    def perform_destroy(self, instance):
        log_action(self.request, "deactivate", instance)
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])

    @action(detail=False, methods=["get"])
    def current(self, request):
        organization = get_request_organization(request)
        if not organization:
            return Response({"detail": "No organization selected."}, status=status.HTTP_403_FORBIDDEN)
        return Response(
            {
                "id": str(organization.id),
                "name": organization.name,
                "slug": organization.slug,
                "role": get_request_role(request),
                "settings": organization.settings,
            }
        )


class DepartmentViewSet(TenantModelViewSet):
    serializer_class = DepartmentSerializer
    queryset = Department.objects.all()
    search_fields = ["name", "code", "description"]
    ordering_fields = ["name", "code", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        return context


class MembershipViewSet(TenantModelViewSet):
    serializer_class = MembershipSerializer
    queryset = Membership.objects.select_related("user", "department", "organization").all()
    search_fields = ["user__username", "user__email", "title", "role"]
    ordering_fields = ["created_at", "role", "user__username"]
    write_roles = [ADMIN]

    def perform_create(self, serializer):
        membership = serializer.save(organization=self.organization())
        log_action(self.request, "create", membership)

    def perform_update(self, serializer):
        membership = serializer.save()
        log_action(self.request, "update", membership)
