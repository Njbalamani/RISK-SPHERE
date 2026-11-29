from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    PolicyAcknowledgmentViewSet,
    PolicyVersionViewSet,
    PolicyViewSet,
    ReviewScheduleViewSet,
)

router = DefaultRouter()
router.register("versions", PolicyVersionViewSet, basename="policy-version")
router.register("acknowledgments", PolicyAcknowledgmentViewSet, basename="policy-acknowledgment")
router.register("reviews", ReviewScheduleViewSet, basename="policy-review")
router.register("", PolicyViewSet, basename="policy")

urlpatterns = [path("", include(router.urls))]
