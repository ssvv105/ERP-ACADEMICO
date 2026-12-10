from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.forms import formset_factory
from django.shortcuts import redirect, render
from django.views.generic import DetailView, ListView

from inventario.models import Producto

from .forms import ConsultaForm, TratamientoItemForm
from .models import Consulta
from .services import registrar_consulta_con_tratamientos

TratamientoFormSet = formset_factory(
    TratamientoItemForm,
    extra=2,
    can_delete=True,
)


class ConsultaListView(ListView):
    model = Consulta
    template_name = "medicina/consulta_list.html"
    context_object_name = "consultas"
    paginate_by = 20

    def get_queryset(self):
        queryset = (
            super()
            .get_queryset()
            .select_related("mascota", "mascota__cliente")
            .annotate(num_tratamientos=Count("tratamientos"))
            .order_by("-fecha_hora", "-pk")
        )
        busqueda = self.request.GET.get("q", "").strip()
        especialidad = self.request.GET.get("especialidad", "").strip()

        if busqueda:
            queryset = queryset.filter(
                Q(codigo__icontains=busqueda)
                | Q(mascota__nombre__icontains=busqueda)
                | Q(mascota__codigo__icontains=busqueda)
                | Q(diagnostico__icontains=busqueda)
            )
        if especialidad:
            queryset = queryset.filter(especialidad=especialidad)

        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["busqueda"] = self.request.GET.get("q", "")
        contexto["especialidad_seleccionada"] = self.request.GET.get(
            "especialidad", ""
        )
        contexto["especialidades"] = (
            Consulta.objects.values_list("especialidad", flat=True)
            .distinct()
            .order_by("especialidad")
        )
        return contexto


class ConsultaDetailView(DetailView):
    model = Consulta
    template_name = "medicina/consulta_detail.html"
    context_object_name = "consulta"

    def get_queryset(self):
        return super().get_queryset().select_related(
            "mascota", "mascota__cliente"
        )

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["tratamientos"] = self.object.tratamientos.select_related(
            "producto", "movimiento"
        )
        contexto["movimientos"] = self.object.movimientos.select_related(
            "producto", "registrado_por"
        )
        return contexto


def consulta_create(request):
    """Registra una consulta con uno o varios tratamientos (TPS atómico)."""
    if request.method == "POST":
        form = ConsultaForm(request.POST)
        formset = TratamientoFormSet(request.POST, prefix="tratamientos")

        if form.is_valid() and formset.is_valid():
            tratamientos = [
                {
                    "producto_id": item.cleaned_data["producto"].pk,
                    "cantidad": item.cleaned_data["cantidad"],
                }
                for item in formset.forms
                if item.cleaned_data
                and not item.cleaned_data.get("DELETE")
                and item.cleaned_data.get("producto")
            ]

            if not tratamientos:
                messages.error(
                    request,
                    "Agregue al menos un tratamiento con producto y cantidad.",
                )
            else:
                try:
                    consulta = registrar_consulta_con_tratamientos(
                        mascota=form.cleaned_data["mascota"],
                        especialidad=form.cleaned_data["especialidad"],
                        diagnostico=form.cleaned_data["diagnostico"],
                        tratamientos_data=tratamientos,
                        notas=form.cleaned_data["notas"],
                        usuario=(
                            request.user
                            if request.user.is_authenticated
                            else None
                        ),
                    )
                except ValidationError as error:
                    for mensaje in error.messages:
                        messages.error(request, mensaje)
                else:
                    messages.success(
                        request,
                        f"Consulta {consulta.codigo} registrada. "
                        f"Stock descontado y movimientos generados.",
                    )
                    return redirect(
                        "medicina:consulta_detail", pk=consulta.pk
                    )
    else:
        form = ConsultaForm()
        formset = TratamientoFormSet(prefix="tratamientos")

    productos = Producto.objects.filter(activo=True).order_by("nombre")

    return render(
        request,
        "medicina/consulta_form.html",
        {
            "form": form,
            "formset": formset,
            "productos": productos,
            "especialidades": (
                Consulta.objects.values_list("especialidad", flat=True)
                .distinct()
                .order_by("especialidad")
            ),
        },
    )
