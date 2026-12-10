from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from core.models import CodigoDesdePk


class Cliente(CodigoDesdePk):
    CODIGO_PREFIJO = "CLI"
    CODIGO_ANCHO = 3

    cedula = models.CharField(max_length=13, unique=True)
    nombres = models.CharField(max_length=120)
    telefono = models.CharField(max_length=20)
    correo = models.EmailField(blank=True, null=True)
    direccion = models.CharField(max_length=200, blank=True, null=True)
    estado = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombres"]
        verbose_name = "cliente"
        verbose_name_plural = "clientes"

    def __str__(self):
        return f"{self.codigo} - {self.nombres}"


class Mascota(CodigoDesdePk):
    CODIGO_PREFIJO = "MAS"
    CODIGO_ANCHO = 3

    SEXO_CHOICES = [
        ("M", "Macho"),
        ("H", "Hembra"),
    ]

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="mascotas",
    )
    nombre = models.CharField(max_length=80)
    especie = models.CharField(max_length=40)
    raza = models.CharField(max_length=60, blank=True, null=True)
    sexo = models.CharField(
        max_length=1,
        choices=SEXO_CHOICES,
        blank=True,
        null=True,
    )
    fecha_nacimiento = models.DateField(blank=True, null=True)
    peso = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    alergias = models.TextField(blank=True, null=True)
    condiciones_cronicas = models.TextField(blank=True, null=True)
    estado = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "mascota"
        verbose_name_plural = "mascotas"

    def __str__(self):
        return f"{self.codigo} - {self.nombre} ({self.cliente.codigo})"
