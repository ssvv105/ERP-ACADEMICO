from decimal import Decimal, ROUND_HALF_UP

from django.db.models import Count, Sum
from django.utils import timezone

from inventario.models import Movimiento
from medicina.models import Consulta

MESES = {
    1: "enero",
    2: "febrero",
    3: "marzo",
    4: "abril",
    5: "mayo",
    6: "junio",
    7: "julio",
    8: "agosto",
    9: "septiembre",
    10: "octubre",
    11: "noviembre",
    12: "diciembre",
}

PREGUNTA_CONSUMO = (
    "¿Qué productos concentran el consumo del inventario clínico y en qué "
    "proporción dentro del período?"
)
PREGUNTA_ESPECIALIDAD = (
    "¿Qué especialidades concentran la demanda de consultas y en qué "
    "proporción dentro del período?"
)


def _periodo_etiqueta(mes, anio):
    return f"{MESES.get(mes, mes).capitalize()} {anio}"


def _porcentaje(parte, total):
    if not total:
        return Decimal("0.00")
    return (Decimal(parte) / Decimal(total) * Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def periodos_disponibles():
    """Meses con consultas registradas, más el mes actual."""
    claves = set()
    for anio, mes in (
        Consulta.objects.values_list("fecha_hora__year", "fecha_hora__month")
        .distinct()
        .iterator()
    ):
        if anio and mes:
            claves.add((anio, mes))

    hoy = timezone.localdate()
    claves.add((hoy.year, hoy.month))

    return [
        {
            "anio": anio,
            "mes": mes,
            "etiqueta": _periodo_etiqueta(mes, anio),
        }
        for anio, mes in sorted(claves, reverse=True)
    ]


def _periodo_por_defecto():
    ultima = (
        Consulta.objects.order_by("-fecha_hora")
        .values_list("fecha_hora", flat=True)
        .first()
    )
    if ultima is not None:
        local = timezone.localtime(ultima)
        return local.month, local.year
    hoy = timezone.localdate()
    return hoy.month, hoy.year


def indicadores_mis(mes=None, anio=None):
    """Calcula exactamente los dos indicadores MIS del período solicitado.

    1. Consumo de productos: unidades de salidas con consulta del producto ÷
       total de unidades de salidas con consulta del período.
    2. Consultas por especialidad: consultas de la especialidad ÷ total de
       consultas del período.
    """
    if not (mes and anio):
        mes, anio = _periodo_por_defecto()

    salidas = Movimiento.objects.filter(
        tipo="salida",
        consulta__isnull=False,
        fecha__year=anio,
        fecha__month=mes,
    )

    total_unidades = salidas.aggregate(total=Sum("cantidad"))["total"] or Decimal(
        "0.00"
    )

    consumo = []
    for fila in (
        salidas.values("producto__codigo", "producto__nombre")
        .annotate(unidades=Sum("cantidad"))
        .order_by("-unidades", "producto__nombre")
    ):
        unidades = fila["unidades"] or Decimal("0.00")
        consumo.append(
            {
                "codigo": fila["producto__codigo"],
                "nombre": fila["producto__nombre"],
                "unidades": unidades,
                "porcentaje": _porcentaje(unidades, total_unidades),
            }
        )

    consultas = Consulta.objects.filter(
        fecha_hora__year=anio,
        fecha_hora__month=mes,
    )
    total_consultas = consultas.count()

    especialidades = []
    for fila in (
        consultas.values("especialidad")
        .annotate(total=Count("id"))
        .order_by("-total", "especialidad")
    ):
        especialidades.append(
            {
                "especialidad": fila["especialidad"],
                "consultas": fila["total"],
                "porcentaje": _porcentaje(fila["total"], total_consultas),
            }
        )

    return {
        "mes": mes,
        "anio": anio,
        "periodo": _periodo_etiqueta(mes, anio),
        "consumo": {
            "nombre": "Consumo de productos",
            "formula": (
                "Unidades consumidas del producto en salidas con consulta "
                "÷ total de unidades consumidas en esas mismas salidas del período"
            ),
            "pregunta": PREGUNTA_CONSUMO,
            "total": total_unidades,
            "filas": consumo,
        },
        "especialidades": {
            "nombre": "Consultas por especialidad",
            "formula": (
                "Consultas de la especialidad ÷ total de consultas del período"
            ),
            "pregunta": PREGUNTA_ESPECIALIDAD,
            "total": total_consultas,
            "filas": especialidades,
        },
    }
