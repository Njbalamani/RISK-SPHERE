from rest_framework import viewsets
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated

from .exports import CsvExportMixin
from .models import AuditLog
from .permissions import TenantAdminPermission, TenantReadOnlyPermission, TenantRolePermission
from .serializers import AuditLogSerializer
from .tenant import TenantViewSetMixin


class TenantModelViewSet(TenantViewSetMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, TenantRolePermission]
    filter_backends = [SearchFilter, OrderingFilter]
    ordering = ["-created_at"]


class TenantReadOnlyViewSet(TenantViewSetMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, TenantReadOnlyPermission]
    filter_backends = [SearchFilter, OrderingFilter]
    ordering = ["-created_at"]


class TenantAdminModelViewSet(TenantViewSetMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, TenantAdminPermission]
    filter_backends = [SearchFilter, OrderingFilter]
    ordering = ["-created_at"]


class AuditLogViewSet(CsvExportMixin, TenantReadOnlyViewSet):
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related("user", "organization").all()
    search_fields = ["action", "entity_type", "entity_id", "user__username"]
    ordering_fields = ["created_at", "action", "entity_type"]
    export_filename = "audit-logs"

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        for field, key in (
            ("action", "action"),
            ("user_id", "user"),
            ("entity_type", "entity_type"),
            ("entity_id", "entity_id"),
        ):
            value = params.get(key)
            if value:
                queryset = queryset.filter(**{field: value})
        date_from = params.get("date_from")
        date_to = params.get("date_to")
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        return queryset
