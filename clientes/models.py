import uuid

from django.db import models


def generar_codigo(prefijo):
    return f"{prefijo}-{uuid.uuid4().hex[:8].upper()}"


class Cliente(models.Model):
    idCliente = models.CharField(max_length=20, unique=True, editable=False)
    cedula = models.CharField(max_length=10, blank=True)
    nombres = models.CharField(max_length=160)
    telefono = models.CharField(max_length=20, blank=True)
    correo = models.EmailField(blank=True)
    direccion = models.CharField(max_length=240, blank=True)
    estado = models.CharField(max_length=12, default="activo")

    class Meta:
        db_table = "Clientes"
        ordering = ["nombres"]

    def save(self, *args, **kwargs):
        if not self.idCliente:
            self.idCliente = generar_codigo("CLI")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.idCliente} - {self.nombres}"


class Mascota(models.Model):
    idMascota = models.CharField(max_length=20, unique=True, editable=False)
    cliente = models.ForeignKey(
        Cliente,
        to_field="idCliente",
        db_column="idCliente",
        on_delete=models.PROTECT,
        related_name="mascotas",
    )
    nombre = models.CharField(max_length=100)
    especie = models.CharField(max_length=60)
    raza = models.CharField(max_length=80, blank=True)
    sexo = models.CharField(max_length=20, blank=True)
    fechaNacimiento = models.DateField(null=True, blank=True)
    peso = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    alergias = models.JSONField(default=list, blank=True)
    condicionesCronicas = models.JSONField(default=list, blank=True)
    estado = models.CharField(max_length=12, default="activo")

    class Meta:
        db_table = "Mascotas"
        ordering = ["nombre"]
        indexes = [models.Index(fields=["cliente"])]

    def save(self, *args, **kwargs):
        if not self.idMascota:
            self.idMascota = generar_codigo("MAS")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.idMascota} - {self.nombre}"
