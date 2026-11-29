from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CorrectiveActionViewSet

router = DefaultRouter()
router.register("corrective-actions", CorrectiveActionViewSet, basename="corrective-action")

urlpatterns = [path("", include(router.urls))]
