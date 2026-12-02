import uuid
from django.db import models
from django_mongodb_backend.fields import EmbeddedModelArrayField
from django_mongodb_backend.models import EmbeddedModel

class Tratamiento(EmbeddedModel):
    idProducto = models.CharField(max_length=20)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2)
    indicaciones = models.CharField(max_length=240, blank=True)
    idMovimiento = models.CharField(max_length=24, blank=True)

class Consulta(models.Model):
    idConsulta = models.CharField(max_length=24, unique=True, editable=False)
    idMascota = models.CharField(max_length=20)
    veterinario = models.CharField(max_length=160)
    especialidad = models.CharField(max_length=100)
    fecha = models.DateTimeField(auto_now_add=True)
    diagnostico = models.TextField()
    observaciones = models.TextField(blank=True)
    tratamientos = EmbeddedModelArrayField(Tratamiento, default=list, blank=True)
    class Meta:
        db_table = "Consultas"
        ordering = ["-fecha"]
        indexes = [models.Index(fields=["idMascota", "fecha"]), models.Index(fields=["especialidad", "fecha"])]
    def save(self, *args, **kwargs):
        if not self.idConsulta:
            self.idConsulta = f"CON-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)
    def __str__(self):
        return f"{self.idConsulta} - {self.idMascota}"
