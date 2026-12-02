from django.contrib import admin
from .models import Movimiento, Producto

@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("idProducto", "nombre", "tipo", "existencia", "stockMinimo", "fechaCaducidad", "activo")
    search_fields = ("idProducto", "nombre")
    list_filter = ("tipo", "activo")
    readonly_fields = ("idProducto", "existencia")

@admin.register(Movimiento)
class MovimientoAdmin(admin.ModelAdmin):
    list_display = ("idMovimiento", "idProducto", "tipo", "cantidad", "fecha", "idConsulta")
    search_fields = ("idMovimiento", "idProducto", "idConsulta")
    list_filter = ("tipo", "fecha")
    readonly_fields = ("idMovimiento", "idProducto", "tipo", "cantidad", "fecha", "idConsulta", "responsable", "observacion")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return False
