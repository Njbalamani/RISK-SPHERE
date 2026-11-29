import csv
from io import StringIO

from django.http import HttpResponse
from rest_framework.decorators import action


def flatten_export_value(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, dict):
        for key in ("name", "title", "username", "label", "code", "id"):
            if value.get(key) not in (None, ""):
                return str(value[key])
        return ""
    if isinstance(value, (list, tuple)):
        return ", ".join(flatten_export_value(item) for item in value)
    return str(value)


def csv_download_response(rows, fieldnames, filename):
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({field: flatten_export_value(row.get(field)) for field in fieldnames})
    response = HttpResponse(output.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
    return response


class CsvExportMixin:
    export_filename = None

    @action(detail=False, methods=["get"], url_path="export")
    def export(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        fieldnames = list(self.get_serializer_class()(context={"request": request}).fields.keys())
        filename = self.export_filename or self.__class__.__name__.replace("ViewSet", "").lower()
        return csv_download_response(list(serializer.data), fieldnames, filename)
