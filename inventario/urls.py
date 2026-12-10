from django.urls import path

from . import views

app_name = "inventario"

urlpatterns = [
    path("", views.ProductoListView.as_view(), name="producto_list"),
    path(
        "nuevo/",
        views.ProductoCreateView.as_view(),
        name="producto_create",
    ),
    path(
        "<int:pk>/editar/",
        views.ProductoUpdateView.as_view(),
        name="producto_update",
    ),
    path(
        "entradas/",
        views.EntradaInventarioView.as_view(),
        name="entrada_create",
    ),
    path("kardex/", views.KardexView.as_view(), name="kardex"),
    path(
        "proveedores/",
        views.ProveedorListView.as_view(),
        name="proveedor_list",
    ),
    path(
        "proveedores/nuevo/",
        views.ProveedorCreateView.as_view(),
        name="proveedor_create",
    ),
    path(
        "proveedores/<int:pk>/editar/",
        views.ProveedorUpdateView.as_view(),
        name="proveedor_update",
    ),
    path(
        "proveedores/<int:pk>/eliminar/",
        views.ProveedorDeleteView.as_view(),
        name="proveedor_delete",
    ),
]
