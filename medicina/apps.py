from django.apps import AppConfig
class MedicinaConfig(AppConfig):
    default_auto_field = "django_mongodb_backend.fields.ObjectIdAutoField"
    name = "medicina"
    verbose_name = "Gestión médica"
