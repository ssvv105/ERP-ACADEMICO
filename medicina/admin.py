from django.contrib import admin
from .models import Consulta

@admin.register(Consulta)
class ConsultaAdmin(admin.ModelAdmin):
    list_display = ("idConsulta", "idMascota", "veterinario", "especialidad", "fecha")
    search_fields = ("idConsulta", "idMascota", "veterinario", "diagnostico")
    list_filter = ("especialidad", "fecha")
    readonly_fields = ("idConsulta", "fecha")
