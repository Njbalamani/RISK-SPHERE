from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(request):
    return JsonResponse({"status": "ok", "service": "RiskSphere"})


api_patterns = [
    path("", include("apps.core.urls")),
    path("auth/", include("apps.users.urls")),
    path("", include("apps.tenancy.urls")),
    path("", include("apps.documents.urls")),
    path("risks/", include("apps.risks.urls")),
    path("compliance/", include("apps.compliance.urls")),
    path("audits/", include("apps.audits.urls")),
    path("policies/", include("apps.policies.urls")),
    path("vendors/", include("apps.vendors.urls")),
    path("incidents/", include("apps.incidents.urls")),
    path("actions/", include("apps.actions.urls")),
    path("workflows/", include("apps.workflows.urls")),
    path("analytics/", include("apps.analytics.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", health, name="healthz"),
    path("api/", include(api_patterns)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
