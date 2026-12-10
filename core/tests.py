from decimal import Decimal

from django.apps import apps
from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.urls import URLResolver, get_resolver, reverse
from django.utils import timezone

from clientes.models import Cliente, Mascota
from inventario.models import Producto
from medicina.services import registrar_consulta_con_tratamientos

from .services import indicadores_mis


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


class MISTests(TestCase):
    """Verifica los dos indicadores MIS y sus porcentajes."""

    def setUp(self):
        cliente = Cliente.objects.create(
            cedula="0102030414",
            nombres="Cliente MIS",
            telefono="0991010101",
        )
        self.mascota = Mascota.objects.create(
            cliente=cliente, nombre="Misi", especie="Gato"
        )
        self.producto_a = Producto.objects.create(
            nombre="Producto A",
            tipo="medicamento",
            existencia=Decimal("50.00"),
            costo=Decimal("1.00"),
        )
        self.producto_b = Producto.objects.create(
            nombre="Producto B",
            tipo="insumo",
            existencia=Decimal("50.00"),
            costo=Decimal("0.50"),
        )

        hoy = timezone.localdate()
        self.mes, self.anio = hoy.month, hoy.year

        consultas = [
            ("Medicina general", self.producto_a, Decimal("3.00")),
            ("Dermatología", self.producto_b, Decimal("1.00")),
            ("Medicina general", self.producto_a, Decimal("2.00")),
        ]
        for indice, (especialidad, producto, cantidad) in enumerate(consultas):
            registrar_consulta_con_tratamientos(
                mascota=self.mascota,
                especialidad=especialidad,
                diagnostico=f"Consulta MIS {indice}",
                tratamientos_data=[
                    {"producto_id": producto.pk, "cantidad": cantidad}
                ],
            )

    def test_consumo_de_productos(self):
        datos = indicadores_mis(mes=self.mes, anio=self.anio)

        self.assertEqual(datos["consumo"]["total"], Decimal("6.00"))

        filas = {fila["nombre"]: fila for fila in datos["consumo"]["filas"]}
        self.assertEqual(filas["Producto A"]["unidades"], Decimal("5.00"))
        self.assertEqual(filas["Producto A"]["porcentaje"], Decimal("83.33"))
        self.assertEqual(filas["Producto B"]["unidades"], Decimal("1.00"))
        self.assertEqual(filas["Producto B"]["porcentaje"], Decimal("16.67"))

    def test_consultas_por_especialidad(self):
        datos = indicadores_mis(mes=self.mes, anio=self.anio)

        self.assertEqual(datos["especialidades"]["total"], 3)

        filas = {
            fila["especialidad"]: fila
            for fila in datos["especialidades"]["filas"]
        }
        self.assertEqual(filas["Medicina general"]["consultas"], 2)
        self.assertEqual(
            filas["Medicina general"]["porcentaje"], Decimal("66.67")
        )
        self.assertEqual(filas["Dermatología"]["consultas"], 1)
        self.assertEqual(
            filas["Dermatología"]["porcentaje"], Decimal("33.33")
        )

    def test_solo_salidas_con_consulta_se_contabilizan(self):
        # Las entradas iniciales de los productos no deben sumar al consumo.
        datos = indicadores_mis(mes=self.mes, anio=self.anio)
        self.assertEqual(datos["consumo"]["total"], Decimal("6.00"))

    def test_pantalla_mis_responde(self):
        respuesta = self.client.get(reverse("mis"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "mis.html")
        self.assertContains(respuesta, "Consumo de productos")
        self.assertContains(respuesta, "Consultas por especialidad")
