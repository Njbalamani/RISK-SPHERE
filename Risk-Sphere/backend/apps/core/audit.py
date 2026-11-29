from django.db.models import Model

from .models import AuditLog


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip() or None
    return request.META.get("REMOTE_ADDR") or None


def log_action(request, action, instance, changes=None):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return None
    organization = getattr(request, "risksphere_organization", None)
    if organization is None and isinstance(instance, Model):
        organization = getattr(instance, "organization", None)
    return AuditLog.objects.create(
        organization=organization,
        user=user,
        action=action,
        entity_type=instance._meta.label if isinstance(instance, Model) else str(instance),
        entity_id=str(instance.pk) if isinstance(instance, Model) else "",
        changes=changes or {},
        ip_address=client_ip(request),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:512],
    )
