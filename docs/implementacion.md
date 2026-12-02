# Implementación técnica inicial — VetCore ERP

**Rama:** `feat/implementacion-django-base`  
**Responsable de la adaptación:** Santiago Vásconez  
**Tecnologías actuales:** Python, Django 6.1 y SQLite.

## 1. Arquitectura inicial

El proyecto utiliza Django con tres aplicaciones:

- `clientes`: propietarios y mascotas.
- `inventario`: productos, proveedores alternativos y movimientos.
- `medicina`: consultas y tratamientos.

La base de datos inicial es SQLite. El archivo local `db.sqlite3` se crea al ejecutar las migraciones; no se necesita instalar ni configurar un servidor de base de datos.

## 2. Modelo relacional

Se mantienen las cinco entidades principales acordadas:

- `Clientes`
- `Mascotas`
- `Consultas`
- `Productos`
- `Movimientos`

Para representar relaciones y detalles en una base relacional se añaden dos tablas auxiliares:

- `TratamientosConsulta`: vincula una consulta con cada producto utilizado y con el movimiento de salida generado.
- `ProveedoresAlternativos`: registra las alternativas de proveedor de cada producto para el análisis DSS.

Las relaciones se implementan con claves foráneas de Django. La trazabilidad del TPS queda representada por la relación entre `Movimiento.consulta` y `TratamientoConsulta.movimiento`.

## 3. Reglas del TPS

La función `medicina.services.registrar_consulta`:

1. Comprueba que la mascota exista y esté activa.
2. Exige un diagnóstico.
3. Valida que cada tratamiento tenga un producto y una cantidad mayor que cero.
4. Comprueba que el producto exista, esté activo, no esté caducado y tenga stock suficiente.
5. Registra la consulta, descuenta las existencias, crea el movimiento de salida y guarda el detalle del tratamiento.

Toda la operación utiliza `django.db.transaction.atomic`. Si una regla falla, la transacción se revierte y no quedan registros parciales ni descuentos de stock.

La entrada de inventario se realiza mediante `inventario.services.registrar_entrada`, que actualiza la existencia y registra el movimiento dentro de una transacción.

## 4. Preparación local (Windows PowerShell)

1. Crear el entorno virtual:

   ```powershell
   python -m venv .venv
   ```

2. Activarlo:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

3. Instalar dependencias:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Crear la configuración local:

   ```powershell
   Copy-Item .env.example .env
   ```

5. Generar y aplicar las migraciones:

   ```powershell
   python manage.py makemigrations clientes inventario medicina
   python manage.py migrate
   ```

6. Crear el usuario administrador:

   ```powershell
   python manage.py createsuperuser
   ```

7. Iniciar el servidor:

   ```powershell
   python manage.py runserver
   ```

8. Abrir `http://127.0.0.1:8000/admin/`.

## 5. Ejemplo de uso del TPS

Los identificadores deben corresponder a registros existentes en la base local.

```python
from medicina.services import registrar_consulta

consulta = registrar_consulta(
    id_mascota="MAS-XXXXXXXX",
    veterinario="Dra. Ana Pérez",
    especialidad="Medicina general",
    diagnostico="Infección leve",
    tratamientos=[
        {
            "idProducto": "PRO-XXXXXXXX",
            "cantidad": "2",
            "indicaciones": "Administrar según prescripción",
        }
    ],
)

print(consulta.idConsulta)
```

## 6. Validación y pendientes

Antes de integrar esta base con las ramas de los módulos, ejecutar:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
```

La adaptación a SQLite es la base de trabajo inicial. La migración a MongoDB se evaluará después de completar y probar el flujo integrado, considerando el tiempo disponible y el puntaje de persistencia de la rúbrica.

Pendiente para siguientes incrementos:

- Pruebas automatizadas del caso válido y de las excepciones del TPS.
- Formularios y vistas para los módulos.
- Reportes MIS y comparador DSS.
- Datos de demostración.
- Evaluar la migración a MongoDB.
