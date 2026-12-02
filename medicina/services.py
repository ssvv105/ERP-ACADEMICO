from collections import defaultdict
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from clientes.models import Mascota
from inventario.models import Movimiento, Producto
from .exceptions import ReglaNegocioError
from .models import Consulta, TratamientoConsulta


@transaction.atomic
def registrar_consulta(
    *,
    id_mascota,
    veterinario,
    especialidad,
    diagnostico,
    tratamientos,
    observaciones="",
    responsable="",
):
    """Registra una consulta y descuenta los productos utilizados en una sola transacción SQLite."""
    mascota = Mascota.objects.filter(
        idMascota=id_mascota, estado="activo"
    ).first()
    if mascota is None:
        raise ReglaNegocioError("La mascota no existe o está inactiva.")

    diagnostico = (diagnostico or "").strip()
    if not diagnostico:
        raise ReglaNegocioError("El diagnóstico es obligatorio.")

    items = list(tratamientos or [])
    normalizados = []
    cantidades_totales = defaultdict(lambda: Decimal("0"))

    for item in items:
        id_producto = str(item.get("idProducto", "")).strip()
        if not id_producto:
            raise ReglaNegocioError("Cada tratamiento debe indicar un producto.")

        try:
            cantidad = Decimal(str(item.get("cantidad", "0")))
        except (InvalidOperation, TypeError, ValueError):
            raise ReglaNegocioError("La cantidad del tratamiento no es válida.")

        if cantidad <= 0:
            raise ReglaNegocioError("La cantidad debe ser mayor que cero.")

        indicaciones = str(item.get("indicaciones", "")).strip()
        normalizados.append((id_producto, cantidad, indicaciones))
        cantidades_totales[id_producto] += cantidad

    productos = {}
    hoy = timezone.localdate()

    for id_producto, total in cantidades_totales.items():
        try:
            producto = Producto.objects.get(idProducto=id_producto)
        except Producto.DoesNotExist:
            raise ReglaNegocioError(f"El producto {id_producto} no existe.")

        if not producto.activo:
            raise ReglaNegocioError(f"El producto {producto.nombre} está inactivo.")

        if producto.fechaCaducidad and producto.fechaCaducidad < hoy:
            raise ReglaNegocioError(f"El producto {producto.nombre} está vencido.")

        if producto.existencia < total:
            raise ReglaNegocioError(
                f"Stock insuficiente para {producto.nombre}. "
                f"Disponible: {producto.existencia}; solicitado: {total}."
            )

        productos[id_producto] = producto

    consulta = Consulta.objects.create(
        mascota=mascota,
        veterinario=veterinario,
        especialidad=especialidad,
        diagnostico=diagnostico,
        observaciones=observaciones,
    )

    for id_producto, cantidad, indicaciones in normalizados:
        producto = productos[id_producto]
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
            responsable=responsable or veterinario,
            observacion=f"Tratamiento de consulta {consulta.idConsulta}",
        )

        TratamientoConsulta.objects.create(
            consulta=consulta,
            producto=producto,
            cantidad=cantidad,
            indicaciones=indicaciones,
            movimiento=movimiento,
        )

    return consulta
