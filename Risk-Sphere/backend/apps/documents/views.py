import os

from django.http import FileResponse
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.audit import log_action
from apps.core.permissions import ADMIN, AUDITOR, DEPARTMENT_MANAGER, RISK_MANAGER
from apps.core.views import TenantModelViewSet

from .models import Document
from .serializers import DocumentSerializer


class DocumentViewSet(TenantModelViewSet):
    serializer_class = DocumentSerializer
    queryset = Document.objects.all()
    search_fields = ["title", "description", "original_name", "classification"]
    ordering_fields = ["title", "created_at", "size", "classification"]
    write_roles = [ADMIN, AUDITOR, RISK_MANAGER, DEPARTMENT_MANAGER]

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        document = self.get_object()
        log_action(request, "download", document)
        handle = document.file.open("rb")
        response = FileResponse(handle, content_type=document.content_type or "application/octet-stream")
        safe_name = os.path.basename(document.original_name).replace('"', "").replace("\n", "")
        response["Content-Disposition"] = f'attachment; filename="{safe_name}"'
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response

    @action(detail=False, methods=["get"])
    def stats(self, request):
        documents = self.get_queryset()
        return Response(
            {
                "total": documents.count(),
                "restricted": documents.filter(classification="restricted").count(),
                "total_size": sum(document.size for document in documents),
            }
        )
