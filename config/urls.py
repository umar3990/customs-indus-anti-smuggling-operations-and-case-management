from django.contrib import admin
from django.db import DatabaseError, connection
from django.http import HttpResponse
from django.urls import path
from django.views.generic import TemplateView


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return HttpResponse("Unavailable", status=503)
    return HttpResponse("Ready")


urlpatterns = [
    path("", TemplateView.as_view(template_name="index.html")),
    path("health/", health),
    path("admin/", admin.site.urls),
]
