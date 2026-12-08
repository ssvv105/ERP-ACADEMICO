from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import Q
from django.utils import timezone

from core.models import CodigoDesdePk


class Producto(CodigoDesdePk):
    CODIGO_PREFIJO = "PRO"
    CODIGO_ANCHO = 3

    TIPO_CHOICES = [
        ("medicamento", "Medicamento"),
        ("vacuna", "Vacuna"),
        ("insumo", "Insumo"),
    ]

    nombre = models.CharField(max_length=120)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    existencia = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    stock_minimo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    fecha_caducidad = models.DateField(blank=True, null=True)
    vida_util_dias = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
    )
    costo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "producto"
        verbose_name_plural = "productos"
        constraints = [
            models.CheckConstraint(
                condition=Q(existencia__gte=0),
                name="producto_existencia_no_negativa",
            ),
            models.CheckConstraint(
                condition=Q(stock_minimo__gte=0),
                name="producto_stock_minimo_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(costo__gte=0),
                name="producto_costo_no_negativo",
            ),
        ]

    def save(self, *args, **kwargs):
        creando = self._state.adding
        with transaction.atomic():
            super().save(*args, **kwargs)
            if creando and self.existencia > 0:
                Movimiento.objects.create(
                    producto=self,
                    tipo="entrada",
                    cantidad=self.existencia,
                    observacion="Entrada inicial de inventario",
                )

    @property
    def esta_vencido(self):
        return (
            self.fecha_caducidad is not None
            and self.fecha_caducidad < timezone.localdate()
        )

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class ProveedoresAlternativos(models.Model):
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name="proveedores",
    )
    nombre = models.CharField(max_length=120)
    precio_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    dias_entrega = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    pedido_minimo = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
    )
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["producto", "precio_unitario"]
        verbose_name = "proveedor alternativo"
        verbose_name_plural = "proveedores alternativos"
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "nombre"],
                name="uq_prov_alt_producto_nombre",
            ),
            models.CheckConstraint(
                condition=Q(precio_unitario__gte=0),
                name="prov_alt_precio_no_negativo",
            ),
            models.CheckConstraint(
                condition=Q(dias_entrega__gte=1),
                name="prov_alt_dias_entrega_positivos",
            ),
            models.CheckConstraint(
                condition=Q(pedido_minimo__gte=1),
                name="prov_alt_pedido_minimo_positivo",
            ),
        ]

    def __str__(self):
        return f"{self.nombre} - {self.producto.nombre}"


class Movimiento(CodigoDesdePk):
    CODIGO_PREFIJO = "MOV"
    CODIGO_ANCHO = 4

    TIPO_CHOICES = [
        ("entrada", "Entrada"),
        ("salida", "Salida"),
    ]

    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="movimientos",
    )
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    fecha = models.DateTimeField(default=timezone.now)
    consulta = models.ForeignKey(
        "medicina.Consulta",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="movimientos",
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="movimientos_registrados",
    )
    observacion = models.CharField(max_length=200, blank=True, null=True)

    class Meta:
        ordering = ["-fecha", "-pk"]
        verbose_name = "movimiento"
        verbose_name_plural = "movimientos"
        constraints = [
            models.CheckConstraint(
                condition=Q(cantidad__gt=0),
                name="movimiento_cantidad_positiva",
            ),
            models.CheckConstraint(
                condition=(
                    Q(tipo="entrada", consulta__isnull=True)
                    | Q(tipo="salida", consulta__isnull=False)
                ),
                name="movimiento_consulta_coherente",
            ),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.tipo} - {self.producto.codigo}"
