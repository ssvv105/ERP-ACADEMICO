from django.apps import apps
from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.urls import URLResolver, get_resolver, reverse


class PaginaInicioTests(TestCase):
    """Verifica que la página de inicio esté disponible."""

    def test_inicio_responde_200(self):
        respuesta = self.client.get(reverse('inicio'))
        self.assertEqual(respuesta.status_code, 200)

    def test_inicio_usa_plantilla_home(self):
        respuesta = self.client.get(reverse('inicio'))
        self.assertTemplateUsed(respuesta, 'base.html')
        self.assertTemplateUsed(respuesta, 'home.html')


class AplicacionesRegistradasTests(SimpleTestCase):
    """Verifica que las aplicaciones del proyecto estén instaladas."""

    def test_aplicaciones_del_negocio_registradas(self):
        nombres = {config.name for config in apps.get_app_configs()}
        esperadas = {'core', 'clientes', 'inventario', 'medicina'}
        self.assertTrue(esperadas.issubset(nombres), f'Faltan apps: {esperadas - nombres}')

    def test_urlconfs_de_aplicaciones_incluidos(self):
        incluidos = set()
        for patron in get_resolver().url_patterns:
            if isinstance(patron, URLResolver):
                nombre = patron.urlconf_name
                incluidos.add(nombre if isinstance(nombre, str) else getattr(nombre, '__name__', ''))
        for modulo in ('clientes.urls', 'inventario.urls', 'medicina.urls'):
            self.assertIn(modulo, incluidos)


class ConfiguracionRegionalTests(SimpleTestCase):
    """Verifica la configuración regional acordada."""

    def test_idioma_espanol_ecuador(self):
        self.assertEqual(settings.LANGUAGE_CODE, 'es-ec')

    def test_zona_horaria_guayaquil(self):
        self.assertEqual(settings.TIME_ZONE, 'America/Guayaquil')
