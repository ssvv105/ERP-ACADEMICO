from datetime import timedelta
from decimal import Decimal

from django.contrib.admin.sites import AdminSite
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from clientes.models import Cliente, Mascota
from inventario.admin import MovimientoAdmin
from inventario.models import Movimiento, Producto

from .admin import ConsultaAdmin, TratamientosConsultaAdmin
from .models import Consulta, TratamientosConsulta
from .services import (
    ReglaNegocioError,
    registrar_consulta,
    registrar_consulta_con_tratamientos,
)


class BaseMedicinaTests(TestCase):
    def setUp(self):
        self.cliente = Cliente.objects.create(
            cedula="0102030409",
            nombres="Cliente Medicina",
            telefono="0995555555",
        )
        self.mascota = Mascota.objects.create(
            cliente=self.cliente,
            nombre="Firulais",
            especie="Perro",
        )
        self.producto = Producto.objects.create(
            nombre="Medicamento TPS",
            tipo="medicamento",
            existencia=Decimal("10.00"),
            stock_minimo=Decimal("2.00"),
            fecha_caducidad=timezone.localdate() + timedelta(days=30),
            vida_util_dias=60,
            costo=Decimal("1.00"),
        )

    def _registrar(self, cantidad="2.00", producto=None):
        return registrar_consulta(
            mascota=self.mascota,
            especialidad="Medicina general",
            diagnostico="Tratamiento de prueba",
            tratamientos=[
                {
                    "producto": producto or self.producto,
                    "cantidad": Decimal(cantidad),
                }
            ],
        )


class TPSValidoTests(BaseMedicinaTests):
    def test_consulta_descuenta_stock_y_enlaza_movimiento(self):
        consulta = self._registrar()

        self.assertEqual(consulta.codigo, f"CON-{consulta.pk:04d}")

        movimiento = consulta.movimientos.get()
        self.assertEqual(movimiento.tipo, "salida")
        self.assertEqual(movimiento.cantidad, Decimal("2.00"))
        self.assertEqual(movimiento.codigo, f"MOV-{movimiento.pk:04d}")

        tratamiento = consulta.tratamientos.get()
        self.assertEqual(tratamiento.producto, self.producto)
        self.assertEqual(tratamiento.cantidad, Decimal("2.00"))
        self.assertEqual(tratamiento.movimiento, movimiento)

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("8.00"))


class TPSExcepcionTests(BaseMedicinaTests):
    def test_stock_insuficiente_revierte_todo(self):
        with self.assertRaises(ReglaNegocioError):
            self._registrar(cantidad="50.00")

        self.assertEqual(Consulta.objects.count(), 0)
        self.assertEqual(Movimiento.objects.filter(tipo="salida").count(), 0)

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("10.00"))

    def test_producto_vencido_revierte_todo(self):
        self.producto.fecha_caducidad = timezone.localdate() - timedelta(days=1)
        self.producto.save(update_fields=["fecha_caducidad"])

        with self.assertRaises(ReglaNegocioError):
            self._registrar()

        self.assertEqual(Consulta.objects.count(), 0)
        self.assertEqual(Movimiento.objects.filter(tipo="salida").count(), 0)

    def test_producto_inactivo_revierte_todo(self):
        self.producto.activo = False
        self.producto.save(update_fields=["activo"])

        with self.assertRaises(ReglaNegocioError):
            self._registrar()

        self.assertEqual(Consulta.objects.count(), 0)
        self.assertEqual(Movimiento.objects.filter(tipo="salida").count(), 0)


class ProteccionHistorialTests(BaseMedicinaTests):
    def test_no_se_puede_borrar_consulta_con_tratamientos(self):
        consulta = self._registrar()

        with self.assertRaises(ProtectedError):
            consulta.delete()

    def test_no_se_puede_borrar_movimiento_vinculado(self):
        consulta = self._registrar()
        movimiento = consulta.movimientos.get()

        with self.assertRaises(ProtectedError):
            movimiento.delete()


