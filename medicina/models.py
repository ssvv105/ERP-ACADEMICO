from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from core.models import CodigoDesdePk


class Consulta(CodigoDesdePk):
    CODIGO_PREFIJO = "CON"
    CODIGO_ANCHO = 4

    mascota = models.ForeignKey(
        "clientes.Mascota",
        on_delete=models.PROTECT,
        related_name="consultas",
    )
    fecha_hora = models.DateTimeField(default=timezone.now)
    especialidad = models.CharField(max_length=60)
    diagnostico = models.TextField()
    notas = models.TextField(blank=True, null=True)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="consultas_registradas",
    )

    class Meta:
        ordering = ["-fecha_hora", "-pk"]
        verbose_name = "consulta"
        verbose_name_plural = "consultas"

    def __str__(self):
        return f"{self.codigo} - {self.mascota.nombre}"


class TratamientosConsulta(models.Model):
    consulta = models.ForeignKey(
        Consulta,
        on_delete=models.PROTECT,
        related_name="tratamientos",
    )
    producto = models.ForeignKey(
        "inventario.Producto",
        on_delete=models.PROTECT,
        related_name="tratamientos",
    )
    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    movimiento = models.OneToOneField(
        "inventario.Movimiento",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="tratamiento",
    )

    class Meta:
        ordering = ["consulta", "pk"]
        verbose_name = "tratamiento de consulta"
        verbose_name_plural = "tratamientos de consulta"
        constraints = [
            models.UniqueConstraint(
                fields=["consulta", "producto"],
                name="uq_trat_consulta_producto",
            ),
            models.CheckConstraint(
                condition=Q(cantidad__gt=0),
                name="tratamiento_cantidad_positiva",
            ),
        ]

    def __str__(self):
        return f"{self.consulta.codigo} - {self.producto.codigo} x {self.cantidad}"
