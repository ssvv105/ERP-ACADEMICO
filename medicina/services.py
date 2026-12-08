from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import F

from inventario.models import Movimiento, Producto

from .models import Consulta, TratamientosConsulta


class ReglaNegocioError(Exception):
    """Error de validación del flujo TPS."""


@transaction.atomic
def registrar_consulta(
    *,
    mascota,
    especialidad,
    diagnostico,
    tratamientos,
    registrado_por=None,
    notas=None,
):
    """Registra una consulta con sus tratamientos y descuenta existencias.

    Toda la operación es atómica: si una validación o el descuento falla, no
    queda ninguna consulta, tratamiento ni movimiento.
    """
    if mascota is None:
        raise ReglaNegocioError("La mascota es obligatoria.")

    if not mascota.estado:
        raise ReglaNegocioError("La mascota está inactiva.")

    especialidad = (especialidad or "").strip()
    if not especialidad:
        raise ReglaNegocioError("La especialidad es obligatoria.")

    diagnostico = (diagnostico or "").strip()
    if not diagnostico:
        raise ReglaNegocioError("El diagnóstico es obligatorio.")

    items = list(tratamientos or [])
    if not items:
        raise ReglaNegocioError("La consulta debe tener al menos un tratamiento.")

    normalizados = []
    productos_vistos = set()

    for item in items:
        producto = item.get("producto")
        if producto is None:
            raise ReglaNegocioError("Cada tratamiento debe indicar un producto.")

        if not isinstance(producto, Producto):
            referencia = str(producto)
            candidatos = Producto.objects.filter(codigo=referencia)
            if referencia.isdigit():
                candidatos = candidatos | Producto.objects.filter(pk=int(referencia))
            producto = candidatos.first()

        if producto is None:
            raise ReglaNegocioError("El producto indicado no existe.")

        try:
            cantidad = Decimal(str(item.get("cantidad", "0")))
        except (InvalidOperation, TypeError, ValueError):
            raise ReglaNegocioError("La cantidad del tratamiento no es válida.")

        if cantidad <= 0:
            raise ReglaNegocioError("La cantidad debe ser mayor que cero.")

        if producto.pk in productos_vistos:
            raise ReglaNegocioError(
                f"El producto {producto.codigo} está repetido en la consulta."
            )
        productos_vistos.add(producto.pk)

        if not producto.activo:
            raise ReglaNegocioError(f"El producto {producto.nombre} está inactivo.")

        if producto.esta_vencido:
            raise ReglaNegocioError(f"El producto {producto.nombre} está vencido.")

        if producto.existencia < cantidad:
            raise ReglaNegocioError(
                f"Stock insuficiente para {producto.nombre}. "
                f"Disponible: {producto.existencia}; solicitado: {cantidad}."
            )

        normalizados.append((producto, cantidad))

    consulta = Consulta.objects.create(
        mascota=mascota,
        especialidad=especialidad,
        diagnostico=diagnostico,
        notas=notas,
        registrado_por=registrado_por,
    )

    for producto, cantidad in normalizados:
        actualizado = Producto.objects.filter(
            pk=producto.pk,
            activo=True,
            existencia__gte=cantidad,
        ).update(existencia=F("existencia") - cantidad)

        if actualizado != 1:
            raise ReglaNegocioError(
                f"Stock insuficiente de {producto.nombre}; operación cancelada."
            )

        movimiento = Movimiento.objects.create(
            producto=producto,
            tipo="salida",
            cantidad=cantidad,
            consulta=consulta,
            registrado_por=registrado_por,
            observacion=f"Tratamiento de la consulta {consulta.codigo}",
        )

        TratamientosConsulta.objects.create(
            consulta=consulta,
            producto=producto,
            cantidad=cantidad,
            movimiento=movimiento,
        )

    return consulta
