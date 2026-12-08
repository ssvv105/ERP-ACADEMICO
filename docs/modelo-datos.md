# Modelo de Datos — VetCore ERP (IntegraSoft)

## Persistencia y convenciones

- **Motor:** SQLite, gestionado con el ORM de Django y migraciones versionadas.
- **Claves primarias:** `BigAutoField` (`DEFAULT_AUTO_FIELD`) en los siete modelos.
- **Códigos legibles:** las cinco entidades principales tienen un campo `codigo`
  único que se genera a partir de la PK interna. No se capturan a mano.

  | Entidad | Formato | Ejemplo |
  | :--- | :--- | :--- |
  | `Cliente` | `CLI-{pk:03d}` | `CLI-001` |
  | `Mascota` | `MAS-{pk:03d}` | `MAS-001` |
  | `Producto` | `PRO-{pk:03d}` | `PRO-001` |
  | `Consulta` | `CON-{pk:04d}` | `CON-0001` |
  | `Movimiento` | `MOV-{pk:04d}` | `MOV-0001` |

  La PK se conoce después del `INSERT`; el código se completa en la misma
  transacción antes de confirmarla. Si la PK supera el ancho previsto, el código
  crece (`CLI-1000`, `CON-10000`) y sigue siendo único. Las entidades auxiliares
  (`TratamientosConsulta` y `ProveedoresAlternativos`) no llevan código legible:
  se identifican por su clave interna.
- **Nombres de tabla:** Django los deriva como `<app>_<modelo>`
  (por ejemplo, `clientes_cliente`, `inventario_movimiento`).
- **Cantidades:** se almacenan como decimales con dos posiciones
  (`DecimalField(max_digits=12, decimal_places=2)`), no como enteros ni flotantes.
  Se usa `Decimal` para admitir fracciones de unidades y evitar errores de
  redondeo. Aplica a `Producto.existencia`, `Producto.stock_minimo`,
  `Movimiento.cantidad` y `TratamientosConsulta.cantidad`. `stock_minimo` se
  alinea con `existencia` para poder compararlos. El `pedido_minimo` de
  proveedores se mantiene entero porque no se compara con existencia y la decisión
  aprobada solo exige decimales en existencia, movimientos y tratamientos.
- **Zona horaria:** `TIME_ZONE = 'America/Guayaquil'`. Las fechas de vencimiento
  se comparan con `timezone.localdate()`, es decir, con la fecha local de Ecuador.

> **Estado:** modelo aprobado por el equipo. Este documento es la referencia
> vinculante; la implementación en `models.py` y las migraciones se realizará en
> la fase funcional.

## Aplicaciones y modelos

| App | Modelo | Rol |
| :--- | :--- | :--- |
| `clientes` | `Cliente` | Propietario de una o más mascotas |
| `clientes` | `Mascota` | Paciente de la clínica |
| `inventario` | `Producto` | Medicamento, vacuna o insumo con existencia |
| `inventario` | `ProveedoresAlternativos` | Alternativas de reposición de un producto (DSS) |
| `inventario` | `Movimiento` | Entrada o salida de inventario (kardex) |
| `medicina` | `Consulta` | Atención clínica de una mascota |
| `medicina` | `TratamientosConsulta` | Producto aplicado en una consulta |

## Definición de campos

### `clientes.Cliente`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `codigo` | `CharField(10)` | único; generado desde la PK (`CLI-001`) |
| `cedula` | `CharField(13)` | único |
| `nombres` | `CharField(120)` | obligatorio |
| `telefono` | `CharField(20)` | obligatorio |
| `correo` | `EmailField` | opcional |
| `direccion` | `CharField(200)` | opcional |
| `estado` | `BooleanField` | por defecto `True` |
| `creado` / `actualizado` | `DateTimeField` | automáticos |

