from decimal import Decimal

from django import forms

from clientes.models import Mascota
from core.forms import BootstrapFormMixin
from inventario.models import Producto


class ConsultaForm(BootstrapFormMixin, forms.Form):
    mascota = forms.ModelChoiceField(
        queryset=Mascota.objects.filter(estado=True).select_related("cliente"),
        label="Mascota",
        empty_label="Seleccione una mascota",
    )
    especialidad = forms.CharField(
        max_length=60,
        label="Especialidad",
        widget=forms.TextInput(
            attrs={
                "list": "lista-especialidades",
                "placeholder": "Escriba la especialidad",
            }
        ),
        help_text=(
            "El catálogo de especialidades no está definido; se usa el texto "
            "registrado para el indicador MIS."
        ),
    )
    diagnostico = forms.CharField(
        label="Diagnóstico",
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    notas = forms.CharField(
        label="Notas",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )


class TratamientoItemForm(BootstrapFormMixin, forms.Form):
    producto = forms.ModelChoiceField(
        queryset=Producto.objects.filter(activo=True).order_by("nombre"),
        label="Producto",
        empty_label="Seleccione un producto",
    )
    cantidad = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        label="Cantidad",
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
    )
