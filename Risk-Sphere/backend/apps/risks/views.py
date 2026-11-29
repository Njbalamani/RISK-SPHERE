from apps.core.exports import CsvExportMixin
from apps.core.permissions import ADMIN, RISK_MANAGER
from apps.core.views import TenantModelViewSet

from .models import Risk, RiskCategory, RiskTreatment
from .serializers import RiskCategorySerializer, RiskSerializer, RiskTreatmentSerializer


class RiskCategoryViewSet(TenantModelViewSet):
    serializer_class = RiskCategorySerializer
    queryset = RiskCategory.objects.all()
    search_fields = ["name", "code", "description"]
    ordering_fields = ["name", "code", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]


class RiskViewSet(CsvExportMixin, TenantModelViewSet):
    serializer_class = RiskSerializer
    queryset = Risk.objects.select_related("category", "owner", "department", "evidence").all()
    search_fields = ["code", "title", "description", "category__name", "owner__username"]
    ordering_fields = ["title", "code", "inherent_score", "residual_score", "created_at", "target_date"]
    write_roles = [ADMIN, RISK_MANAGER]
    export_filename = "risk-register"

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        filters = {
            "status": params.get("status"),
            "category": params.get("category"),
            "inherent_level": params.get("inherent_level"),
            "department": params.get("department"),
            "owner": params.get("owner"),
        }
        for field, value in filters.items():
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset


class RiskTreatmentViewSet(TenantModelViewSet):
    serializer_class = RiskTreatmentSerializer
    queryset = RiskTreatment.objects.select_related("risk", "owner", "evidence").all()
    search_fields = ["action", "notes", "risk__title"]
    ordering_fields = ["due_date", "status", "progress", "created_at"]
    write_roles = [ADMIN, RISK_MANAGER]

    def get_queryset(self):
        queryset = super().get_queryset()
        status_filter = self.request.query_params.get("status")
        risk_filter = self.request.query_params.get("risk")
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if risk_filter:
            queryset = queryset.filter(risk_id=risk_filter)
        return queryset