### `clientes.Mascota`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `codigo` | `CharField(10)` | único; generado desde la PK (`MAS-001`) |
| `cliente` | `ForeignKey(Cliente)` | `on_delete=PROTECT`, `related_name="mascotas"` |
| `nombre` | `CharField(80)` | obligatorio |
| `especie` | `CharField(40)` | obligatorio |
| `raza` | `CharField(60)` | opcional |
| `sexo` | `CharField(1)` | `choices` `M` / `H` |
| `fecha_nacimiento` | `DateField` | opcional |
| `peso` | `DecimalField(5, 2)` | opcional; `>= 0` |
| `alergias` | `TextField` | opcional |
| `condiciones_cronicas` | `TextField` | opcional |
| `estado` | `BooleanField` | por defecto `True` |

### `inventario.Producto`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `codigo` | `CharField(10)` | único; generado desde la PK (`PRO-001`) |
| `nombre` | `CharField(120)` | obligatorio |
| `tipo` | `CharField(20)` | `choices`: `medicamento`, `vacuna`, `insumo` |
| `existencia` | `DecimalField(12, 2)` | por defecto `0`; `>= 0` |
| `stock_minimo` | `DecimalField(12, 2)` | por defecto `0`; `>= 0` |
| `fecha_caducidad` | `DateField` | opcional |
| `vida_util_dias` | `PositiveIntegerField` | opcional (`null=True`, `blank=True`); `>= 0` (días de vida útil declarados) |
| `costo` | `DecimalField(10, 2)` | `>= 0` |
| `activo` | `BooleanField` | por defecto `True` |

`vida_util_dias` es el dato de apoyo para el DSS. Si queda nulo, el DSS debe
mostrar la restricción como **no disponible**; no se inventa un valor.

### `inventario.ProveedoresAlternativos`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `producto` | `ForeignKey(Producto)` | `on_delete=CASCADE`, `related_name="proveedores"` |
| `nombre` | `CharField(120)` | obligatorio |
| `precio_unitario` | `DecimalField(10, 2)` | `>= 0` |
| `dias_entrega` | `PositiveSmallIntegerField` | `>= 1` |
| `pedido_minimo` | `PositiveIntegerField` | `>= 1` |
| `activo` | `BooleanField` | por defecto `True` |

Restricciones de integridad:

- `UniqueConstraint(fields=["producto", "nombre"], name="uq_prov_alt_producto_nombre")`.
- `CheckConstraint(condition=Q(precio_unitario__gte=0), name="prov_alt_precio_no_negativo")`.
- `CheckConstraint(condition=Q(dias_entrega__gte=1), name="prov_alt_dias_entrega_positivos")`.
- `CheckConstraint(condition=Q(pedido_minimo__gte=1), name="prov_alt_pedido_minimo_positivo")`.

`CASCADE` es la **única** política de borrado en cascada del modelo: las
alternativas de reposición no tienen sentido sin el producto al que pertenecen.

### `inventario.Movimiento`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `codigo` | `CharField(10)` | único; generado desde la PK (`MOV-0001`) |
| `producto` | `ForeignKey(Producto)` | `on_delete=PROTECT`, `related_name="movimientos"` |
| `tipo` | `CharField(10)` | `choices`: `entrada`, `salida` |
| `cantidad` | `DecimalField(12, 2)` | `> 0` |
| `fecha` | `DateTimeField` | por defecto `timezone.now` |
| `consulta` | `ForeignKey("medicina.Consulta")` | `null=True`, `blank=True`, `on_delete=PROTECT`, `related_name="movimientos"` |
| `registrado_por` | `ForeignKey(settings.AUTH_USER_MODEL)` | `null=True`, `blank=True`, `on_delete=SET_NULL`, `related_name="movimientos_registrados"` |
| `observacion` | `CharField(200)` | opcional |

Restricción de coherencia entre tipo y consulta:

```text
(tipo = 'entrada' AND consulta IS NULL)
OR
(tipo = 'salida'  AND consulta IS NOT NULL)
```

