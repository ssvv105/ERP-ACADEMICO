from django.contrib import messages
from django.db.models import Count, F, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from medicina.models import Consulta

from .forms import ClienteForm, MascotaForm
from .models import Cliente, Mascota


class ClienteListView(ListView):
    model = Cliente
    template_name = "clientes/cliente_list.html"
    context_object_name = "clientes"
    paginate_by = 20

    def get_queryset(self):
        queryset = (
            super()
            .get_queryset()
            .annotate(num_mascotas=Count("mascotas"))
            .order_by("nombres", "pk")
        )
        busqueda = self.request.GET.get("q", "").strip()
        if busqueda:
            queryset = queryset.filter(
                Q(codigo__icontains=busqueda)
                | Q(nombres__icontains=busqueda)
                | Q(cedula__icontains=busqueda)
                | Q(telefono__icontains=busqueda)
            )
        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["busqueda"] = self.request.GET.get("q", "")
        return contexto


class ClienteCreateView(CreateView):
    model = Cliente
    form_class = ClienteForm
    template_name = "clientes/cliente_form.html"

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(
            self.request,
            f"Cliente {self.object.codigo} registrado correctamente.",
        )
        return respuesta

    def get_success_url(self):
        return reverse("clientes:cliente_detail", args=[self.object.pk])

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo"] = "Nuevo cliente"
        return contexto


class ClienteUpdateView(UpdateView):
    model = Cliente
    form_class = ClienteForm
    template_name = "clientes/cliente_form.html"

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(
            self.request,
            f"Cliente {self.object.codigo} actualizado correctamente.",
        )
        return respuesta

    def get_success_url(self):
        return reverse("clientes:cliente_detail", args=[self.object.pk])

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["titulo"] = f"Editar cliente {self.object.codigo}"
        return contexto


class ClienteDetailView(DetailView):
    model = Cliente
    template_name = "clientes/cliente_detail.html"
    context_object_name = "cliente"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["mascotas"] = self.object.mascotas.all()
        contexto["consultas"] = (
            Consulta.objects.filter(mascota__cliente=self.object)
            .select_related("mascota")
            .order_by("-fecha_hora")[:5]
        )
        return contexto


class MascotaCreateView(CreateView):
    model = Mascota
    form_class = MascotaForm
    template_name = "clientes/mascota_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.cliente = get_object_or_404(Cliente, pk=kwargs["cliente_pk"])
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.cliente = self.cliente
        respuesta = super().form_valid(form)
        messages.success(
            self.request,
            f"Mascota {self.object.codigo} registrada para "
            f"{self.cliente.codigo}.",
        )
        return respuesta

    def get_success_url(self):
        return reverse("clientes:cliente_detail", args=[self.cliente.pk])

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["cliente"] = self.cliente
        return contexto


class MascotaUpdateView(UpdateView):
    model = Mascota
    form_class = MascotaForm
    template_name = "clientes/mascota_form.html"

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        messages.success(
            self.request,
            f"Mascota {self.object.codigo} actualizada correctamente.",
        )
        return respuesta

    def get_success_url(self):
        return reverse(
            "clientes:cliente_detail", args=[self.object.cliente_id]
        )

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["cliente"] = self.object.cliente
        return contexto


class ClienteDeleteView(DeleteView):
    model = Cliente
    template_name = "clientes/cliente_confirm_delete.html"
    context_object_name = "cliente"

    def get_success_url(self):
        return reverse("clientes:cliente_list")

    def form_valid(self, form):
        cliente = self.get_object()
        try:
            respuesta = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                f"No se puede eliminar el cliente {cliente.codigo}: tiene "
                "mascotas asociadas. Elimine primero las mascotas o "
                "desactívelo.",
            )
            return redirect("clientes:cliente_detail", pk=cliente.pk)

        messages.success(
            self.request,
            f"Cliente {cliente.codigo} eliminado correctamente.",
        )
        return respuesta


class MascotaDeleteView(DeleteView):
    model = Mascota
    template_name = "clientes/mascota_confirm_delete.html"
    context_object_name = "mascota"

    def get_success_url(self):
        return reverse(
            "clientes:cliente_detail", args=[self.object.cliente_id]
        )

    def form_valid(self, form):
        mascota = self.get_object()
        cliente_pk = mascota.cliente_id
        try:
            respuesta = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                f"No se puede eliminar la mascota {mascota.codigo}: tiene "
                "consultas registradas. Conserve el historial clínico y "
                "desactívela si es necesario.",
            )
            return redirect("clientes:cliente_detail", pk=cliente_pk)

        messages.success(
            self.request,
            f"Mascota {mascota.codigo} eliminada correctamente.",
        )
        return respuesta
