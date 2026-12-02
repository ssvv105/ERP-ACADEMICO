import uuid
from django.db import models
from django_mongodb_backend.fields import EmbeddedModelArrayField
from django_mongodb_backend.models import EmbeddedModel

class ProveedorAlternativo(EmbeddedModel):
    nombre = models.CharField(max_length=120)
    precioUnitario = models.DecimalField(max_digits=12, decimal_places=2)
    diasEntrega = models.PositiveIntegerField(default=0)
    pedidoMinimo = models.PositiveIntegerField(default=1)

class Producto(models.Model):
    TIPO_CHOICES = [("medicamento", "Medicamento"), ("vacuna", "Vacuna"), ("insumo", "Insumo")]
    idProducto = models.CharField(max_length=20, unique=True, editable=False)
    nombre = models.CharField(max_length=140)
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    existencia = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    stockMinimo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    fechaCaducidad = models.DateField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    costo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    proveedores = EmbeddedModelArrayField(ProveedorAlternativo, default=list, blank=True)
    class Meta:
        db_table = "Productos"
        ordering = ["nombre"]
        indexes = [models.Index(fields=["tipo", "activo"])]
    def save(self, *args, **kwargs):
        if not self.idProducto:
            self.idProducto = f"PRO-{uuid.uuid4().hex[:8].upper()}"
        if self.existencia < 0 or self.stockMinimo < 0:
            raise ValueError("Existencia y stock mínimo no pueden ser negativos.")
        super().save(*args, **kwargs)
    def __str__(self):
        return f"{self.idProducto} - {self.nombre}"

class Movimiento(models.Model):
    TIPO_CHOICES = [("entrada", "Entrada"), ("salida", "Salida")]
    idMovimiento = models.CharField(max_length=24, unique=True, editable=False)
    idProducto = models.CharField(max_length=20)
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2)
    fecha = models.DateTimeField(auto_now_add=True)
    idConsulta = models.CharField(max_length=24, blank=True)
    responsable = models.CharField(max_length=160, blank=True)
    observacion = models.CharField(max_length=240, blank=True)
    class Meta:
        db_table = "Movimientos"
        ordering = ["-fecha"]
        indexes = [models.Index(fields=["idProducto", "fecha"]), models.Index(fields=["tipo", "fecha"]), models.Index(fields=["idConsulta"])]
    def save(self, *args, **kwargs):
        if not self.idMovimiento:
            self.idMovimiento = f"MOV-{uuid.uuid4().hex[:10].upper()}"
        if self.cantidad <= 0:
            raise ValueError("La cantidad del movimiento debe ser mayor que cero.")
        super().save(*args, **kwargs)
    def __str__(self):
        return f"{self.idMovimiento} - {self.tipo} - {self.idProducto}"
