# Modelo de Datos — VetCore ERP (IntegraSoft)

## Persistencia y convenciones

- **Motor:** SQLite, gestionado con el ORM de Django y migraciones versionadas.
- **Claves primarias:** `BigAutoField` (`DEFAULT_AUTO_FIELD`) en todos los modelos.
- **Códigos legibles:** además de la clave interna, las cinco entidades principales
  usan un campo `codigo` único y legible para pruebas y sustentación
  (`CLI-001`, `MAS-001`, `PRO-001`, `MOV-001`, `CON-001`).
  Las entidades auxiliares (`TratamientosConsulta`, `ProveedoresAlternativos`) no
  necesitan código legible: se identifican por su clave interna.
- **Nombres de tabla:** Django los deriva como `<app>_<modelo>`
  (por ejemplo, `clientes_cliente`, `inventario_movimiento`).

> Este documento describe el **modelo objetivo**. Los modelos Django se
> implementarán en la siguiente fase; la fase actual solo prepara la estructura
> del proyecto.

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
| `codigo` | `CharField(10)` | único |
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
| `codigo` | `CharField(10)` | único |
| `cliente` | `ForeignKey(Cliente)` | `on_delete=PROTECT`, `related_name="mascotas"` |
| `nombre` | `CharField(80)` | obligatorio |
| `especie` | `CharField(40)` | obligatorio |
| `raza` | `CharField(60)` | opcional |
| `sexo` | `CharField(1)` | `choices` `M` / `H` |
| `fecha_nacimiento` | `DateField` | opcional |
| `peso` | `DecimalField(5, 2)` | opcional |
| `alergias` | `TextField` | opcional |
| `condiciones_cronicas` | `TextField` | opcional |
| `estado` | `BooleanField` | por defecto `True` |

### `inventario.Producto`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `codigo` | `CharField(10)` | único |
| `nombre` | `CharField(120)` | obligatorio |
| `tipo` | `CharField(20)` | `choices`: `medicamento`, `vacuna`, `insumo` |
| `existencia` | `PositiveIntegerField` | por defecto `0`, `>= 0` |
| `stock_minimo` | `PositiveIntegerField` | por defecto `0` |
| `fecha_caducidad` | `DateField` | opcional |
| `costo` | `DecimalField(10, 2)` | `>= 0` |
| `activo` | `BooleanField` | por defecto `True` |

### `inventario.ProveedoresAlternativos`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `producto` | `ForeignKey(Producto)` | `on_delete=CASCADE`, `related_name="proveedores"` |
| `nombre` | `CharField(120)` | obligatorio |
| `precio_unitario` | `DecimalField(10, 2)` | `>= 0` |
| `dias_entrega` | `PositiveSmallIntegerField` | `>= 0` |
| `pedido_minimo` | `PositiveIntegerField` | `>= 1` |
| `activo` | `BooleanField` | por defecto `True` |

Restricción: `unique_together = ("producto", "nombre")`.

### `inventario.Movimiento`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `codigo` | `CharField(10)` | único |
| `producto` | `ForeignKey(Producto)` | `on_delete=PROTECT`, `related_name="movimientos"` |
| `tipo` | `CharField(10)` | `choices`: `entrada`, `salida` |
| `cantidad` | `PositiveIntegerField` | `> 0` |
| `fecha` | `DateTimeField` | por defecto `timezone.now` |
| `consulta` | `ForeignKey("medicina.Consulta")` | `null=True`, `blank=True`, `on_delete=SET_NULL`, `related_name="movimientos"` |
| `registrado_por` | `ForeignKey(settings.AUTH_USER_MODEL)` | `null=True`, `blank=True`, `on_delete=SET_NULL` |
| `observacion` | `CharField(200)` | opcional |

Regla: los movimientos son **inmutables** una vez registrados (no se editan ni se
eliminan desde la aplicación); las correcciones se hacen con un movimiento
inverso.

### `medicina.Consulta`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `codigo` | `CharField(10)` | único |
| `mascota` | `ForeignKey("clientes.Mascota")` | `on_delete=PROTECT`, `related_name="consultas"` |
| `fecha_hora` | `DateTimeField` | por defecto `timezone.now` |
| `especialidad` | `CharField(60)` | obligatorio (base del indicador MIS) |
| `diagnostico` | `TextField` | obligatorio |
| `notas` | `TextField` | opcional |
| `registrado_por` | `ForeignKey(settings.AUTH_USER_MODEL)` | `null=True`, `blank=True`, `on_delete=SET_NULL` |

### `medicina.TratamientosConsulta`

