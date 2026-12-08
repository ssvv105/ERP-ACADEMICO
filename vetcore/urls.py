from django.contrib import admin
from django.urls import include, path

from core.views import inicio, mis
from inventario.views import dss

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', inicio, name='inicio'),
    path('mis/', mis, name='mis'),
    path('dss/', dss, name='dss'),
    path('clientes/', include('clientes.urls')),
    path('inventario/', include('inventario.urls')),
    path('medicina/', include('medicina.urls')),
]
