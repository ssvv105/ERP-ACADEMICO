# Implementación técnica inicial — VetCore ERP

**Rama:** `feat/implementacion-django-base`  
**Responsable:** Santiago Vásconez  
**Tecnologías:** Django 6.1, Django MongoDB Backend 6.1 y MongoDB Atlas.

## Incluido

- Proyecto Django y configuración por variables de entorno.
- Aplicaciones `clientes`, `inventario` y `medicina`.
- Cinco colecciones de negocio: `Clientes`, `Mascotas`, `Consultas`, `Productos` y `Movimientos`.
- Tratamientos embebidos en consultas y proveedores alternativos embebidos en productos.
- Administración Django para gestionar registros.
- Servicio de entradas de inventario.
- Servicio TPS `registrar_consulta`: valida mascota, diagnóstico, producto activo, caducidad y stock; registra consulta, movimiento de salida y descuento de existencia dentro de una transacción MongoDB.
- Endpoint de salud en `/`.

## Preparación local (Windows PowerShell)

1. Crear y activar el entorno:

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Instalar dependencias:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. Crear configuración local:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Editar `.env` con URI de Atlas, nombre de base de datos y clave secreta. No subir `.env` a GitHub.

5. Generar y ejecutar migraciones:

   ```powershell
   python manage.py makemigrations clientes inventario medicina
   python manage.py makemigrations admin auth contenttypes
   python manage.py migrate
   ```

6. Crear administrador y arrancar:

   ```powershell
   python manage.py createsuperuser
   python manage.py runserver
   ```

7. Abrir `http://127.0.0.1:8000/admin/`. La ruta raíz devuelve el estado de salud de la aplicación.

## Ejemplo del TPS

```python
from medicina.services import registrar_consulta

consulta = registrar_consulta(
    id_mascota="MAS-XXXXXXXX",
    veterinario="Dra. Ana Pérez",
    especialidad="Medicina general",
    diagnostico="Infección leve",
    tratamientos=[{
        "idProducto": "PRO-XXXXXXXX",
        "cantidad": "2",
        "indicaciones": "Administrar según prescripción",
    }],
)
print(consulta.idConsulta)
```

El clúster debe admitir transacciones (por ejemplo, MongoDB Atlas). Django MongoDB Backend requiere su propio `django_mongodb_backend.transaction.atomic`; `django.db.transaction.atomic` no implementa transacciones para este backend.

## Pendiente para siguientes incrementos

- Formularios y pantallas Bootstrap para los tres módulos.
- Vistas protegidas por autenticación y permisos.
- Reportes MIS (consumo, cobertura, consultas por especialidad y por día).
- Comparador DSS con escenario de demanda +30 %, proveedores, plazos, presupuesto y caducidad.
- Pruebas de integración con una base MongoDB de pruebas.
- Datos de demostración.

## Documentación técnica

- [Inicio rápido](https://www.mongodb.com/docs/languages/python/django-mongodb/current/get-started/)
- [Configuración](https://django-mongodb-backend.readthedocs.io/en/latest/intro/configure/)
- [Modelos embebidos](https://django-mongodb-backend.readthedocs.io/en/latest/topics/embedded-models/)
- [Transacciones](https://django-mongodb-backend.readthedocs.io/en/latest/topics/transactions/)
