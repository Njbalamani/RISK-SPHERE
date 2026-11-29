from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AssessmentResponseViewSet,
    ComplianceAssessmentViewSet,
    ControlMappingViewSet,
    ControlViewSet,
    EvidenceViewSet,
    FrameworkViewSet,
    MonitoringPlanViewSet,
    RequirementViewSet,
)

router = DefaultRouter()
router.register("frameworks", FrameworkViewSet, basename="framework")
router.register("requirements", RequirementViewSet, basename="requirement")
router.register("controls", ControlViewSet, basename="control")
router.register("control-mappings", ControlMappingViewSet, basename="control-mapping")
router.register("assessments", ComplianceAssessmentViewSet, basename="compliance-assessment")
router.register("responses", AssessmentResponseViewSet, basename="assessment-response")
router.register("evidence", EvidenceViewSet, basename="evidence")
router.register("monitoring", MonitoringPlanViewSet, basename="monitoring-plan")

urlpatterns = [path("", include(router.urls))]
