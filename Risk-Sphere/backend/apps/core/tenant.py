from rest_framework.exceptions import PermissionDenied

from .audit import log_action


def get_request_organization(request):
    if hasattr(request, "risksphere_organization"):
        return request.risksphere_organization

    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        request.risksphere_organization = None
        request.risksphere_membership = None
        return None

    from apps.tenancy.models import Membership

    memberships = Membership.objects.select_related("organization").filter(
        user=user,
        is_active=True,
        organization__is_active=True,
    )
    header_slug = request.headers.get("X-Organization-Slug")
    query_slug = getattr(request, "query_params", {}).get("organization")
    slug = header_slug or query_slug
    if slug:
        membership = memberships.filter(organization__slug__iexact=slug).first()
        if not membership:
            raise PermissionDenied("Organization access denied.")
    else:
        membership = memberships.order_by("-is_default", "organization__name").first()

    request.risksphere_membership = membership
    request.risksphere_organization = membership.organization if membership else None
    return request.risksphere_organization


def get_request_role(request):
    get_request_organization(request)
    membership = getattr(request, "risksphere_membership", None)
    return membership.role if membership else None


class TenantViewSetMixin:
    def organization(self):
        return get_request_organization(self.request)

    def get_queryset(self):
        queryset = super().get_queryset()
        organization = self.organization()
        if not organization:
            return queryset.none()
        return queryset.filter(organization=organization)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        organization = self.organization()
        context["organization"] = organization
        context["membership"] = getattr(self.request, "risksphere_membership", None)
        context["role"] = get_request_role(self.request)
        return context

    def perform_create(self, serializer):
        instance = serializer.save(
            organization=self.organization(),
            created_by=self.request.user,
        )
        log_action(self.request, "create", instance)

    def perform_update(self, serializer):
        instance = serializer.save(updated_by=self.request.user)
        log_action(self.request, "update", instance)

    def perform_destroy(self, instance):
        log_action(self.request, "delete", instance)
        instance.delete()
