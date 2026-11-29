from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import RiskCategoryViewSet, RiskTreatmentViewSet, RiskViewSet

router = DefaultRouter()
router.register("categories", RiskCategoryViewSet, basename="risk-category")
router.register("treatments", RiskTreatmentViewSet, basename="risk-treatment")
router.register("", RiskViewSet, basename="risk")

urlpatterns = [path("", include(router.urls))]