class RestriccionTratamientoTests(BaseMedicinaTests):
    def test_producto_unico_por_consulta(self):
        consulta = Consulta.objects.create(
            mascota=self.mascota,
            especialidad="Medicina general",
            diagnostico="Duplicado",
        )
        TratamientosConsulta.objects.create(
            consulta=consulta,
            producto=self.producto,
            cantidad=Decimal("1.00"),
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            TratamientosConsulta.objects.create(
                consulta=consulta,
                producto=self.producto,
                cantidad=Decimal("1.00"),
            )


class AdminBloqueadoTests(TestCase):
    def setUp(self):
        self.request = RequestFactory().get("/admin/")

    def test_consulta_solo_lectura(self):
        admin = ConsultaAdmin(Consulta, AdminSite())
        self.assertFalse(admin.has_add_permission(self.request))
        self.assertFalse(admin.has_change_permission(self.request))
        self.assertFalse(admin.has_delete_permission(self.request))

    def test_tratamientos_solo_lectura(self):
        admin = TratamientosConsultaAdmin(TratamientosConsulta, AdminSite())
        self.assertFalse(admin.has_add_permission(self.request))
        self.assertFalse(admin.has_change_permission(self.request))
        self.assertFalse(admin.has_delete_permission(self.request))

    def test_movimiento_solo_lectura(self):
        admin = MovimientoAdmin(Movimiento, AdminSite())
        self.assertFalse(admin.has_add_permission(self.request))
        self.assertFalse(admin.has_change_permission(self.request))
        self.assertFalse(admin.has_delete_permission(self.request))


class TPSConTratamientosDataTests(BaseMedicinaTests):
    def _registrar_data(self, cantidad="2.00", producto=None):
        return registrar_consulta_con_tratamientos(
            mascota=self.mascota,
            especialidad="Medicina general",
            diagnostico="Consulta con producto_id",
            tratamientos_data=[
                {
                    "producto_id": (producto or self.producto).pk,
                    "cantidad": Decimal(cantidad),
                }
            ],
            notas="Prueba del TPS",
        )

    def test_tps_valido_descuenta_stock_y_enlaza_movimiento(self):
        consulta = self._registrar_data()

        self.assertEqual(consulta.codigo, f"CON-{consulta.pk:04d}")

        movimiento = consulta.movimientos.get()
        self.assertEqual(movimiento.tipo, "salida")
        self.assertEqual(movimiento.cantidad, Decimal("2.00"))
        self.assertEqual(movimiento.codigo, f"MOV-{movimiento.pk:04d}")

        tratamiento = consulta.tratamientos.get()
        self.assertEqual(tratamiento.producto, self.producto)
        self.assertEqual(tratamiento.cantidad, Decimal("2.00"))
        self.assertEqual(tratamiento.movimiento, movimiento)

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("8.00"))

    def test_rollback_por_stock_insuficiente(self):
        with self.assertRaises(ValidationError):
            self._registrar_data(cantidad="50.00")

        self.assertEqual(Consulta.objects.count(), 0)
        self.assertEqual(Movimiento.objects.filter(tipo="salida").count(), 0)

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("10.00"))

    def test_rollback_por_producto_vencido(self):
        self.producto.fecha_caducidad = timezone.localdate() - timedelta(days=1)
        self.producto.save(update_fields=["fecha_caducidad"])

        with self.assertRaises(ValidationError):
            self._registrar_data()

        self.assertEqual(Consulta.objects.count(), 0)
        self.assertEqual(Movimiento.objects.filter(tipo="salida").count(), 0)

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("10.00"))

    def test_producto_que_vence_hoy_no_esta_vencido(self):
        self.producto.fecha_caducidad = timezone.localdate()
        self.producto.save(update_fields=["fecha_caducidad"])

        consulta = self._registrar_data()

        self.assertIsNotNone(consulta.pk)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("8.00"))

    def test_rollback_por_producto_inactivo(self):
        self.producto.activo = False
        self.producto.save(update_fields=["activo"])

        with self.assertRaises(ValidationError):
            self._registrar_data()

        self.assertEqual(Consulta.objects.count(), 0)


class MedicinaVistasTests(TestCase):
    def setUp(self):
        cliente = Cliente.objects.create(
            cedula="0102030413",
            nombres="Cliente Vistas Medicina",
            telefono="0999999999",
        )
        self.mascota = Mascota.objects.create(
            cliente=cliente, nombre="Nala", especie="Gato"
        )
        self.producto = Producto.objects.create(
            nombre="Producto vistas medicina",
            tipo="medicamento",
            existencia=Decimal("10.00"),
            fecha_caducidad=timezone.localdate() + timedelta(days=60),
            costo=Decimal("1.00"),
        )

    def _consulta(self):
        return registrar_consulta_con_tratamientos(
            mascota=self.mascota,
            especialidad="Medicina general",
            diagnostico="Consulta para vistas",
            tratamientos_data=[
                {"producto_id": self.producto.pk, "cantidad": Decimal("1.00")}
            ],
        )

    def test_pantallas_del_modulo_responden(self):
        consulta = self._consulta()
        urls = [
            reverse("medicina:consulta_list"),
            reverse("medicina:consulta_create"),
            reverse("medicina:consulta_detail", args=[consulta.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_formulario_registra_consulta_con_tratamientos(self):
        datos = {
            "mascota": self.mascota.pk,
            "especialidad": "Medicina general",
            "diagnostico": "Consulta desde formulario",
            "notas": "Registrada por la vista",
            "tratamientos-TOTAL_FORMS": "1",
            "tratamientos-INITIAL_FORMS": "0",
            "tratamientos-MIN_NUM_FORMS": "0",
            "tratamientos-MAX_NUM_FORMS": "1000",
            "tratamientos-0-producto": self.producto.pk,
            "tratamientos-0-cantidad": "2.00",
        }

        respuesta = self.client.post(
            reverse("medicina:consulta_create"), datos
        )

        self.assertEqual(respuesta.status_code, 302)
        consulta = Consulta.objects.get()
        self.assertEqual(consulta.especialidad, "Medicina general")

        movimiento = consulta.movimientos.get()
        self.assertEqual(movimiento.tipo, "salida")
        self.assertEqual(movimiento.cantidad, Decimal("2.00"))

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("8.00"))

    def test_formulario_sin_tratamientos_no_crea_consulta(self):
        datos = {
            "mascota": self.mascota.pk,
            "especialidad": "Medicina general",
            "diagnostico": "Sin tratamientos",
            "notas": "",
            "tratamientos-TOTAL_FORMS": "1",
            "tratamientos-INITIAL_FORMS": "0",
            "tratamientos-MIN_NUM_FORMS": "0",
            "tratamientos-MAX_NUM_FORMS": "1000",
            "tratamientos-0-producto": "",
            "tratamientos-0-cantidad": "",
        }

        respuesta = self.client.post(
            reverse("medicina:consulta_create"), datos
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Consulta.objects.count(), 0)
