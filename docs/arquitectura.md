# Arquitectura del proyecto — VetCore ERP

Documento de referencia de la estructura técnica. Describe el estado **actual**
(fase de preparación), las decisiones de integridad aprobadas y el objetivo
inmediato de implementación.

## Estado de la entrega

| Elemento | Estado |
| :--- | :--- |
| Proyecto Django 6.1.3 sobre SQLite | Listo |
| Aplicaciones `core`, `clientes`, `inventario`, `medicina` | Creadas y registradas |
| Página de inicio con Bootstrap 5.3 | Funcional (sin datos) |
| Rutas por aplicación | Creadas, sin vistas todavía |
| Modelo de datos (7 modelos relacionales) | Aprobado y documentado; implementación pendiente |
| Decisiones de integridad y trazabilidad | Aprobadas por el equipo |
| Revisión del modelo de datos | Registrada en `docs/revision-modelo-datos.md` |
| TPS, MIS y DSS | Pendientes de implementación |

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
    ├── modelo-datos.md
    └── revision-modelo-datos.md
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

La zona horaria no es solo de presentación: la regla de vencimiento compara
`Producto.fecha_caducidad` con `timezone.localdate()`, que devuelve la fecha local
de Ecuador.

## Decisiones de integridad y trazabilidad

### Persistencia

Django ORM sobre SQLite, con migraciones versionadas. Las cantidades son
decimales (`DecimalField` con dos decimales), no enteros ni flotantes; se usa
`Decimal` para admitir fracciones y evitar errores de redondeo. Aplica a
`existencia`, `stock_minimo` (alineado con existencia), `Movimiento.cantidad` y
`TratamientosConsulta.cantidad`; `pedido_minimo` se mantiene entero porque no se
compara con existencia y la decisión 10 no lo incluye.

### Códigos legibles desde la PK

`BigAutoField` sigue siendo la clave primaria. Los códigos legibles se generan a
partir de ella y se almacenan en un campo único:

| Entidad | Formato | Ejemplo |
| :--- | :--- | :--- |
| `Cliente` | `CLI-{pk:03d}` | `CLI-001` |
| `Mascota` | `MAS-{pk:03d}` | `MAS-001` |
| `Producto` | `PRO-{pk:03d}` | `PRO-001` |
| `Consulta` | `CON-{pk:04d}` | `CON-0001` |
| `Movimiento` | `MOV-{pk:04d}` | `MOV-0001` |

El código se completa en la misma transacción del `INSERT`, después de conocer la
PK. No se captura en formularios y no reemplaza a la clave primaria.

### Políticas de borrado

`PROTECT` en las relaciones históricas entre los siete modelos y `CASCADE`
únicamente en `ProveedoresAlternativos → Producto`. La matriz completa está en
[`docs/modelo-datos.md`](modelo-datos.md).

Consecuencias operativas:

- No se eliminan consultas, tratamientos ni movimientos desde la aplicación.
- No se elimina un producto que tenga movimientos o tratamientos.
- No se elimina una mascota que tenga consultas.
- No se elimina un cliente que tenga mascotas.
- No se elimina una consulta que tenga tratamientos o movimientos.
- Las correcciones de inventario se hacen con un movimiento inverso, no
  borrando el movimiento original.

> **`registrado_por` fuera de la matriz:** es una FK opcional hacia `auth.User`.
> Se conserva `SET_NULL` como comportamiento previo; no se agregó `PROTECT` sin
> aprobación. Su política definitiva queda pendiente de ratificación.

### Trazabilidad en dos sentidos

- `Movimiento.consulta` (FK opcional, `PROTECT`) indica qué consulta originó una
  salida.
- `TratamientosConsulta.movimiento` (`OneToOneField`, `PROTECT`) indica qué
  movimiento generó cada tratamiento.
- El `OneToOneField` impide que dos tratamientos apunten al mismo movimiento.
- La capa de servicio valida que el movimiento enlazado pertenezca a la misma
  consulta, al mismo producto, sea de tipo `salida` y tenga la misma cantidad.

### Coherencia entrada/salida

`Movimiento` tiene una restricción CHECK:

```text
(tipo = 'entrada' AND consulta IS NULL)
OR
(tipo = 'salida'  AND consulta IS NOT NULL)
```

Así, las entradas nunca se vinculan a una consulta y las salidas siempre tienen
la consulta que las originó.

### Producto único por consulta

`TratamientosConsulta` declara
`UniqueConstraint(fields=["consulta", "producto"])`. Una consulta no puede tener
dos líneas del mismo producto; si se necesita más cantidad, se registra una sola
línea con la cantidad total.

### Restricciones del DSS

`Producto.vida_util_dias` almacena los días de vida útil declarados y es opcional.
Si `vida_util_dias` o `fecha_caducidad` son nulos, el DSS muestra la restricción
como no disponible. El criterio exacto para comparar la vida útil con
`dias_entrega` no está definido en las decisiones aprobadas y queda pendiente de
ratificación. `ProveedoresAlternativos` declara restricciones de precio no
negativo, días de entrega mayores o iguales a 1, pedido mínimo mayor o igual a 1 y unicidad
de `(producto, nombre)`.

