from decimal import Decimal

from django import forms

from core.forms import BootstrapFormMixin

from .models import Producto, ProveedoresAlternativos


class ProductoCreateForm(BootstrapFormMixin, forms.ModelForm):
    """Alta de producto con existencia inicial.

    La existencia inicial se registra como movimiento de entrada; después solo
    cambia mediante movimientos de inventario.
    """

    existencia = forms.DecimalField(
        label="Existencia inicial",
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        initial=Decimal("0.00"),
        help_text=(
            "Si es mayor que cero se registrará automáticamente un movimiento "
            "de entrada en el kardex."
        ),
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
    )

    class Meta:
        model = Producto
        fields = [
            "nombre",
            "tipo",
            "existencia",
            "stock_minimo",
            "fecha_caducidad",
            "vida_util_dias",
            "costo",
            "activo",
        ]
        widgets = {
            "fecha_caducidad": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
            "stock_minimo": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "vida_util_dias": forms.NumberInput(attrs={"min": "0"}),
            "costo": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
        }


class ProductoUpdateForm(BootstrapFormMixin, forms.ModelForm):
    """Edición de producto sin acceso directo a la existencia."""

    class Meta:
        model = Producto
        fields = [
            "nombre",
            "tipo",
            "stock_minimo",
            "fecha_caducidad",
            "vida_util_dias",
            "costo",
            "activo",
        ]
        widgets = {
            "fecha_caducidad": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
            "stock_minimo": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "vida_util_dias": forms.NumberInput(attrs={"min": "0"}),
            "costo": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
        }


class EntradaInventarioForm(BootstrapFormMixin, forms.Form):
    producto = forms.ModelChoiceField(
        queryset=Producto.objects.filter(activo=True).order_by("nombre"),
        label="Producto",
    )
    cantidad = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        label="Cantidad a ingresar",
        widget=forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
    )
    observacion = forms.CharField(
        max_length=200,
        required=False,
        label="Observación",
        widget=forms.TextInput(
            attrs={"placeholder": "Compra, donación, ajuste, etc."}
        ),
    )


class ProveedorAlternativoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProveedoresAlternativos
        fields = [
            "producto",
            "nombre",
            "precio_unitario",
            "dias_entrega",
            "pedido_minimo",
            "activo",
        ]
        widgets = {
            "precio_unitario": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "dias_entrega": forms.NumberInput(attrs={"min": "1"}),
            "pedido_minimo": forms.NumberInput(attrs={"min": "1"}),
        }
