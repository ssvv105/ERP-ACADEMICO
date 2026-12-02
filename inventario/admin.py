from django.contrib import admin
from .models import Movimiento, Producto

@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("idProducto", "nombre", "tipo", "existencia", "stockMinimo", "fechaCaducidad", "activo")
    search_fields = ("idProducto", "nombre")
    list_filter = ("tipo", "activo")

@admin.register(Movimiento)
class MovimientoAdmin(admin.ModelAdmin):
    list_display = ("idMovimiento", "idProducto", "tipo", "cantidad", "fecha", "idConsulta")
    search_fields = ("idMovimiento", "idProducto", "idConsulta")
    list_filter = ("tipo", "fecha")
    readonly_fields = ("idMovimiento", "fecha")
