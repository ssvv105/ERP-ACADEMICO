from django.contrib import admin

from .models import Consulta, TratamientosConsulta


class TratamientosConsultaInline(admin.TabularInline):
    model = TratamientosConsulta
    extra = 0
    can_delete = False
    readonly_fields = ("producto", "cantidad", "movimiento")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Consulta)
class ConsultaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "mascota", "especialidad", "fecha_hora")
    search_fields = ("codigo", "mascota__codigo", "mascota__nombre", "diagnostico")
    list_filter = ("especialidad", "fecha_hora")
    readonly_fields = (
        "codigo",
        "mascota",
        "fecha_hora",
        "especialidad",
        "diagnostico",
        "notas",
        "registrado_por",
    )
    inlines = [TratamientosConsultaInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TratamientosConsulta)
class TratamientosConsultaAdmin(admin.ModelAdmin):
    list_display = ("consulta", "producto", "cantidad", "movimiento")
    search_fields = ("consulta__codigo", "producto__codigo", "producto__nombre")
    readonly_fields = ("consulta", "producto", "cantidad", "movimiento")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
