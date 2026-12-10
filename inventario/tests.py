from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from clientes.models import Cliente, Mascota
from medicina.models import Consulta
from medicina.services import registrar_consulta_con_tratamientos

from .models import Movimiento, Producto, ProveedoresAlternativos
from .services import (
    comparar_proveedores,
    registrar_entrada_inventario,
    registrar_movimiento_inverso,
)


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


class EntradaInventarioTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="bodega", password="demo12345"
        )
        self.producto = Producto.objects.create(
            nombre="Producto entrada",
            tipo="medicamento",
            existencia=Decimal("5.00"),
            costo=Decimal("1.00"),
        )

    def test_entrada_registra_movimiento_y_actualiza_stock(self):
        movimiento = registrar_entrada_inventario(
            self.producto,
            Decimal("3.50"),
            observacion="Compra de reposición",
            usuario=self.usuario,
        )

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("8.50"))
        self.assertEqual(movimiento.tipo, "entrada")
        self.assertIsNone(movimiento.consulta)
        self.assertEqual(movimiento.cantidad, Decimal("3.50"))
        self.assertEqual(movimiento.registrado_por, self.usuario)
        self.assertEqual(movimiento.observacion, "Compra de reposición")
        self.assertEqual(movimiento.codigo, f"MOV-{movimiento.pk:04d}")

        # Entrada inicial + entrada registrada.
        self.assertEqual(self.producto.movimientos.count(), 2)

    def test_cantidad_no_positiva_no_registra_movimiento(self):
        with self.assertRaises(ValidationError):
            registrar_entrada_inventario(self.producto, Decimal("0.00"))

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("5.00"))
        self.assertEqual(self.producto.movimientos.count(), 1)

    def test_producto_inactivo_no_admite_entrada(self):
        self.producto.activo = False
        self.producto.save(update_fields=["activo"])

        with self.assertRaises(ValidationError):
            registrar_entrada_inventario(self.producto, Decimal("1.00"))

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("5.00"))


class MovimientoInversoTests(TestCase):
    def setUp(self):
        cliente = Cliente.objects.create(
            cedula="0102030411",
            nombres="Cliente Reverso",
            telefono="0997777777",
        )
        self.mascota = Mascota.objects.create(
            cliente=cliente, nombre="Rex", especie="Perro"
        )
        self.producto = Producto.objects.create(
            nombre="Producto reverso",
            tipo="medicamento",
            existencia=Decimal("10.00"),
            costo=Decimal("1.00"),
        )
        self.consulta = registrar_consulta_con_tratamientos(
            mascota=self.mascota,
            especialidad="Medicina general",
            diagnostico="Consulta para reverso",
            tratamientos_data=[
                {"producto_id": self.producto.pk, "cantidad": Decimal("2.00")}
            ],
        )
        self.salida = self.consulta.movimientos.get()

    def test_reverso_restaura_stock_sin_borrar_movimientos(self):
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("8.00"))

        inverso = registrar_movimiento_inverso(
            self.salida, observacion="Corrección de salida"
        )

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.existencia, Decimal("10.00"))
        self.assertEqual(inverso.tipo, "entrada")
        self.assertIsNone(inverso.consulta)
        self.assertEqual(inverso.cantidad, self.salida.cantidad)
        self.assertEqual(inverso.observacion, "Corrección de salida")

        # El movimiento original sigue existiendo: no se edita ni se borra.
        self.assertTrue(Movimiento.objects.filter(pk=self.salida.pk).exists())
        self.assertEqual(
            Movimiento.objects.filter(
                producto=self.producto, tipo="salida"
            ).count(),
            1,
        )

    def test_no_se_puede_revertir_una_entrada(self):
        entrada = Movimiento.objects.filter(
            producto=self.producto, tipo="entrada"
        ).first()

        with self.assertRaises(ValidationError):
            registrar_movimiento_inverso(entrada)


