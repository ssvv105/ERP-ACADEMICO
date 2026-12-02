from django.shortcuts import render


def inicio(request):
    """Página de inicio del ERP (sin lógica de negocio)."""
    return render(request, "home.html")
