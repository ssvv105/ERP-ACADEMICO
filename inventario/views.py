from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView,
    DeleteView,
    FormView,
    ListView,
    UpdateView,
)

from core.services import periodos_disponibles

from .forms import (
    EntradaInventarioForm,
    ProductoCreateForm,
    ProductoUpdateForm,
    ProveedorAlternativoForm,
)
from .models import Movimiento, Producto, ProveedoresAlternativos
from .services import comparar_proveedores, registrar_entrada_inventario


class ProductoListView(ListView):
    model = Producto
    template_name = "inventario/producto_list.html"
    context_object_name = "productos"
    paginate_by = 20

    def get_queryset(self):
        queryset = (
            super()
            .get_queryset()
            .annotate(
                num_proveedores=Count(
                    "proveedores", filter=Q(proveedores__activo=True)
                )
            )
            .order_by("nombre", "pk")
        )
        busqueda = self.request.GET.get("q", "").strip()
        tipo = self.request.GET.get("tipo", "").strip()
        alerta = self.request.GET.get("alerta", "").strip()

        if busqueda:
            queryset = queryset.filter(
                Q(codigo__icontains=busqueda) | Q(nombre__icontains=busqueda)
            )
        if tipo in dict(Producto.TIPO_CHOICES):
            queryset = queryset.filter(tipo=tipo)
        if alerta == "1":
            queryset = queryset.filter(existencia__lte=F("stock_minimo"))

        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["busqueda"] = self.request.GET.get("q", "")
        contexto["tipo_seleccionado"] = self.request.GET.get("tipo", "")
        contexto["alerta"] = self.request.GET.get("alerta", "")
        contexto["tipos"] = Producto.TIPO_CHOICES
        contexto["hoy"] = timezone.localdate()
        return contexto


class ProductoCreateView(CreateView):
    model = Producto
    form_class = ProductoCreateForm
    template_name = "inventario/producto_form.html"

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        existencia = form.cleaned_data.get("existencia") or 0
        mensaje = (
            f"Producto {self.object.codigo} registrado correctamente."
        )
        if existencia > 0:
            mensaje += (
                " La existencia inicial quedó registrada como movimiento de "
                "entrada en el kardex."
            )
        messages.success(self.request, mensaje)
        return respuesta

    def get_success_url(self):
        return reverse("inventario:producto_list")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo"] = "Nuevo producto"
        contexto["es_edicion"] = False
        return contexto


class ProductoUpdateView(UpdateView):
    model = Producto
    form_class = ProductoUpdateForm
    template_name = "inventario/producto_form.html"

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(
            self.request,
            f"Producto {self.object.codigo} actualizado correctamente.",
        )
        return respuesta

    def get_success_url(self):
        return reverse("inventario:producto_list")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo"] = f"Editar producto {self.object.codigo}"
        contexto["es_edicion"] = True
        return contexto


class EntradaInventarioView(FormView):
    template_name = "inventario/entrada_form.html"
    form_class = EntradaInventarioForm

    def get_initial(self):
        inicial = super().get_initial()
        producto_id = self.request.GET.get("producto", "").strip()
        if producto_id.isdigit():
            inicial["producto"] = producto_id
        return inicial

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["productos_alerta"] = Producto.objects.filter(
            activo=True,
            existencia__lte=F("stock_minimo"),
        ).order_by("nombre")
        return contexto

    def form_valid(self, form):
        try:
            movimiento = registrar_entrada_inventario(
                producto=form.cleaned_data["producto"],
                cantidad=form.cleaned_data["cantidad"],
                observacion=form.cleaned_data["observacion"],
                usuario=(
                    self.request.user
                    if self.request.user.is_authenticated
                    else None
                ),
            )
        except ValidationError as error:
            for mensaje in error.messages:
                messages.error(self.request, mensaje)
            return self.form_invalid(form)

        messages.success(
            self.request,
            f"Entrada {movimiento.codigo} registrada: "
            f"{movimiento.cantidad} unidades de {movimiento.producto.nombre}.",
        )
        url = reverse("inventario:kardex")
        return redirect(f"{url}?producto={movimiento.producto_id}")


