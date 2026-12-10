from django.urls import path

from . import views

app_name = "clientes"

urlpatterns = [
    path("", views.ClienteListView.as_view(), name="cliente_list"),
    path("nuevo/", views.ClienteCreateView.as_view(), name="cliente_create"),
    path("<int:pk>/", views.ClienteDetailView.as_view(), name="cliente_detail"),
    path(
        "<int:pk>/editar/",
        views.ClienteUpdateView.as_view(),
        name="cliente_update",
    ),
    path(
        "<int:pk>/eliminar/",
        views.ClienteDeleteView.as_view(),
        name="cliente_delete",
    ),
    path(
        "<int:cliente_pk>/mascotas/nueva/",
        views.MascotaCreateView.as_view(),
        name="mascota_create",
    ),
    path(
        "mascotas/<int:pk>/editar/",
        views.MascotaUpdateView.as_view(),
        name="mascota_update",
    ),
    path(
        "mascotas/<int:pk>/eliminar/",
        views.MascotaDeleteView.as_view(),
        name="mascota_delete",
    ),
]
