from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AuditAssignmentViewSet,
    AuditChecklistViewSet,
    AuditReportViewSet,
    AuditViewSet,
    FindingViewSet,
)

router = DefaultRouter()
router.register("assignments", AuditAssignmentViewSet, basename="audit-assignment")
router.register("checklists", AuditChecklistViewSet, basename="audit-checklist")
router.register("findings", FindingViewSet, basename="finding")
router.register("reports", AuditReportViewSet, basename="audit-report")
router.register("", AuditViewSet, basename="audit")

urlpatterns = [path("", include(router.urls))]
