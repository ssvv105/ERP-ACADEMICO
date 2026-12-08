from django.urls import path

from . import views

app_name = "medicina"

urlpatterns = [
    path("", views.ConsultaListView.as_view(), name="consulta_list"),
    path("nueva/", views.consulta_create, name="consulta_create"),
    path(
        "<int:pk>/",
        views.ConsultaDetailView.as_view(),
        name="consulta_detail",
    ),
]