Se implementa con un `CheckConstraint` (por ejemplo,
`movimiento_consulta_coherente`). Así, una entrada nunca queda vinculada a una
consulta y una salida siempre queda vinculada a la consulta que la originó.

Regla de inmutabilidad: los movimientos **no se editan ni se eliminan desde la
aplicación**. Las correcciones se registran con un movimiento inverso. El
administrador de Django no debe exponer la eliminación de movimientos.

### `medicina.Consulta`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `codigo` | `CharField(10)` | único; generado desde la PK (`CON-0001`) |
| `mascota` | `ForeignKey("clientes.Mascota")` | `on_delete=PROTECT`, `related_name="consultas"` |
| `fecha_hora` | `DateTimeField` | por defecto `timezone.now` |
| `especialidad` | `CharField(60)` | obligatorio; base del indicador MIS |
| `diagnostico` | `TextField` | obligatorio |
| `notas` | `TextField` | opcional |
| `registrado_por` | `ForeignKey(settings.AUTH_USER_MODEL)` | `null=True`, `blank=True`, `on_delete=SET_NULL`, `related_name="consultas_registradas"` |

La lista de especialidades veterinarias **no está definida** en los documentos
del proyecto. Por eso `especialidad` queda como texto obligatorio, sin `choices`
inventados, hasta que el equipo apruebe el catálogo. El indicador MIS de consultas
por especialidad se calcula sobre el valor registrado en este campo.

### `medicina.TratamientosConsulta`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `consulta` | `ForeignKey(Consulta)` | `on_delete=PROTECT`, `related_name="tratamientos"` |
| `producto` | `ForeignKey("inventario.Producto")` | `on_delete=PROTECT`, `related_name="tratamientos"` |
| `cantidad` | `DecimalField(12, 2)` | `> 0` |
| `movimiento` | `OneToOneField("inventario.Movimiento")` | `null=True`, `blank=True`, `on_delete=PROTECT`, `related_name="tratamiento"` |

Restricción: `UniqueConstraint(fields=["consulta", "producto"],
name="producto_unico_por_consulta")` para no repetir el mismo producto en una
consulta.

El `OneToOneField` impide que dos tratamientos apunten al mismo movimiento. La
capa de servicio valida además que, si `movimiento` está definido:

- `movimiento.consulta` sea la misma `consulta` del tratamiento;
- `movimiento.producto` sea el mismo `producto` del tratamiento;
- `movimiento.tipo` sea `salida`;
- `movimiento.cantidad` coincida con `TratamientosConsulta.cantidad`.

## Relaciones

- `Cliente` (1) ──── (N) `Mascota` (vía `cliente`).
- `Mascota` (1) ──── (N) `Consulta` (vía `mascota`).
- `Producto` (1) ──── (N) `ProveedoresAlternativos` (vía `producto`).
- `Producto` (1) ──── (N) `Movimiento` (vía `producto`).
- `Producto` (1) ──── (N) `TratamientosConsulta` (vía `producto`).
- `Consulta` (1) ──── (N) `Movimiento` (vía `consulta`, opcional; solo salidas).
- `Consulta` (1) ──── (N) `TratamientosConsulta` (vía `consulta`).
- `TratamientosConsulta` (1) ──── (1) `Movimiento` (vía `movimiento`, opcional).

## Matriz de relaciones y políticas `on_delete`

| Relación | Cardinalidad | Política | Motivo |
| :--- | :--- | :--- | :--- |
| `Mascota.cliente` | N:1 | `PROTECT` | No borrar un cliente con mascotas |
| `Consulta.mascota` | N:1 | `PROTECT` | Conservar el historial clínico |
| `Movimiento.producto` | N:1 | `PROTECT` | Conservar el kardex |
| `TratamientosConsulta.producto` | N:1 | `PROTECT` | Conservar la trazabilidad |
| `TratamientosConsulta.consulta` | N:1 | `PROTECT` | No borrar consultas con tratamientos |
| `Movimiento.consulta` | N:1 (opcional) | `PROTECT` | No borrar consultas con movimientos |
| `TratamientosConsulta.movimiento` | 1:1 (opcional) | `PROTECT` | No borrar movimientos vinculados |
| `ProveedoresAlternativos.producto` | N:1 | `CASCADE` | Las alternativas no existen sin el producto |

