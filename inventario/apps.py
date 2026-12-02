from django.apps import AppConfig
class InventarioConfig(AppConfig):
    default_auto_field = "django_mongodb_backend.fields.ObjectIdAutoField"
    name = "inventario"
    verbose_name = "Inventario"
