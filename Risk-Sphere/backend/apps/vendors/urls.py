from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    QuestionnaireTemplateViewSet,
    SecurityQuestionnaireViewSet,
    VendorAssessmentViewSet,
    VendorReviewViewSet,
    VendorViewSet,
)

router = DefaultRouter()
router.register("templates", QuestionnaireTemplateViewSet, basename="questionnaire-template")
router.register("assessments", VendorAssessmentViewSet, basename="vendor-assessment")
router.register("questionnaires", SecurityQuestionnaireViewSet, basename="security-questionnaire")
router.register("reviews", VendorReviewViewSet, basename="vendor-review")
router.register("", VendorViewSet, basename="vendor")

urlpatterns = [path("", include(router.urls))]