class KardexView(ListView):
    model = Movimiento
    template_name = "inventario/kardex.html"
    context_object_name = "movimientos"
    paginate_by = 30

    def get_queryset(self):
        queryset = Movimiento.objects.select_related(
            "producto", "consulta", "registrado_por"
        )
        producto_id = self.request.GET.get("producto", "").strip()
        tipo = self.request.GET.get("tipo", "").strip()

        if producto_id.isdigit():
            queryset = queryset.filter(producto_id=int(producto_id))
        if tipo in dict(Movimiento.TIPO_CHOICES):
            queryset = queryset.filter(tipo=tipo)

        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["productos"] = Producto.objects.order_by("nombre")
        contexto["producto_id"] = self.request.GET.get("producto", "")
        contexto["tipo_seleccionado"] = self.request.GET.get("tipo", "")
        return contexto


class ProveedorListView(ListView):
    model = ProveedoresAlternativos
    template_name = "inventario/proveedor_list.html"
    context_object_name = "proveedores"
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset().select_related("producto")
        producto_id = self.request.GET.get("producto", "").strip()
        busqueda = self.request.GET.get("q", "").strip()

        if producto_id.isdigit():
            queryset = queryset.filter(producto_id=int(producto_id))
        if busqueda:
            queryset = queryset.filter(
                Q(nombre__icontains=busqueda)
                | Q(producto__nombre__icontains=busqueda)
                | Q(producto__codigo__icontains=busqueda)
            )
        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["productos"] = Producto.objects.order_by("nombre")
        contexto["producto_id"] = self.request.GET.get("producto", "")
        contexto["busqueda"] = self.request.GET.get("q", "")
        return contexto


class ProveedorCreateView(CreateView):
    model = ProveedoresAlternativos
    form_class = ProveedorAlternativoForm
    template_name = "inventario/proveedor_form.html"

    def get_initial(self):
        inicial = super().get_initial()
        producto_id = self.request.GET.get("producto", "").strip()
        if producto_id.isdigit():
            inicial["producto"] = producto_id
        return inicial

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(
            self.request,
            f"Proveedor {self.object.nombre} registrado para "
            f"{self.object.producto.codigo}.",
        )
        return respuesta

    def get_success_url(self):
        return reverse("inventario:proveedor_list")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo"] = "Nuevo proveedor alternativo"
        return contexto


class ProveedorUpdateView(UpdateView):
    model = ProveedoresAlternativos
    form_class = ProveedorAlternativoForm
    template_name = "inventario/proveedor_form.html"

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(
            self.request,
            f"Proveedor {self.object.nombre} actualizado correctamente.",
        )
        return respuesta

    def get_success_url(self):
        return reverse("inventario:proveedor_list")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo"] = f"Editar proveedor {self.object.nombre}"
        return contexto


class ProveedorDeleteView(DeleteView):
    model = ProveedoresAlternativos
    template_name = "inventario/proveedor_confirm_delete.html"
    success_url = reverse_lazy("inventario:proveedor_list")

    def form_valid(self, form):
        nombre = self.object.nombre
        respuesta = super().form_valid(form)
        messages.success(
            self.request, f"Proveedor {nombre} eliminado correctamente."
        )
        return respuesta


def _periodo_solicitado(request):
    periodo = request.GET.get("periodo", "").strip()
    if not periodo:
        mes = request.GET.get("mes", "").strip()
        anio = request.GET.get("anio", "").strip()
        periodo = f"{mes}-{anio}"

    mes, _, anio = periodo.partition("-")
    if mes.isdigit() and anio.isdigit():
        mes, anio = int(mes), int(anio)
        if 1 <= mes <= 12 and 2000 <= anio <= 2100:
            return mes, anio
    return None, None


def dss(request):
    """Decisión de reposición: compara proveedores alternativos con +30 %."""
    productos = (
        Producto.objects.filter(proveedores__activo=True)
        .distinct()
        .order_by("existencia", "nombre")
    )

    producto = None
    producto_id = request.GET.get("producto", "").strip()
    if producto_id.isdigit():
        producto = get_object_or_404(Producto, pk=int(producto_id))
    elif productos.exists():
        producto = productos.first()

    mes, anio = _periodo_solicitado(request)
    resultado = None
    if producto is not None:
        resultado = comparar_proveedores(producto, mes=mes, anio=anio)

    return render(
        request,
        "inventario/dss.html",
        {
            "productos": productos,
            "producto_seleccionado": producto,
            "resultado": resultado,
            "periodos": periodos_disponibles(),
            "mes": (resultado or {}).get("mes"),
            "anio": (resultado or {}).get("anio"),
        },
    )