### Vencimiento

Un producto está vencido cuando `fecha_caducidad` es anterior a la fecha local de
Ecuador (`America/Guayaquil`). Si la fecha es igual a hoy, no está vencido. Un
producto sin `fecha_caducidad` no se marca como vencido por esta regla.

## Atomicidad del TPS

El registro de una consulta con tratamientos es una sola operación atómica:

1. Abrir `transaction.atomic`.
2. Validar cantidad, producto activo, producto no vencido y existencia
   suficiente.
3. Crear la `Consulta` y sus `TratamientosConsulta`.
4. Por cada tratamiento, crear un `Movimiento` de tipo `salida` con la consulta y
   el producto, y enlazarlo al tratamiento.
5. Descontar la existencia con una actualización condicional:
   solo se aplica si `existencia >= cantidad`. Si afecta cero filas, se lanza un
   error y se revierte la transacción.
6. Confirmar la transacción y mostrar el mensaje de éxito.

Si cualquier validación falla, se revierte todo: no queda consulta, no queda
tratamiento, no queda movimiento y no se descuenta stock. No se aceptan guardados
parciales.

En SQLite no se depende de `SELECT ... FOR UPDATE`; el descuento seguro se logra
con la transacción y la condición `existencia >= cantidad` en el `UPDATE`. Las
cantidades se manejan como `Decimal`, nunca como `float`.

### Entrada inicial

Al crear un producto con `existencia > 0`, se registra en la misma transacción un
`Movimiento` de tipo `entrada` por esa cantidad inicial y con `consulta = NULL`.
Si el producto se crea con existencia `0`, no se genera movimiento inicial. Las
entradas posteriores también quedan como movimientos de entrada sin consulta.

## Pruebas

Estrategia por fases, usando solo `django.test`:

| Fase | Casos previstos | Ubicación |
| :--- | :--- | :--- |
| Actual | Humo: inicio 200, plantillas, apps y rutas registradas, configuración regional | `core/tests.py` |
| Modelos | Formato y unicidad de códigos, `BigAutoField`, `choices`, CHECKs, `UniqueConstraint(consulta, producto)`, restricciones de proveedores, `vida_util_dias` | `<app>/tests.py` |
| Borrado | `ProtectedError` al intentar borrar cliente con mascotas, mascota con consultas, producto con movimientos, consulta con tratamientos o movimientos, movimiento vinculado; `CASCADE` solo en proveedores | `<app>/tests.py` |
| TPS válido | Consulta con tratamiento descuenta stock, crea un único movimiento de salida y enlaza tratamiento ↔ movimiento | `medicina/tests.py` |
| TPS excepción | Stock insuficiente, producto vencido, producto inactivo o cantidad no válida: rollback completo, sin consulta, sin movimiento y sin descuento | `medicina/tests.py` |
| Atomicidad | Un tratamiento válido y otro inválido en la misma consulta no dejan datos parciales | `medicina/tests.py` |
| Entrada inicial | Crear producto con existencia > 0 genera entrada inicial; con existencia 0 no genera movimiento | `inventario/tests.py` |
| Trazabilidad | Coherencia movimiento ↔ consulta ↔ producto ↔ cantidad en la capa de servicio; `OneToOneField` impide movimiento duplicado | `medicina/tests.py` |
| Vencimiento | Ayer vencido, hoy no vencido, mañana no vencido, usando fecha local de Ecuador | `inventario/tests.py` |
| MIS | Consumo solo con salidas vinculadas a consultas; se excluyen entradas y salidas sin consulta; dos indicadores mensuales; agrupación por especialidad | `medicina/tests.py`, `inventario/tests.py` |
| DSS | Comparación de proveedores por precio, días de entrega y pedido mínimo; consideración de `vida_util_dias` y caso nulo; criterio exacto de comparación pendiente | `inventario/tests.py` |

Ejecución: `python manage.py test`. Django crea una base de datos de prueba
independiente y no toca `db.sqlite3`.

## Siguiente fase

1. Implementar los siete modelos y sus migraciones.
2. Registrar los modelos en el admin, sin exponer el borrado de consultas,
   tratamientos ni movimientos.
3. Implementar la generación de códigos desde la PK.
4. Implementar el TPS atómico con descuento condicional de existencias, entrada
   inicial y validación de coherencia.
5. Añadir los dos indicadores MIS y la comparación de proveedores del DSS.
6. Implementar las pruebas de la tabla anterior.

## Pendientes

- Ratificar la política de `registrado_por`: se conserva `SET_NULL` como
  comportamiento previo y no se aprobó `PROTECT`.
- Definir el criterio exacto del DSS para comparar `dias_entrega` con la vida útil
  del producto.
- Definir el catálogo de especialidades veterinarias. No hay valores aprobados en
  los documentos; `Consulta.especialidad` queda como texto obligatorio.
- Anexar el texto original de la revisión de Leonardo en
  `docs/revision-modelo-datos.md`; al actualizar la documentación, ese archivo no
  estaba en el repositorio.
- Implementar los modelos, migraciones, vistas, formularios y plantillas.
