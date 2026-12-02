from django.contrib import admin
from django.urls import include, path

from core.views import inicio

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', inicio, name='inicio'),
    path('clientes/', include('clientes.urls')),
    path('inventario/', include('inventario.urls')),
    path('medicina/', include('medicina.urls')),
]
