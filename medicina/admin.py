from django.contrib import admin
from .models import Consulta

@admin.register(Consulta)
class ConsultaAdmin(admin.ModelAdmin):
    list_display = ("idConsulta", "idMascota", "veterinario", "especialidad", "fecha")
    search_fields = ("idConsulta", "idMascota", "veterinario", "diagnostico")
    list_filter = ("especialidad", "fecha")
    readonly_fields = ("idConsulta", "fecha", "idMascota", "veterinario", "especialidad", "diagnostico", "observaciones", "tratamientos")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return False
