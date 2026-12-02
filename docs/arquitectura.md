# Arquitectura del proyecto — VetCore ERP

Documento de referencia de la estructura técnica. Describe el estado **actual**
(fase de preparación) y el objetivo inmediato.

## Estado de la entrega

| Elemento | Estado |
| :--- | :--- |
| Proyecto Django 6.1 sobre SQLite | Listo |
| Aplicaciones `core`, `clientes`, `inventario`, `medicina` | Creadas y registradas |
| Página de inicio con Bootstrap 5.3 | Funcional (sin datos) |
| Rutas por aplicación | Creadas, sin vistas todavía |
| Modelos de negocio | Pendientes (siguiente fase) |
| TPS, MIS y DSS | Pendientes |

## Estructura de carpetas

```text
ERP_Academico_SI/
├── manage.py
├── requirements.txt
├── vetcore/                 # Configuración del proyecto
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── core/                    # App común: inicio y elementos compartidos
│   ├── views.py             # Vista `inicio`
│   ├── tests.py             # Pruebas de humo y configuración
│   └── migrations/
├── clientes/                # Clientes y mascotas
│   ├── urls.py
│   ├── models.py            # (pendiente)
│   └── migrations/
├── inventario/              # Productos, movimientos y proveedores
│   ├── urls.py
│   ├── models.py            # (pendiente)
│   └── migrations/
├── medicina/                # Consultas y tratamientos
│   ├── urls.py
│   ├── models.py            # (pendiente)
│   └── migrations/
├── templates/
│   ├── base.html            # Layout Bootstrap (CDN)
│   ├── home.html            # Portada de `core`
│   └── partials/
│       ├── navbar.html
│       └── messages.html
├── static/
│   └── css/vetcore.css
└── docs/
    ├── arquitectura.md
    └── modelo-datos.md
```

## Aplicaciones

| App | `verbose_name` | Responsabilidad | Modelos previstos |
| :--- | :--- | :--- | :--- |
| `core` | Core | Inicio, plantillas base y utilidades compartidas | — |
| `clientes` | Clientes y mascotas | Propietarios y mascotas | `Cliente`, `Mascota` |
| `inventario` | Inventario y almacén | Existencias, kardex y reposición | `Producto`, `Movimiento`, `ProveedoresAlternativos` |
| `medicina` | Medicina | Atención clínica y tratamientos | `Consulta`, `TratamientosConsulta` |

## Rutas

| Ruta | Nombre | Estado |
| :--- | :--- | :--- |
| `/admin/` | `admin:index` | Django admin |
| `/` | `inicio` | Funcional |
| `/clientes/` | `clientes:*` | Prefijo incluido, sin vistas |
| `/inventario/` | `inventario:*` | Prefijo incluido, sin vistas |
| `/medicina/` | `medicina:*` | Prefijo incluido, sin vistas |

Cada aplicación declara `app_name` y un `urlpatterns` vacío; las vistas se
añadirán en la fase funcional con nombres como `clientes:lista`,
`inventario:kardex` o `medicina:consulta_nueva`.

## Plantillas y estáticos

- `templates/` es global (`DIRS`) y contiene el layout, la portada y parciales.
- Las plantillas propias de cada app irán en `<app>/templates/<app>/…`
  (`APP_DIRS=True`).
- Bootstrap 5.3 se carga por **CDN**; `static/css/vetcore.css` contiene el tema.
- Los estáticos se sirven en desarrollo con `STATICFILES_DIRS`.

## Configuración regional

- `LANGUAGE_CODE = 'es-ec'`
- `TIME_ZONE = 'America/Guayaquil'`
- `USE_TZ = True`
- `DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'`

## Pruebas

Estrategia por fases, usando solo `django.test`:

| Fase | Alcance | Ubicación |
| :--- | :--- | :--- |
| Actual | Humo: inicio 200, plantillas, apps y rutas registradas, configuración regional | `core/tests.py` |
| Modelos | Unicidad de `codigo`, `on_delete`, `choices`, restricciones | `<app>/tests.py` |
| TPS | Consulta con tratamiento descuenta stock y crea un único movimiento | `medicina/tests.py` |
| MIS | Consumo por producto y consultas por especialidad | `medicina/tests.py`, `inventario/tests.py` |
| DSS | Comparación de proveedores alternativos | `inventario/tests.py` |

Ejecución: `python manage.py test`. Django crea una base de datos de prueba
independiente y no toca `db.sqlite3`.

## Siguiente fase

1. Implementar los siete modelos y sus migraciones.
2. Registrar los modelos en el admin.
3. Implementar el TPS de consulta con descuento de inventario y trazabilidad.
4. Añadir los dos indicadores MIS y la comparación de proveedores del DSS.
