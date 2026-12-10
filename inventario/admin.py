from django.contrib import admin

from .models import Movimiento, Producto, ProveedoresAlternativos


class ProveedoresAlternativosInline(admin.TabularInline):
    model = ProveedoresAlternativos
    extra = 1


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        "codigo",
        "nombre",
        "tipo",
        "existencia",
        "stock_minimo",
        "fecha_caducidad",
        "vida_util_dias",
        "activo",
    )
    search_fields = ("codigo", "nombre")
    list_filter = ("tipo", "activo")
    readonly_fields = ("codigo",)
    inlines = [ProveedoresAlternativosInline]

    def get_readonly_fields(self, request, obj=None):
        # La existencia solo se captura al crear el producto; después cambia
        # únicamente por movimientos de inventario.
        if obj is not None:
            return ("codigo", "existencia")
        return ("codigo",)


@admin.register(ProveedoresAlternativos)
class ProveedoresAlternativosAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "producto",
        "precio_unitario",
        "dias_entrega",
        "pedido_minimo",
        "activo",
    )
    search_fields = ("nombre", "producto__codigo", "producto__nombre")
    list_filter = ("activo",)


@admin.register(Movimiento)
class MovimientoAdmin(admin.ModelAdmin):
    list_display = (
        "codigo",
        "producto",
        "tipo",
        "cantidad",
        "fecha",
        "consulta",
    )
    search_fields = ("codigo", "producto__codigo", "consulta__codigo")
    list_filter = ("tipo", "fecha")
    readonly_fields = (
        "codigo",
        "producto",
        "tipo",
        "cantidad",
        "fecha",
        "consulta",
        "registrado_por",
        "observacion",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
