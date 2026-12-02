from django.apps import AppConfig
class ClientesConfig(AppConfig):
    default_auto_field = "django_mongodb_backend.fields.ObjectIdAutoField"
    name = "clientes"
    verbose_name = "Clientes y mascotas"
