from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ControlFailureViewSet, EscalationViewSet, IncidentViewSet

router = DefaultRouter()
router.register("control-failures", ControlFailureViewSet, basename="control-failure")
router.register("escalations", EscalationViewSet, basename="escalation")
router.register("", IncidentViewSet, basename="incident")

urlpatterns = [path("", include(router.urls))]
