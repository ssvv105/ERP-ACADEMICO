from django.db.models import F
from django.shortcuts import render

from clientes.models import Cliente
from inventario.models import Producto
from medicina.models import Consulta

from .services import indicadores_mis, periodos_disponibles


def inicio(request):
    """Página de inicio con accesos y cifras reales del sistema."""
    return render(
        request,
        "home.html",
        {
            "total_clientes": Cliente.objects.count(),
            "total_productos": Producto.objects.count(),
            "total_consultas": Consulta.objects.count(),
            "productos_stock_bajo": Producto.objects.filter(
                existencia__lte=F("stock_minimo")
            ).count(),
        },
    )


def mis(request):
    """Pantalla MIS con exactamente dos indicadores mensuales."""
    periodos = periodos_disponibles()

    periodo = request.GET.get("periodo", "").strip()
    if not periodo:
        mes = request.GET.get("mes", "").strip()
        anio = request.GET.get("anio", "").strip()
        periodo = f"{mes}-{anio}"

    mes_texto, _, anio_texto = periodo.partition("-")
    if mes_texto.isdigit() and anio_texto.isdigit():
        mes, anio = int(mes_texto), int(anio_texto)
        if not (1 <= mes <= 12 and 2000 <= anio <= 2100):
            mes, anio = None, None
    else:
        mes, anio = None, None

    datos = indicadores_mis(mes=mes, anio=anio)

    return render(
        request,
        "mis.html",
        {
            "datos": datos,
            "periodos": periodos,
            "mes": datos["mes"],
            "anio": datos["anio"],
        },
    )