**Regla del equipo:** `PROTECT` en todas las relaciones históricas entre los
siete modelos; `CASCADE` únicamente en `ProveedoresAlternativos → Producto`. No se
permite eliminar consultas, tratamientos ni movimientos desde la aplicación.

> **`registrado_por` fuera de la matriz:** es una FK opcional hacia `auth.User`,
> no una relación entre los siete modelos. Se conserva el comportamiento previo
> `SET_NULL`; no se agregó `PROTECT` sin aprobación. La política definitiva de
> esta FK queda pendiente de ratificación del equipo.

## Restricciones de integridad

| Entidad | Restricción | Finalidad |
| :--- | :--- | :--- |
| `Cliente` | `codigo` único; `cedula` única | Identificación inequívoca |
| `Mascota` | `codigo` único; `peso >= 0` si está definido | Identificación y dato válido |
| `Producto` | `existencia >= 0`; `stock_minimo >= 0`; `costo >= 0`; `vida_util_dias >= 0` si está definido | Existencias y costos no negativos |
| `Movimiento` | `cantidad > 0`; coherencia `tipo` ↔ `consulta` | Kardex válido y trazable |
| `TratamientosConsulta` | `cantidad > 0`; `UniqueConstraint(consulta, producto)` | Un producto una sola vez por consulta |
| `ProveedoresAlternativos` | `precio_unitario >= 0`; `dias_entrega >= 1`; `pedido_minimo >= 1`; `UniqueConstraint(producto, nombre)` | Datos útiles para el DSS |

## Trazabilidad TPS sin movimientos duplicados

El flujo de una consulta con tratamiento es:

1. Se registra la `Consulta` y sus `TratamientosConsulta` dentro de una
   transacción (`transaction.atomic`).
2. Por cada tratamiento válido se crea **un único** `Movimiento` de tipo
   `salida`, con `consulta` y `producto` correspondientes.
3. Ese `Movimiento` se enlaza al tratamiento mediante
   `TratamientosConsulta.movimiento`.
4. Se descuenta la existencia del producto con una actualización condicional:
   solo se aplica si `existencia >= cantidad`. Si la actualización afecta cero
   filas, la transacción se revierte.

El vínculo `OneToOneField` impide que dos tratamientos apunten al mismo
movimiento, por lo que **no pueden generarse movimientos duplicados** para un
mismo tratamiento. Además, `UniqueConstraint(consulta, producto)` evita dos
líneas del mismo producto en una consulta.

Invariante de la capa de servicio: si `TratamientosConsulta.movimiento` está
definido, `movimiento.consulta` debe ser la misma consulta del tratamiento y
`movimiento.producto` debe ser el mismo producto.

Si una validación falla (producto inactivo, vencido, sin stock o cantidad no
válida), la transacción se revierte por completo: no se guarda la consulta, no se
crea el movimiento y no se descuenta existencia.

## Descuento seguro de existencias

El TPS no debe leer la existencia, restar en memoria y volver a guardar, porque
dos operaciones concurrentes podrían vender el mismo stock. El descuento se
realiza con una actualización condicional en la base de datos:

```text
UPDATE inventario_producto
SET existencia = existencia - :cantidad
WHERE id = :producto_id AND existencia >= :cantidad
```

Si el número de filas afectadas es `0`, se rechaza la operación y se revierte la
transacción. En SQLite no se depende de bloqueos de fila tipo `SELECT ... FOR
UPDATE`; la atomicidad se garantiza con la transacción y la condición anterior.

## Entrada inicial de inventario

