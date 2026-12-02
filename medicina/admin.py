from django.contrib import admin

from .models import Consulta, TratamientoConsulta


class TratamientoConsultaInline(admin.TabularInline):
    model = TratamientoConsulta
    extra = 0
    can_delete = False
    readonly_fields = ("producto", "cantidad", "indicaciones", "movimiento")


@admin.register(Consulta)
class ConsultaAdmin(admin.ModelAdmin):
    list_display = ("idConsulta", "mascota", "veterinario", "especialidad", "fecha")
    search_fields = (
        "idConsulta", "mascota__idMascota", "mascota__nombre",
        "veterinario", "diagnostico",
    )
    list_filter = ("especialidad", "fecha")
    readonly_fields = (
        "idConsulta", "fecha", "mascota", "veterinario",
        "especialidad", "diagnostico", "observaciones",
    )
    inlines = [TratamientoConsultaInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return False
