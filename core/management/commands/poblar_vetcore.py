from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from clientes.models import Cliente, Mascota
from inventario.models import Producto, ProveedoresAlternativos
from medicina.models import Consulta
from medicina.services import registrar_consulta_con_tratamientos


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
                "fecha_nacimiento": hoy - timedelta(days=3 * 365),
                "alergias": "Ninguna conocida",
            },
        )
        mascota_michi, _ = Mascota.objects.get_or_create(
            cliente=cliente_carlos,
            nombre="Michi",
            defaults={
                "especie": "Gato",
                "raza": "Criollo",
                "sexo": "M",
                "peso": Decimal("4.20"),
                "fecha_nacimiento": hoy - timedelta(days=2 * 365),
            },
        )

        # Completa la fecha de nacimiento en bases creadas antes de este dato.
        for mascota, dias in ((mascota_luna, 3 * 365), (mascota_michi, 2 * 365)):
            if mascota.fecha_nacimiento is None:
                mascota.fecha_nacimiento = hoy - timedelta(days=dias)
                mascota.save(update_fields=["fecha_nacimiento"])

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
                "nombre": "Meloxicam 2 mg (demo DSS)",
                "tipo": "medicamento",
                "existencia": Decimal("12.00"),
                "stock_minimo": Decimal("4.00"),
                "fecha_caducidad": hoy + timedelta(days=120),
                "vida_util_dias": 90,
                "costo": Decimal("0.80"),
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
            (
                "Solución fisiológica 500 ml",
                "Distribuidora Insumos Sur",
                {
                    "precio_unitario": Decimal("0.17"),
                    "dias_entrega": 6,
                    "pedido_minimo": 24,
                },
            ),
            (
                "Meloxicam 2 mg (demo DSS)",
                "Distribuidora VetSalud",
                {
                    "precio_unitario": Decimal("0.75"),
                    "dias_entrega": 2,
                    "pedido_minimo": 10,
                },
            ),
            (
                "Meloxicam 2 mg (demo DSS)",
                "Farmacéutica Andina",
                {
                    "precio_unitario": Decimal("0.70"),
                    "dias_entrega": 7,
                    "pedido_minimo": 6,
                },
            ),
        ]

        for nombre_producto, nombre_proveedor, valores in proveedores:
            ProveedoresAlternativos.objects.update_or_create(
                producto=productos[nombre_producto],
                nombre=nombre_proveedor,
                defaults={**valores, "activo": True},
            )

        consultas_demo = [
            {
                "mascota": mascota_luna,
                "especialidad": "Medicina general",
                "diagnostico": "Consulta de demostración",
                "notas": "Consulta válida creada por el comando poblar_vetcore.",
                "tratamientos": [("Amoxicilina 250 mg", Decimal("2.00"))],
            },
            {
                "mascota": mascota_michi,
                "especialidad": "Dermatología",
                "diagnostico": "Dermatitis alérgica de demostración",
                "notas": "Caso de demostración para el indicador por especialidad.",
                "tratamientos": [("Amoxicilina 250 mg", Decimal("1.00"))],
            },
            {
                "mascota": mascota_luna,
                "especialidad": "Traumatología",
                "diagnostico": "Control traumatológico de demostración",
                "notas": "Caso de demostración con un insumo sin caducidad.",
                "tratamientos": [
                    ("Solución fisiológica 500 ml", Decimal("2.00"))
                ],
            },
            {
                "mascota": mascota_luna,
                "especialidad": "Traumatología",
                "diagnostico": "Control de dolor de demostración",
                "notas": "Caso de demostración para el DSS de reposición.",
                "tratamientos": [
                    ("Meloxicam 2 mg (demo DSS)", Decimal("8.00"))
                ],
            },
        ]

        creadas = []
        for datos in consultas_demo:
            existente = Consulta.objects.filter(
                mascota=datos["mascota"],
                diagnostico=datos["diagnostico"],
            ).first()
            if existente is not None:
                creadas.append(existente)
                continue

            consulta = registrar_consulta_con_tratamientos(
                mascota=datos["mascota"],
                especialidad=datos["especialidad"],
                diagnostico=datos["diagnostico"],
                tratamientos_data=[
                    {
                        "producto_id": productos[nombre].pk,
                        "cantidad": cantidad,
                    }
                    for nombre, cantidad in datos["tratamientos"]
                ],
                notas=datos["notas"],
            )
            creadas.append(consulta)

        self.stdout.write(self.style.SUCCESS("Datos de demostración cargados."))
        for consulta in creadas:
            self.stdout.write(
                f"Consulta {consulta.codigo} - {consulta.especialidad} - "
                f"{consulta.mascota.nombre}"
            )
        self.stdout.write(
            "Caso de excepción listo: use 'Ibuprofeno veterinario (vencido)' "
            "o 'Producto sin stock (demo excepción)' en una nueva consulta."
        )
