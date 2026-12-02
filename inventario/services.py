from decimal import Decimal
from django.db.models import F
from django_mongodb_backend import transaction
from .models import Movimiento, Producto

class InventarioError(Exception):
    pass

@transaction.atomic
def registrar_entrada(*, id_producto, cantidad, responsable="", observacion=""):
    cantidad = Decimal(str(cantidad))
    if cantidad <= 0:
        raise InventarioError("La cantidad debe ser mayor que cero.")
    try:
        producto = Producto.objects.get(idProducto=id_producto, activo=True)
    except Producto.DoesNotExist:
        raise InventarioError("El producto no existe o está inactivo.")
    Producto.objects.filter(pk=producto.pk, activo=True).update(existencia=F("existencia") + cantidad)
    return Movimiento.objects.create(
        idProducto=producto.idProducto, tipo="entrada", cantidad=cantidad,
        responsable=responsable, observacion=observacion,
    )
