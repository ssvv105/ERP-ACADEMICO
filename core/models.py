from django.db import models, transaction


class CodigoDesdePk(models.Model):
    """Modelo abstracto que genera un código legible a partir de la PK.

    El código no se captura en formularios: se completa después del INSERT,
    cuando la PK ya existe, dentro de la misma transacción.
    """

    codigo = models.CharField(max_length=10, unique=True, editable=False)
    CODIGO_PREFIJO = ""
    CODIGO_ANCHO = 3

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.codigo:
            return super().save(*args, **kwargs)

        with transaction.atomic():
            super().save(*args, **kwargs)
            self.codigo = f"{self.CODIGO_PREFIJO}-{self.pk:0{self.CODIGO_ANCHO}d}"
            super().save(update_fields=["codigo"])

    def __str__(self):
        return self.codigo
