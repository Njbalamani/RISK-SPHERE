from django.conf import settings
from django.core.files.storage import FileSystemStorage


def private_storage_factory():
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT, base_url=None)


private_storage = private_storage_factory()
