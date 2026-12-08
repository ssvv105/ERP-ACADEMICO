from datetime import timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from clientes.models import Cliente, Mascota
from medicina.models import Consulta

from .models import Movimiento, Producto, ProveedoresAlternativos


class ProductoTests(TestCase):
    def test_codigo_y_entrada_inicial(self):
        producto = Producto.objects.create(
            nombre="Amoxicilina",
            tipo="medicamento",
            existencia=Decimal("5.00"),
            costo=Decimal("1.00"),
        )

        self.assertEqual(producto.codigo, f"PRO-{producto.pk:03d}")

        movimiento = producto.movimientos.get()
        self.assertEqual(movimiento.tipo, "entrada")
        self.assertIsNone(movimiento.consulta)
        self.assertEqual(movimiento.cantidad, Decimal("5.00"))
        self.assertEqual(movimiento.codigo, f"MOV-{movimiento.pk:04d}")

    def test_sin_existencia_no_crea_movimiento_inicial(self):
        producto = Producto.objects.create(
            nombre="Gasas",
            tipo="insumo",
            existencia=Decimal("0.00"),
            costo=Decimal("0.10"),
        )

        self.assertFalse(producto.movimientos.exists())

    def test_vencimiento_usa_fecha_local(self):
        hoy = timezone.localdate()
        vencido = Producto(
            nombre="Vencido",
            tipo="medicamento",
            costo=Decimal("1.00"),
            fecha_caducidad=hoy - timedelta(days=1),
        )
        vence_hoy = Producto(
            nombre="Vence hoy",
            tipo="medicamento",
            costo=Decimal("1.00"),
            fecha_caducidad=hoy,
        )
        sin_fecha = Producto(
            nombre="Sin fecha",
            tipo="insumo",
            costo=Decimal("1.00"),
            fecha_caducidad=None,
        )

        self.assertTrue(vencido.esta_vencido)
        self.assertFalse(vence_hoy.esta_vencido)
        self.assertFalse(sin_fecha.esta_vencido)


class BorradoTests(TestCase):
    def test_producto_con_movimientos_esta_protegido(self):
        producto = Producto.objects.create(
            nombre="Con movimiento",
            tipo="medicamento",
            existencia=Decimal("3.00"),
            costo=Decimal("1.00"),
        )

        with self.assertRaises(ProtectedError):
            producto.delete()

    def test_proveedor_alternativo_se_elimina_en_cascada(self):
        producto = Producto.objects.create(
            nombre="Sin movimientos",
            tipo="insumo",
            existencia=Decimal("0.00"),
            costo=Decimal("0.10"),
        )
        ProveedoresAlternativos.objects.create(
            producto=producto,
            nombre="Proveedor Demo",
            precio_unitario=Decimal("0.09"),
            dias_entrega=1,
            pedido_minimo=10,
        )

        producto.delete()

        self.assertFalse(
            ProveedoresAlternativos.objects.filter(nombre="Proveedor Demo").exists()
        )


class MovimientoTests(TestCase):
    def _consulta(self):
        cliente = Cliente.objects.create(
            cedula="0102030408",
            nombres="Cliente Movimiento",
            telefono="0994444444",
        )
        mascota = Mascota.objects.create(
            cliente=cliente,
            nombre="Toby",
            especie="Perro",
        )
        return Consulta.objects.create(
            mascota=mascota,
            especialidad="Medicina general",
            diagnostico="Control",
        )

    def _producto(self, nombre="Producto Movimiento"):
        return Producto.objects.create(
            nombre=nombre,
            tipo="medicamento",
            existencia=Decimal("10.00"),
            costo=Decimal("1.00"),
        )

    def test_entrada_no_admite_consulta(self):
        producto = self._producto()
        consulta = self._consulta()

        with self.assertRaises(IntegrityError):
            Movimiento.objects.create(
                producto=producto,
                tipo="entrada",
                cantidad=Decimal("1.00"),
                consulta=consulta,
            )

    def test_salida_exige_consulta(self):
        producto = self._producto()

        with self.assertRaises(IntegrityError):
            Movimiento.objects.create(
                producto=producto,
                tipo="salida",
                cantidad=Decimal("1.00"),
            )

    def test_salida_con_consulta_es_valida(self):
        producto = self._producto()
        consulta = self._consulta()

        movimiento = Movimiento.objects.create(
            producto=producto,
            tipo="salida",
            cantidad=Decimal("1.00"),
            consulta=consulta,
        )

        self.assertEqual(movimiento.consulta, consulta)
        self.assertTrue(movimiento.codigo.startswith("MOV-"))


class ProveedoresAlternativosTests(TestCase):
    def test_dias_entrega_debe_ser_al_menos_uno(self):
        producto = Producto.objects.create(
            nombre="Producto Proveedor",
            tipo="insumo",
            existencia=Decimal("0.00"),
            costo=Decimal("0.10"),
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            ProveedoresAlternativos.objects.create(
                producto=producto,
                nombre="Proveedor inválido",
                precio_unitario=Decimal("1.00"),
                dias_entrega=0,
                pedido_minimo=1,
            )