Cuando se crea un `Producto` con `existencia > 0`, el sistema registra en la
misma transacción un `Movimiento` de tipo `entrada` por esa cantidad inicial, con
`consulta = NULL`. Así el kardex coincide con la existencia desde el primer
momento. Si el producto se crea con existencia `0`, no se genera movimiento
inicial.

Las entradas posteriores de stock también se registran como `Movimiento` de tipo
`entrada` con `consulta = NULL`.

## Vencimiento

Un producto se considera vencido cuando:

```text
fecha_caducidad IS NOT NULL
AND fecha_caducidad < timezone.localdate()
```

`timezone.localdate()` usa la zona `America/Guayaquil`, por lo que la comparación
se hace contra la fecha local de Ecuador. Si `fecha_caducidad` es igual a la fecha
actual, el producto **no** está vencido; si es anterior, sí. Un producto sin
`fecha_caducidad` no se marca como vencido por esta regla.

## Indicadores MIS (exactamente dos)

| Indicador | Fuente | Cálculo |
| :--- | :--- | :--- |
| Consumo de productos | `Movimiento` de tipo `salida` con `consulta` no nula | Unidades consumidas del producto ÷ total de unidades consumidas en el período en esas mismas salidas |
| Consultas por especialidad | `Consulta` | Consultas de la especialidad ÷ total de consultas del período |

Reglas:

- El indicador de consumo contabiliza **solo** movimientos de salida vinculados a
  consultas. No se incluyen entradas, ajustes ni salidas sin consulta.
- Ambos indicadores son mensuales y se calculan con agregaciones del ORM
  (`annotate`, `Count`, `Sum`) filtradas por rango de fechas.
- No se contemplan otros indicadores en esta entrega.
- El catálogo de especialidades veterinarias está pendiente de definición; el
  indicador de consultas por especialidad se calcula sobre el texto registrado en
  `Consulta.especialidad`, sin valores inventados.

## DSS: comparación de proveedores

La tabla `ProveedoresAlternativos` almacena, por producto, el nombre del
proveedor, `precio_unitario`, `dias_entrega` y `pedido_minimo`. Con esos datos se
comparan alternativas de reposición considerando costo total, tiempo de entrega y
restricción de pedido mínimo.

`Producto.vida_util_dias` (opcional) y `Producto.fecha_caducidad` aportan la
restricción de vida útil. Si `vida_util_dias` o `fecha_caducidad` no están
definidos, el DSS muestra la restricción como **no disponible** y no inventa un
valor. El criterio exacto para comparar la vida útil con `dias_entrega` no está
definido en las decisiones aprobadas y queda **pendiente de ratificación**.

## Fuera de alcance (ampliaciones futuras)

- Agenda y citas.
- Compras y proveedores como módulo independiente (solo se modelan alternativas
  de reposición para el DSS).
- Finanzas y contabilidad.
- Gestión de empleados y usuarios: se usa `auth.User` de Django para
  `registrado_por`.
- Catálogo formal de especialidades veterinarias: pendiente de definición.

## Registro de cambios

| Fecha | Cambio | Responsable |
| :--- | :--- | :--- |
| 1 dic 2026 | Versión anterior del modelo (cinco colecciones), reemplazada por el modelo relacional | Santiago Vásconez |
| 2 dic 2026 | Migración a modelo relacional sobre SQLite: 7 modelos en `clientes`, `inventario` y `medicina`; trazabilidad con `OneToOneField` | Santiago Vásconez |
| 2 dic 2026 | Aprobación de las decisiones de integridad: `PROTECT`, códigos desde la PK, restricciones CHECK, cantidades decimales, `vida_util_dias` y TPS atómico | Equipo (revisión de Leonardo Cruz) |
| 2 dic 2026 | Auditoría de coherencia: `registrado_por` vuelve a `SET_NULL` y sale de la matriz aprobada; se agrega la relación `Producto` → `TratamientosConsulta`; el criterio exacto del DSS queda pendiente | Santiago Vásconez |
