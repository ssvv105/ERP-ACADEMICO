from decimal import Decimal, InvalidOperation, ROUND_CEILING

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone

from .models import Movimiento, Producto


def _a_decimal(valor):
    try:
        return Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError("La cantidad no es un número válido.")


# ---------------------------------------------------------------------------
# TPS de inventario
# ---------------------------------------------------------------------------


@transaction.atomic
def registrar_entrada_inventario(producto, cantidad, observacion="", usuario=None):
    """Registra una entrada de stock y actualiza la existencia del producto.

    La entrada se crea como `Movimiento` de tipo `entrada` con `consulta=None`
    y luego se incrementa la existencia con una actualización atómica. Si algo
    falla, la transacción se revierte por completo.
    """
    if producto is None:
        raise ValidationError("El producto es obligatorio.")

    cantidad = _a_decimal(cantidad)
    if cantidad <= 0:
        raise ValidationError("La cantidad de la entrada debe ser mayor que cero.")

    if not producto.activo:
        raise ValidationError(f"El producto {producto.codigo} está inactivo.")

    movimiento = Movimiento.objects.create(
        producto=producto,
        tipo="entrada",
        cantidad=cantidad,
        consulta=None,
        registrado_por=usuario,
        observacion=observacion or None,
    )

    Producto.objects.filter(pk=producto.pk).update(
        existencia=F("existencia") + cantidad
    )
    producto.refresh_from_db(fields=["existencia"])
    return movimiento


@transaction.atomic
def registrar_movimiento_inverso(movimiento, observacion="", usuario=None):
    """Registra el movimiento inverso de una salida, sin editar ni borrar.

    El kardex es inmutable: una corrección se representa con un movimiento
    nuevo de signo contrario. Solo se revierten salidas (las entradas exigirían
    una consulta por la restricción `entrada ⇒ consulta IS NULL`).
    """
    if movimiento is None:
        raise ValidationError("El movimiento es obligatorio.")

    if movimiento.tipo != "salida":
        raise ValidationError(
            "Solo se pueden revertir movimientos de salida. "
            "Las entradas se corrigen con una salida vinculada a una consulta."
        )

    movimiento_inverso = Movimiento.objects.create(
        producto=movimiento.producto,
        tipo="entrada",
        cantidad=movimiento.cantidad,
        consulta=None,
        registrado_por=usuario,
        observacion=observacion
        or f"Reverso del movimiento {movimiento.codigo}",
    )

    Producto.objects.filter(pk=movimiento.producto_id).update(
        existencia=F("existencia") + movimiento.cantidad
    )
    return movimiento_inverso


# ---------------------------------------------------------------------------
# DSS: comparación de proveedores alternativos
# ---------------------------------------------------------------------------


def consumo_del_periodo(producto, mes=None, anio=None):
    """Unidades consumidas en salidas vinculadas a consultas (opcionalmente por mes)."""
    salidas = Movimiento.objects.filter(
        producto=producto,
        tipo="salida",
        consulta__isnull=False,
    )
    if mes and anio:
        salidas = salidas.filter(fecha__year=anio, fecha__month=mes)
    total = salidas.aggregate(total=Sum("cantidad"))["total"]
    return total or Decimal("0.00")


def ultimo_periodo_con_consumo(producto):
    """Devuelve (mes, anio) del último movimiento de salida o None."""
    ultimo = (
        Movimiento.objects.filter(
            producto=producto,
            tipo="salida",
            consulta__isnull=False,
        )
        .order_by("-fecha")
        .values_list("fecha", flat=True)
        .first()
    )
    if ultimo is None:
        return None
    local = timezone.localtime(ultimo)
    return local.month, local.year


def _unidades_a_pedir(faltante, pedido_minimo):
    if faltante <= 0:
        return Decimal("0.00")
    faltante = faltante.quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    return max(faltante, Decimal(pedido_minimo))


