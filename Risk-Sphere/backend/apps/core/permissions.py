from rest_framework.permissions import SAFE_METHODS, BasePermission

from .tenant import get_request_organization, get_request_role

ADMIN = "administrator"
AUDITOR = "auditor"
RISK_MANAGER = "risk_manager"
DEPARTMENT_MANAGER = "department_manager"


class TenantRolePermission(BasePermission):
    def has_permission(self, request, view):
        organization = get_request_organization(request)
        if not organization:
            return False
        role = get_request_role(request)
        if role == ADMIN:
            return True
        if request.method in SAFE_METHODS:
            return True
        allowed_roles = getattr(view, "write_roles", [ADMIN])
        return role in allowed_roles


class TenantAdminPermission(BasePermission):
    def has_permission(self, request, view):
        return bool(get_request_organization(request)) and get_request_role(request) == ADMIN


class TenantReadOnlyPermission(BasePermission):
    def has_permission(self, request, view):
        return bool(get_request_organization(request)) and request.method in SAFE_METHODS