class DSSTests(TestCase):
    def setUp(self):
        self.producto = Producto.objects.create(
            nombre="DSS Medicamento",
            tipo="medicamento",
            existencia=Decimal("20.00"),
            stock_minimo=Decimal("5.00"),
            fecha_caducidad=timezone.localdate() + timedelta(days=180),
            vida_util_dias=120,
            costo=Decimal("1.00"),
        )
        self.proveedor_a = ProveedoresAlternativos.objects.create(
            producto=self.producto,
            nombre="Proveedor A",
            precio_unitario=Decimal("1.00"),
            dias_entrega=2,
            pedido_minimo=10,
        )
        self.proveedor_b = ProveedoresAlternativos.objects.create(
            producto=self.producto,
            nombre="Proveedor B",
            precio_unitario=Decimal("0.90"),
            dias_entrega=8,
            pedido_minimo=5,
        )

        cliente = Cliente.objects.create(
            cedula="0102030412",
            nombres="Cliente DSS",
            telefono="0998888888",
        )
        mascota = Mascota.objects.create(
            cliente=cliente, nombre="Kira", especie="Perro"
        )
        registrar_consulta_con_tratamientos(
            mascota=mascota,
            especialidad="Medicina general",
            diagnostico="Consumo para DSS",
            tratamientos_data=[
                {"producto_id": self.producto.pk, "cantidad": Decimal("10.00")}
            ],
        )

        hoy = timezone.localdate()
        self.mes, self.anio = hoy.month, hoy.year
        self.producto.refresh_from_db()

    def test_comparacion_aplica_supuesto_de_30_por_ciento(self):
        resultado = comparar_proveedores(
            self.producto, mes=self.mes, anio=self.anio
        )

        self.assertEqual(resultado["demanda_base"], Decimal("10.00"))
        self.assertEqual(resultado["demanda_30"], Decimal("13.00"))
        self.assertEqual(resultado["faltante"], Decimal("3.00"))

        filas = {fila["nombre"]: fila for fila in resultado["filas"]}
        self.assertEqual(filas["Proveedor A"]["unidades_30"], Decimal("10.00"))
        self.assertEqual(filas["Proveedor A"]["costo_30"], Decimal("10.00"))
        self.assertEqual(filas["Proveedor B"]["unidades_30"], Decimal("5.00"))
        self.assertEqual(filas["Proveedor B"]["costo_30"], Decimal("4.50"))

        self.assertEqual(resultado["recomendado"]["nombre"], "Proveedor B")
        self.assertIn("Proveedor B", resultado["justificacion"])

    def test_vida_util_no_disponible_sin_inventar_datos(self):
        self.producto.vida_util_dias = None
        self.producto.save(update_fields=["vida_util_dias"])

        resultado = comparar_proveedores(
            self.producto, mes=self.mes, anio=self.anio
        )

        for fila in resultado["filas"]:
            self.assertEqual(
                fila["restriccion_vida_util"], "Restricción no disponible"
            )
            self.assertIsNone(fila["cumple_vida_util"])

    def test_fecha_caducidad_no_disponible_sin_inventar_datos(self):
        self.producto.fecha_caducidad = None
        self.producto.save(update_fields=["fecha_caducidad"])

        resultado = comparar_proveedores(
            self.producto, mes=self.mes, anio=self.anio
        )

        for fila in resultado["filas"]:
            self.assertEqual(
                fila["restriccion_vida_util"], "Restricción no disponible"
            )

    def test_sin_consumo_usa_stock_minimo_como_referencia(self):
        producto = Producto.objects.create(
            nombre="Sin consumo",
            tipo="insumo",
            existencia=Decimal("0.00"),
            stock_minimo=Decimal("5.00"),
            costo=Decimal("0.50"),
        )
        ProveedoresAlternativos.objects.create(
            producto=producto,
            nombre="Proveedor único",
            precio_unitario=Decimal("0.50"),
            dias_entrega=2,
            pedido_minimo=1,
        )

        resultado = comparar_proveedores(
            producto, mes=self.mes, anio=self.anio
        )

        self.assertEqual(resultado["demanda_base"], Decimal("5.00"))
        self.assertEqual(resultado["demanda_30"], Decimal("6.50"))
        self.assertIn("stock mínimo", resultado["origen_demanda"])


class InventarioVistasTests(TestCase):
    def setUp(self):
        self.producto = Producto.objects.create(
            nombre="Producto vista",
            tipo="insumo",
            existencia=Decimal("1.00"),
            costo=Decimal("0.10"),
        )

    def test_pantallas_del_modulo_responden(self):
        urls = [
            reverse("inventario:producto_list"),
            reverse("inventario:producto_create"),
            reverse("inventario:producto_update", args=[self.producto.pk]),
            reverse("inventario:entrada_create"),
            reverse("inventario:kardex"),
            reverse("inventario:proveedor_list"),
            reverse("inventario:proveedor_create"),
            reverse("dss"),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_dss_muestra_restriccion_no_disponible(self):
        ProveedoresAlternativos.objects.create(
            producto=self.producto,
            nombre="Proveedor sin datos de vida útil",
            precio_unitario=Decimal("0.10"),
            dias_entrega=1,
            pedido_minimo=1,
        )

        respuesta = self.client.get(reverse("dss"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Restricción no disponible")
