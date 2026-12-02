from collections import defaultdict
from decimal import Decimal
from django.db.models import F
from django.utils import timezone
from django_mongodb_backend import transaction
from clientes.models import Mascota
from inventario.models import Movimiento, Producto
from .exceptions import ReglaNegocioError
from .models import Consulta, Tratamiento

@transaction.atomic
def registrar_consulta(*, id_mascota, veterinario, especialidad, diagnostico,
                       tratamientos, observaciones="", responsable=""):
    """Registra consulta y salidas de inventario de forma atómica en MongoDB."""
    if not Mascota.objects.filter(idMascota=id_mascota, estado="activo").exists():
        raise ReglaNegocioError("La mascota no existe o está inactiva.")
    if not diagnostico.strip():
        raise ReglaNegocioError("El diagnóstico es obligatorio.")

    items = list(tratamientos or [])
    cantidades = defaultdict(lambda: Decimal("0"))
    normalizados = []
    for item in items:
        id_producto = str(item.get("idProducto", "")).strip()
        cantidad = Decimal(str(item.get("cantidad", "0")))
        if not id_producto:
            raise ReglaNegocioError("Cada tratamiento debe indicar un producto.")
        if cantidad <= 0:
            raise ReglaNegocioError("La cantidad debe ser mayor que cero.")
        cantidades[id_producto] += cantidad
        normalizados.append((id_producto, cantidad, str(item.get("indicaciones", ""))))

    productos = {}
    hoy = timezone.localdate()
    for id_producto, total in cantidades.items():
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
                f"Stock insuficiente para {producto.nombre}. Disponible: "
                f"{producto.existencia}; solicitado: {total}."
            )
        productos[id_producto] = producto

    consulta = Consulta.objects.create(
        idMascota=id_mascota, veterinario=veterinario, especialidad=especialidad,
        diagnostico=diagnostico, observaciones=observaciones, tratamientos=[],
    )
    detalle = []
    for id_producto, cantidad, indicaciones in normalizados:
        producto = productos[id_producto]
        actualizado = Producto.objects.filter(
            pk=producto.pk, activo=True, existencia__gte=cantidad
        ).update(existencia=F("existencia") - cantidad)
        if actualizado != 1:
            raise ReglaNegocioError(
                f"Stock insuficiente de {producto.nombre}; operación cancelada."
            )
        movimiento = Movimiento.objects.create(
            idProducto=id_producto, tipo="salida", cantidad=cantidad,
            idConsulta=consulta.idConsulta, responsable=responsable or veterinario,
            observacion=f"Tratamiento de consulta {consulta.idConsulta}",
        )
        detalle.append(Tratamiento(
            idProducto=id_producto, cantidad=cantidad,
            indicaciones=indicaciones, idMovimiento=movimiento.idMovimiento,
        ))
    consulta.tratamientos = detalle
    consulta.save(update_fields=["tratamientos"])
    return consulta