def _riesgo_desabastecimiento(producto, demanda_base, dias_entrega):
    """Clasifica el riesgo según la cobertura de stock frente al plazo de entrega."""
    if demanda_base <= 0:
        return "No calculable", None
    consumo_diario = (demanda_base / Decimal("30")).quantize(Decimal("0.0001"))
    cobertura_dias = (producto.existencia / consumo_diario).quantize(
        Decimal("0.01")
    )
    if dias_entrega > cobertura_dias:
        return "Alto", cobertura_dias
    if dias_entrega > cobertura_dias * Decimal("0.7"):
        return "Medio", cobertura_dias
    return "Bajo", cobertura_dias


def _restriccion_vida_util(producto, dias_entrega):
    """Evalúa la restricción de vida útil sin inventar datos faltantes.

    Criterio provisional (pendiente de ratificación por el equipo): la vida útil
    declarada y los días hasta la caducidad deben cubrir el tiempo de entrega.
    """
    if producto.vida_util_dias is None or producto.fecha_caducidad is None:
        return {
            "estado": "Restricción no disponible",
            "cumple": None,
            "detalle": (
                "Falta vida_util_dias o fecha_caducidad; no se evalúa la "
                "restricción para no inventar valores."
            ),
        }

    dias_hasta_caducidad = (producto.fecha_caducidad - timezone.localdate()).days
    vida_util_al_recibir = producto.vida_util_dias - dias_entrega
    caducidad_al_recibir = dias_hasta_caducidad - dias_entrega
    cumple = vida_util_al_recibir >= 0 and caducidad_al_recibir >= 0

    return {
        "estado": "Cumple" if cumple else "No cumple",
        "cumple": cumple,
        "detalle": (
            f"Vida útil al recibir: {vida_util_al_recibir} días; "
            f"días hasta la caducidad al recibir: {caducidad_al_recibir} días."
        ),
    }