| Campo | Tipo | Restricciones |
| :--- | :--- | :--- |
| `consulta` | `ForeignKey(Consulta)` | `on_delete=CASCADE`, `related_name="tratamientos"` |
| `producto` | `ForeignKey("inventario.Producto")` | `on_delete=PROTECT`, `related_name="tratamientos"` |
| `cantidad` | `PositiveIntegerField` | `> 0` |
| `movimiento` | `OneToOneField("inventario.Movimiento")` | `null=True`, `blank=True`, `on_delete=SET_NULL`, `related_name="tratamiento"` |

Restricción: `unique_together = ("consulta", "producto")` para no repetir el mismo
producto en una consulta.

## Relaciones

- `Cliente` (1) ──── (N) `Mascota` (vía `cliente`).
- `Mascota` (1) ──── (N) `Consulta` (vía `mascota`).
- `Producto` (1) ──── (N) `ProveedoresAlternativos` (vía `producto`).
- `Producto` (1) ──── (N) `Movimiento` (vía `producto`).
- `Consulta` (1) ──── (N) `Movimiento` (vía `consulta`, opcional; kardex por consulta).
- `Consulta` (1) ──── (N) `TratamientosConsulta` (vía `consulta`).
- `TratamientosConsulta` (1) ──── (1) `Movimiento` (vía `movimiento`).

Políticas `on_delete`:

| Relación | Política | Motivo |
| :--- | :--- | :--- |
| `Mascota.cliente` | `PROTECT` | No borrar un cliente con mascotas |
| `Consulta.mascota` | `PROTECT` | Conservar historial clínico |
| `Movimiento.producto` | `PROTECT` | Conservar kardex |
| `TratamientosConsulta.producto` | `PROTECT` | Conservar trazabilidad |
| `TratamientosConsulta.consulta` | `CASCADE` | El tratamiento pertenece a la consulta |
| `ProveedoresAlternativos.producto` | `CASCADE` | Las alternativas no existen sin el producto |
| `Movimiento.consulta` | `SET_NULL` | El kardex sobrevive a la consulta |
| `TratamientosConsulta.movimiento` | `SET_NULL` | El movimiento de kardex no se pierde |

## Trazabilidad TPS sin movimientos duplicados

El flujo de una consulta con tratamiento es:

1. Se registra la `Consulta` y sus `TratamientosConsulta` dentro de una
   transacción (`transaction.atomic`).
2. Por cada tratamiento válido se crea **un único** `Movimiento` de tipo
   `salida`, con `consulta` y `producto` correspondientes.
3. Ese `Movimiento` se enlaza al tratamiento mediante
   `TratamientosConsulta.movimiento`.

El vínculo es `OneToOneField`, no `ForeignKey`: la base de datos impide que dos
tratamientos apunten al mismo movimiento, por lo que **no pueden generarse
movimientos duplicados** para un mismo tratamiento. Además, `unique_together
("consulta", "producto")` evita dos líneas del mismo producto en una consulta.

Invariante que validará la capa de servicio: si `TratamientosConsulta.movimiento`
está definido, `movimiento.consulta` debe ser la misma consulta del tratamiento.

Si una validación falla (producto inactivo, vencido o sin stock), la transacción
se revierte por completo: no se guarda la consulta, no se crea el movimiento y no
se descuenta existencia.

## Indicadores MIS (dos, por período)

| Indicador | Fuente | Cálculo |
| :--- | :--- | :--- |
| Consumo de productos | `Movimiento` (tipo `salida`) + `TratamientosConsulta` | Unidades consumidas del producto ÷ total de unidades consumidas en el período |
| Consultas por especialidad | `Consulta` | Consultas de la especialidad ÷ total de consultas del período |

Ambos se calculan con agregaciones del ORM (`annotate`, `Count`, `Sum`) filtradas
por rango de fechas. No se contemplan otros indicadores en esta entrega.

## DSS: comparación de proveedores

La tabla `ProveedoresAlternativos` almacena, por producto, el nombre del
proveedor, `precio_unitario`, `dias_entrega` y `pedido_minimo`. Con esos datos se
comparan alternativas de reposición considerando costo total, tiempo de entrega y
restricción de pedido mínimo.

## Fuera de alcance (ampliaciones futuras)

- Agenda y citas.
- Compras y proveedores como módulo independiente (solo se modelan alternativas
  de reposición para el DSS).
- Finanzas y contabilidad.
- Gestión de empleados y usuarios: se usa `auth.User` de Django para
  `registrado_por`.

## Registro de cambios

| Fecha | Cambio | Responsable |
| :--- | :--- | :--- |
| 1 dic 2026 | Adaptación del modelo a cinco colecciones (versión anterior); relaciones, reglas TPS y métricas MIS | Santiago Vásconez |
| 2 dic 2026 | Migración a modelo relacional sobre SQLite: 7 modelos en `clientes`, `inventario` y `medicina`; trazabilidad con `OneToOneField` | Santiago Vásconez |

