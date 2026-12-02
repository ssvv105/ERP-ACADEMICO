from django.contrib import admin
from django.http import JsonResponse
from django.urls import path

def health(request):
    return JsonResponse({"application": "VetCore ERP", "status": "ok"})

urlpatterns = [path("", health, name="health"), path("admin/", admin.site.urls)]