def comparar_proveedores(
    producto,
    mes=None,
    anio=None,
    factor_demanda=Decimal("1.30"),
):
    """Compara proveedores alternativos para la reposición del próximo mes.

    La demanda base es el consumo real del período (salidas con consulta). Si
    no hay consumo, se usa `stock_minimo` como referencia y se informa en la
    pantalla. Sobre esa base se aplica el supuesto variable de +30 %.
    """
    if producto is None:
        raise ValidationError("Seleccione un producto para comparar proveedores.")

    factor_demanda = _a_decimal(factor_demanda)
    if factor_demanda <= 0:
        raise ValidationError("El factor de demanda debe ser mayor que cero.")

    if not (mes and anio):
        periodo = ultimo_periodo_con_consumo(producto)
        if periodo is not None:
            mes, anio = periodo

    demanda_base = consumo_del_periodo(producto, mes=mes, anio=anio)
    if demanda_base > 0:
        origen_demanda = (
            "Consumo real del período: salidas vinculadas a consultas."
        )
    else:
        demanda_base = producto.stock_minimo
        origen_demanda = (
            "Sin consumo registrado en el período: se usa el stock mínimo "
            "como referencia de demanda."
        )

    demanda_30 = (demanda_base * factor_demanda).quantize(
        Decimal("0.01"), rounding=ROUND_CEILING
    )
    objetivo = max(demanda_30, producto.stock_minimo)
    faltante = max(objetivo - producto.existencia, Decimal("0.00"))

    proveedores = list(
        producto.proveedores.filter(activo=True).order_by(
            "precio_unitario", "dias_entrega"
        )
    )

    filas = []
    for proveedor in proveedores:
        riesgo, cobertura = _riesgo_desabastecimiento(
            producto, demanda_base, proveedor.dias_entrega
        )
        restriccion = _restriccion_vida_util(producto, proveedor.dias_entrega)

        faltante_base = max(
            max(demanda_base, producto.stock_minimo) - producto.existencia,
            Decimal("0.00"),
        )
        faltante_30 = faltante

        unidades_base = _unidades_a_pedir(faltante_base, proveedor.pedido_minimo)
        unidades_30 = _unidades_a_pedir(faltante_30, proveedor.pedido_minimo)

        costo_base = (unidades_base * proveedor.precio_unitario).quantize(
            Decimal("0.01")
        )
        costo_30 = (unidades_30 * proveedor.precio_unitario).quantize(
            Decimal("0.01")
        )

        filas.append(
            {
                "proveedor": proveedor,
                "nombre": proveedor.nombre,
                "precio_unitario": proveedor.precio_unitario,
                "dias_entrega": proveedor.dias_entrega,
                "pedido_minimo": proveedor.pedido_minimo,
                "unidades_base": unidades_base,
                "unidades_30": unidades_30,
                "costo_base": costo_base,
                "costo_30": costo_30,
                "excedente_pedido_minimo": max(
                    unidades_30 - faltante_30, Decimal("0.00")
                ),
                "riesgo": riesgo,
                "cobertura_dias": cobertura,
                "restriccion_vida_util": restriccion["estado"],
                "cumple_vida_util": restriccion["cumple"],
                "detalle_vida_util": restriccion["detalle"],
            }
        )

    recomendado = None
    alternativa_riesgo = None
    justificacion = "No hay proveedores alternativos activos para este producto."

    if filas:
        elegibles = [
            fila for fila in filas if fila["cumple_vida_util"] is not False
        ]
        if not elegibles:
            elegibles = filas

        recomendado = min(
            elegibles, key=lambda fila: (fila["costo_30"], fila["dias_entrega"])
        )

        orden_riesgo = {"Bajo": 0, "Medio": 1, "Alto": 2, "No calculable": 3}
        alternativa_riesgo = min(
            filas,
            key=lambda fila: (
                orden_riesgo.get(fila["riesgo"], 4),
                fila["costo_30"],
            ),
        )

        if faltante <= 0:
            justificacion = (
                "La existencia actual cubre la demanda proyectada (+30 %); "
                "no se requiere reposición en este período, pero se muestran "
                "las alternativas para la siguiente compra."
            )
        else:
            justificacion = (
                f"Se recomienda {recomendado['nombre']}: el menor costo total "
                f"para cubrir la demanda con +30 % es "
                f"${recomendado['costo_30']} por "
                f"{recomendado['unidades_30']} unidades "
                f"(${recomendado['precio_unitario']} c/u), con entrega en "
                f"{recomendado['dias_entrega']} días y riesgo de "
                f"desabastecimiento {recomendado['riesgo']}. "
                f"Pedido mínimo: {recomendado['pedido_minimo']} unidades"
            )
            if recomendado["excedente_pedido_minimo"] > 0:
                justificacion += (
                    f" (el pedido mínimo obliga a comprar "
                    f"{recomendado['excedente_pedido_minimo']} unidades más "
                    f"que el faltante)."
                )
            else:
                justificacion += "."

            if recomendado["restriccion_vida_util"] == "Restricción no disponible":
                justificacion += (
                    " La restricción de vida útil no está disponible porque "
                    "faltan datos del producto."
                )

            if (
                alternativa_riesgo
                and alternativa_riesgo is not recomendado
                and orden_riesgo.get(alternativa_riesgo["riesgo"], 4)
                < orden_riesgo.get(recomendado["riesgo"], 4)
            ):
                justificacion += (
                    f" Si se prioriza el riesgo de desabastecimiento, "
                    f"{alternativa_riesgo['nombre']} ofrece riesgo "
                    f"{alternativa_riesgo['riesgo']} con un costo de "
                    f"${alternativa_riesgo['costo_30']}."
                )

    return {
        "producto": producto,
        "mes": mes,
        "anio": anio,
        "factor_demanda": factor_demanda,
        "demanda_base": demanda_base,
        "demanda_30": demanda_30,
        "origen_demanda": origen_demanda,
        "existencia": producto.existencia,
        "stock_minimo": producto.stock_minimo,
        "objetivo": objetivo,
        "faltante": faltante,
        "filas": filas,
        "recomendado": recomendado,
        "alternativa_riesgo": alternativa_riesgo,
        "justificacion": justificacion,
        "vida_util_disponible": (
            producto.vida_util_dias is not None
            and producto.fecha_caducidad is not None
        ),
        "criterio_vida_util_provisional": True,
    }
