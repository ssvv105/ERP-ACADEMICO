from django.contrib import admin

from .models import Cliente, Mascota


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("idCliente", "nombres", "cedula", "telefono", "estado")
    search_fields = ("idCliente", "nombres", "cedula")
    list_filter = ("estado",)


@admin.register(Mascota)
class MascotaAdmin(admin.ModelAdmin):
    list_display = ("idMascota", "nombre", "especie", "raza", "cliente", "estado")
    search_fields = ("idMascota", "nombre", "cliente__idCliente", "cliente__nombres")
    list_filter = ("especie", "estado")
