from django.contrib import admin

from .models import Cliente, Mascota


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombres", "cedula", "telefono", "estado")
    search_fields = ("codigo", "nombres", "cedula")
    list_filter = ("estado",)
    readonly_fields = ("codigo", "creado", "actualizado")


@admin.register(Mascota)
class MascotaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nombre", "especie", "cliente", "estado")
    search_fields = ("codigo", "nombre", "cliente__codigo", "cliente__nombres")
    list_filter = ("especie", "estado")
    readonly_fields = ("codigo",)
