from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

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


class ClientesVistasTests(TestCase):
    def setUp(self):
        self.cliente = Cliente.objects.create(
            cedula="0102030415",
            nombres="Cliente Vistas",
            telefono="0991212121",
        )

    def test_pantallas_del_modulo_responden(self):
        urls = [
            reverse("clientes:cliente_list"),
            reverse("clientes:cliente_create"),
            reverse("clientes:cliente_detail", args=[self.cliente.pk]),
            reverse("clientes:cliente_update", args=[self.cliente.pk]),
            reverse("clientes:cliente_delete", args=[self.cliente.pk]),
            reverse("clientes:mascota_create", args=[self.cliente.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_formulario_crea_cliente(self):
        respuesta = self.client.post(
            reverse("clientes:cliente_create"),
            {
                "cedula": "0102030416",
                "nombres": "Nuevo Cliente",
                "telefono": "0991313131",
                "correo": "nuevo@example.com",
                "direccion": "Quito",
                "estado": "on",
            },
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(
            Cliente.objects.filter(cedula="0102030416").exists()
        )

    def test_formulario_crea_mascota_asociada(self):
        respuesta = self.client.post(
            reverse("clientes:mascota_create", args=[self.cliente.pk]),
            {
                "nombre": "Luna",
                "especie": "Perro",
                "raza": "Mestiza",
                "sexo": "H",
                "fecha_nacimiento": "",
                "peso": "12.50",
                "alergias": "",
                "condiciones_cronicas": "",
                "estado": "on",
            },
        )

        self.assertEqual(respuesta.status_code, 302)
        mascota = Mascota.objects.get(nombre="Luna")
        self.assertEqual(mascota.cliente, self.cliente)
        self.assertEqual(mascota.peso, 12.5)

    def test_no_se_elimina_cliente_con_mascotas(self):
        Mascota.objects.create(
            cliente=self.cliente, nombre="Firme", especie="Perro"
        )

        respuesta = self.client.post(
            reverse("clientes:cliente_delete", args=[self.cliente.pk])
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(Cliente.objects.filter(pk=self.cliente.pk).exists())

    def test_elimina_cliente_sin_mascotas(self):
        respuesta = self.client.post(
            reverse("clientes:cliente_delete", args=[self.cliente.pk])
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertFalse(Cliente.objects.filter(pk=self.cliente.pk).exists())

    def test_elimina_mascota_sin_consultas(self):
        mascota = Mascota.objects.create(
            cliente=self.cliente, nombre="Temporal", especie="Gato"
        )

        respuesta = self.client.post(
            reverse("clientes:mascota_delete", args=[mascota.pk])
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertFalse(Mascota.objects.filter(pk=mascota.pk).exists())
