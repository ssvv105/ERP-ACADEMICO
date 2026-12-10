from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F

from inventario.models import Movimiento, Producto

from .models import Consulta, TratamientosConsulta


class ReglaNegocioError(ValidationError):
    """Error de validación del flujo TPS.

    Hereda de `ValidationError` para que las vistas y los servicios puedan
    manejar un único tipo de error de negocio.
    """


def _resolver_producto(referencia):
    """Resuelve un producto por instancia, PK o código legible."""
    if isinstance(referencia, Producto):
        return referencia
    if referencia is None:
        return None

    texto = str(referencia).strip()
    if not texto:
        return None

    candidatos = Producto.objects.filter(codigo=texto)
    if texto.isdigit():
        candidatos = candidatos | Producto.objects.filter(pk=int(texto))
    return candidatos.first()


def _normalizar_tratamientos(tratamientos):
    """Valida los tratamientos y devuelve pares (producto, cantidad)."""
    items = list(tratamientos or [])
    if not items:
        raise ReglaNegocioError(
            "La consulta debe tener al menos un tratamiento."
        )

    normalizados = []
    productos_vistos = set()

    for item in items:
        producto = _resolver_producto(item.get("producto"))
        if producto is None:
            raise ReglaNegocioError("El producto indicado no existe.")

        try:
            cantidad = Decimal(str(item.get("cantidad", "0")))
        except (InvalidOperation, TypeError, ValueError):
            raise ReglaNegocioError(
                "La cantidad del tratamiento no es válida."
            )

        if cantidad <= 0:
            raise ReglaNegocioError("La cantidad debe ser mayor que cero.")

        if producto.pk in productos_vistos:
            raise ReglaNegocioError(
                f"El producto {producto.codigo} está repetido en la consulta."
            )
        productos_vistos.add(producto.pk)

        if not producto.activo:
            raise ReglaNegocioError(
                f"El producto {producto.nombre} está inactivo."
            )

        if producto.esta_vencido:
            raise ReglaNegocioError(
                f"El producto {producto.nombre} está vencido."
            )

        if producto.existencia < cantidad:
            raise ReglaNegocioError(
                f"Stock insuficiente para {producto.nombre}. "
                f"Disponible: {producto.existencia}; solicitado: {cantidad}."
            )

        normalizados.append((producto, cantidad))

    return normalizados


@transaction.atomic
def _registrar_consulta(
    *,
    mascota,
    especialidad,
    diagnostico,
    tratamientos,
    registrado_por=None,
    notas=None,
):
    """Núcleo atómico del TPS de consulta con tratamientos.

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

    normalizados = _normalizar_tratamientos(tratamientos)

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
            raise ValidationError(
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
    """Registra una consulta con tratamientos indicados como `{"producto": ...}`.

    Se mantiene por compatibilidad con el comando de datos y las pruebas
    existentes; delega en el mismo núcleo atómico.
    """
    return _registrar_consulta(
        mascota=mascota,
        especialidad=especialidad,
        diagnostico=diagnostico,
        tratamientos=tratamientos,
        registrado_por=registrado_por,
        notas=notas,
    )


@transaction.atomic
def registrar_consulta_con_tratamientos(
    *,
    mascota,
    especialidad,
    diagnostico,
    tratamientos_data,
    notas="",
    usuario=None,
):
    """TPS de consulta con tratamientos indicados como `{"producto_id": ...}`.

    `tratamientos_data` es una lista de diccionarios con `producto_id` y
    `cantidad`. Cada tratamiento genera exactamente un movimiento de salida
    enlazado con `OneToOneField`, y el stock se descuenta con una actualización
    condicional dentro de la misma transacción.
    """
    items = []
    for item in tratamientos_data or []:
        if not isinstance(item, dict):
            raise ReglaNegocioError(
                "Cada tratamiento debe indicar producto_id y cantidad."
            )
        items.append(
            {
                "producto": item.get("producto_id"),
                "cantidad": item.get("cantidad"),
            }
        )

    return _registrar_consulta(
        mascota=mascota,
        especialidad=especialidad,
        diagnostico=diagnostico,
        tratamientos=items,
        registrado_por=usuario,
        notas=notas or None,
    )
