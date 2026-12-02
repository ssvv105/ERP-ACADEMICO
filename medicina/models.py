import uuid

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Consulta(models.Model):
    idConsulta = models.CharField(max_length=24, unique=True, editable=False)
    mascota = models.ForeignKey(
        "clientes.Mascota",
        to_field="idMascota",
        db_column="idMascota",
        on_delete=models.PROTECT,
        related_name="consultas",
    )
    veterinario = models.CharField(max_length=160)
    especialidad = models.CharField(max_length=100)
    fecha = models.DateTimeField(auto_now_add=True)
    diagnostico = models.TextField()
    observaciones = models.TextField(blank=True)

    class Meta:
        db_table = "Consultas"
        ordering = ["-fecha"]
        indexes = [
            models.Index(fields=["mascota", "fecha"]),
            models.Index(fields=["especialidad", "fecha"]),
        ]

    def save(self, *args, **kwargs):
        if not self.idConsulta:
            self.idConsulta = f"CON-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.idConsulta} - {self.mascota_id}"


class TratamientoConsulta(models.Model):
    consulta = models.ForeignKey(
        Consulta, on_delete=models.CASCADE, related_name="tratamientos"
    )
    producto = models.ForeignKey(
        "inventario.Producto",
        to_field="idProducto",
        db_column="idProducto",
        on_delete=models.PROTECT,
        related_name="tratamientos",
    )
    cantidad = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )
    indicaciones = models.CharField(max_length=240, blank=True)
    movimiento = models.OneToOneField(
        "inventario.Movimiento",
        on_delete=models.PROTECT,
        related_name="tratamiento_consulta",
    )

    class Meta:
        db_table = "TratamientosConsulta"
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gt=0), name="tratamiento_cantidad_positiva"),
        ]

    def __str__(self):
        return f"{self.producto_id} x {self.cantidad} ({self.consulta_id})"
