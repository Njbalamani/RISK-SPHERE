from django.conf import settings
from django.http import HttpResponse

from apps.core.tenant import get_request_organization

from .urls import urlpatterns

urlpatterns = urlpatterns + []


def health(request):
    organization = None
    if getattr(request, "user", None) and request.user.is_authenticated:
        organization = get_request_organization(request)
    return HttpResponse(
        "ok" if organization else "ok",
        content_type="text/plain",
        status=200,
    )


health.urlpatterns = []
