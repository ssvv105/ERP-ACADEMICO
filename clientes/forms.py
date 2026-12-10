from django import forms

from core.forms import BootstrapFormMixin

from .models import Cliente, Mascota


class ClienteForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Cliente
        fields = [
            "cedula",
            "nombres",
            "telefono",
            "correo",
            "direccion",
            "estado",
        ]
        widgets = {
            "cedula": forms.TextInput(attrs={"placeholder": "0102030405"}),
            "nombres": forms.TextInput(attrs={"placeholder": "Nombres y apellidos"}),
            "telefono": forms.TextInput(attrs={"placeholder": "0991234567"}),
        }


class MascotaForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Mascota
        fields = [
            "nombre",
            "especie",
            "raza",
            "sexo",
            "fecha_nacimiento",
            "peso",
            "alergias",
            "condiciones_cronicas",
            "estado",
        ]
        widgets = {
            "fecha_nacimiento": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
            "peso": forms.NumberInput(attrs={"step": "0.01", "min": "0"}),
            "alergias": forms.Textarea(attrs={"rows": 2}),
            "condiciones_cronicas": forms.Textarea(attrs={"rows": 2}),
        }
