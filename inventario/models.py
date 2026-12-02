import uuid

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Producto(models.Model):
    TIPO_CHOICES = [
        ("medicamento", "Medicamento"),
        ("vacuna", "Vacuna"),
        ("insumo", "Insumo"),
    ]

    idProducto = models.CharField(max_length=20, unique=True, editable=False)
    nombre = models.CharField(max_length=140)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    existencia = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
    )
    stockMinimo = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
    )
    fechaCaducidad = models.DateField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    costo = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        db_table = "Productos"
        ordering = ["nombre"]
        indexes = [models.Index(fields=["tipo", "activo"])]
        constraints = [
            models.CheckConstraint(condition=Q(existencia__gte=0), name="producto_existencia_no_negativa"),
            models.CheckConstraint(condition=Q(stockMinimo__gte=0), name="producto_stock_minimo_no_negativo"),
            models.CheckConstraint(condition=Q(costo__gte=0), name="producto_costo_no_negativo"),
        ]

    def save(self, *args, **kwargs):
        if not self.idProducto:
            self.idProducto = f"PRO-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.idProducto} - {self.nombre}"


class ProveedorAlternativo(models.Model):
    producto = models.ForeignKey(
        Producto, on_delete=models.CASCADE, related_name="proveedores"
    )
    nombre = models.CharField(max_length=120)
    precioUnitario = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    diasEntrega = models.PositiveIntegerField(default=0)
    pedidoMinimo = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "ProveedoresAlternativos"
        ordering = ["precioUnitario"]

    def __str__(self):
        return f"{self.nombre} - {self.producto.nombre}"


class Movimiento(models.Model):
    TIPO_CHOICES = [("entrada", "Entrada"), ("salida", "Salida")]

    idMovimiento = models.CharField(max_length=24, unique=True, editable=False)
    producto = models.ForeignKey(
        Producto,
        to_field="idProducto",
        db_column="idProducto",
        on_delete=models.PROTECT,
        related_name="movimientos",
    )
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    cantidad = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    fecha = models.DateTimeField(auto_now_add=True)
    consulta = models.ForeignKey(
        "medicina.Consulta",
        to_field="idConsulta",
        db_column="idConsulta",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movimientos",
    )
    responsable = models.CharField(max_length=160, blank=True)
    observacion = models.CharField(max_length=240, blank=True)

    class Meta:
        db_table = "Movimientos"
        ordering = ["-fecha"]
        indexes = [
            models.Index(fields=["producto", "fecha"]),
            models.Index(fields=["tipo", "fecha"]),
            models.Index(fields=["consulta"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gt=0), name="movimiento_cantidad_positiva"),
        ]

    def save(self, *args, **kwargs):
        if not self.idMovimiento:
            self.idMovimiento = f"MOV-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.idMovimiento} - {self.tipo} - {self.producto_id}"
