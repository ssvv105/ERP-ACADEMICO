from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import F

from .models import Movimiento, Producto


class InventarioError(Exception):
    """Error al registrar una operación de inventario."""


@transaction.atomic
def registrar_entrada(*, id_producto, cantidad, responsable="", observacion=""):
    try:
        cantidad = Decimal(str(cantidad))
    except (InvalidOperation, TypeError, ValueError):
        raise InventarioError("La cantidad ingresada no es válida.")

    if cantidad <= 0:
        raise InventarioError("La cantidad debe ser mayor que cero.")

    try:
        producto = Producto.objects.get(idProducto=id_producto, activo=True)
    except Producto.DoesNotExist:
        raise InventarioError("El producto no existe o está inactivo.")

    actualizado = Producto.objects.filter(
        pk=producto.pk, activo=True
    ).update(existencia=F("existencia") + cantidad)

    if actualizado != 1:
        raise InventarioError("No se pudo actualizar la existencia del producto.")

    return Movimiento.objects.create(
        producto=producto,
        tipo="entrada",
        cantidad=cantidad,
        responsable=responsable,
        observacion=observacion,
    )
