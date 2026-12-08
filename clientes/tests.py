from django.db.models.deletion import ProtectedError
from django.test import TestCase

from .models import Cliente, Mascota


class CodigoDesdePkTests(TestCase):
    def test_codigo_cliente_usa_pk(self):
        cliente = Cliente.objects.create(
            cedula="0102030405",
            nombres="Ana Torres",
            telefono="0991111111",
        )
        self.assertEqual(cliente.codigo, f"CLI-{cliente.pk:03d}")

    def test_codigo_mascota_usa_pk(self):
        cliente = Cliente.objects.create(
            cedula="0102030406",
            nombres="Luis Mora",
            telefono="0992222222",
        )
        mascota = Mascota.objects.create(
            cliente=cliente,
            nombre="Rocky",
            especie="Perro",
        )
        self.assertEqual(mascota.codigo, f"MAS-{mascota.pk:03d}")


class ProteccionBorradoTests(TestCase):
    def test_no_se_puede_borrar_cliente_con_mascotas(self):
        cliente = Cliente.objects.create(
            cedula="0102030407",
            nombres="Marta Ruiz",
            telefono="0993333333",
        )
        Mascota.objects.create(
            cliente=cliente,
            nombre="Nina",
            especie="Gato",
        )

        with self.assertRaises(ProtectedError):
            cliente.delete()
