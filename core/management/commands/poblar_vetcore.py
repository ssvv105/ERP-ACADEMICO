from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from clientes.models import Cliente, Mascota
from inventario.models import Producto, ProveedoresAlternativos
from medicina.models import Consulta
from medicina.services import registrar_consulta


class Command(BaseCommand):
    help = "Carga datos de demostración idempotentes para VetCore ERP."

    @transaction.atomic
    def handle(self, *args, **options):
        hoy = timezone.localdate()

        cliente_maria, _ = Cliente.objects.get_or_create(
            cedula="1712345678",
            defaults={
                "nombres": "María Fernanda López",
                "telefono": "0991234567",
                "correo": "maria.lopez@example.com",
                "direccion": "Quito, Ecuador",
            },
        )
        cliente_carlos, _ = Cliente.objects.get_or_create(
            cedula="1798765432",
            defaults={
                "nombres": "Carlos Andrés Pérez",
                "telefono": "0987654321",
                "correo": "carlos.perez@example.com",
                "direccion": "Quito, Ecuador",
            },
        )

        mascota_luna, _ = Mascota.objects.get_or_create(
            cliente=cliente_maria,
            nombre="Luna",
            defaults={
                "especie": "Perro",
                "raza": "Mestiza",
                "sexo": "H",
                "peso": Decimal("12.50"),
                "alergias": "Ninguna conocida",
            },
        )
        Mascota.objects.get_or_create(
            cliente=cliente_carlos,
            nombre="Michi",
            defaults={
                "especie": "Gato",
                "raza": "Criollo",
                "sexo": "M",
                "peso": Decimal("4.20"),
            },
        )

        datos_productos = [
            {
                "nombre": "Amoxicilina 250 mg",
                "tipo": "medicamento",
                "existencia": Decimal("20.00"),
                "stock_minimo": Decimal("5.00"),
                "fecha_caducidad": hoy + timedelta(days=180),
                "vida_util_dias": 365,
                "costo": Decimal("0.75"),
            },
            {
                "nombre": "Vacuna antirrábica",
                "tipo": "vacuna",
                "existencia": Decimal("10.00"),
                "stock_minimo": Decimal("3.00"),
                "fecha_caducidad": hoy + timedelta(days=90),
                "vida_util_dias": 180,
                "costo": Decimal("4.50"),
            },
            {
                "nombre": "Ibuprofeno veterinario (vencido)",
                "tipo": "medicamento",
                "existencia": Decimal("8.00"),
                "stock_minimo": Decimal("2.00"),
                "fecha_caducidad": hoy - timedelta(days=30),
                "vida_util_dias": 30,
                "costo": Decimal("0.50"),
            },
            {
                "nombre": "Solución fisiológica 500 ml",
                "tipo": "insumo",
                "existencia": Decimal("15.00"),
                "stock_minimo": Decimal("5.00"),
                "fecha_caducidad": None,
                "vida_util_dias": None,
                "costo": Decimal("0.20"),
            },
            {
                "nombre": "Producto sin stock (demo excepción)",
                "tipo": "insumo",
                "existencia": Decimal("0.00"),
                "stock_minimo": Decimal("1.00"),
                "fecha_caducidad": None,
                "vida_util_dias": None,
                "costo": Decimal("0.10"),
            },
            {
                "nombre": "Producto inactivo (demo excepción)",
                "tipo": "insumo",
                "existencia": Decimal("5.00"),
                "stock_minimo": Decimal("0.00"),
                "fecha_caducidad": None,
                "vida_util_dias": None,
                "costo": Decimal("0.10"),
                "activo": False,
            },
        ]

        productos = {}
        for datos in datos_productos:
            producto = Producto.objects.filter(nombre=datos["nombre"]).first()
            if producto is None:
                producto = Producto.objects.create(**datos)
            productos[datos["nombre"]] = producto

        proveedores = [
            (
                "Amoxicilina 250 mg",
                "Distribuidora VetSalud",
                {
                    "precio_unitario": Decimal("0.70"),
                    "dias_entrega": 3,
                    "pedido_minimo": 10,
                },
            ),
            (
                "Amoxicilina 250 mg",
                "Farmacéutica Andina",
                {
                    "precio_unitario": Decimal("0.68"),
                    "dias_entrega": 5,
                    "pedido_minimo": 20,
                },
            ),
            (
                "Vacuna antirrábica",
                "Biológicos del Ecuador",
                {
                    "precio_unitario": Decimal("4.20"),
                    "dias_entrega": 2,
                    "pedido_minimo": 5,
                },
            ),
            (
                "Solución fisiológica 500 ml",
                "Insumos Veterinarios Quito",
                {
                    "precio_unitario": Decimal("0.18"),
                    "dias_entrega": 1,
                    "pedido_minimo": 12,
                },
            ),
        ]

        for nombre_producto, nombre_proveedor, valores in proveedores:
            ProveedoresAlternativos.objects.update_or_create(
                producto=productos[nombre_producto],
                nombre=nombre_proveedor,
                defaults={**valores, "activo": True},
            )

        consulta_demo = Consulta.objects.filter(
            mascota=mascota_luna,
            diagnostico="Consulta de demostración",
        ).first()

        if consulta_demo is None:
            consulta_demo = registrar_consulta(
                mascota=mascota_luna,
                especialidad="Medicina general",
                diagnostico="Consulta de demostración",
                tratamientos=[
                    {
                        "producto": productos["Amoxicilina 250 mg"],
                        "cantidad": Decimal("2.00"),
                    }
                ],
                notas="Consulta válida creada por el comando poblar_vetcore.",
            )

        self.stdout.write(self.style.SUCCESS("Datos de demostración cargados."))
        self.stdout.write(f"Consulta válida: {consulta_demo.codigo}")
        self.stdout.write(
            "Caso de excepción listo: use 'Ibuprofeno veterinario (vencido)' "
            "o 'Producto sin stock (demo excepción)' en una nueva consulta."
        )
