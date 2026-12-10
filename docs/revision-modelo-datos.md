# Revisión del modelo de datos — VetCore ERP

## Alcance y estado

Documento de seguimiento de la revisión técnica del modelo de datos de VetCore
ERP. Registra las **12 decisiones aprobadas por los tres integrantes del equipo**
(Santiago Vásconez, Henry Ariel Ramírez y Leonardo Cruz) tomando como base la
revisión técnica de Leonardo Cruz.

> **Nota de trazabilidad:** al actualizar este documento (2 dic 2026), el archivo
> con el texto original de la revisión de Leonardo **no se encontraba en el
> repositorio**. Por eso aquí se registra el resultado aprobado y su matriz de
> relaciones, sin reproducir ni atribuir texto que no esté disponible. Cuando el
> documento original se incorpore, debe anexarse en la sección
> [Revisión original](#revisión-original).

## Estado de las decisiones

| # | Decisión aprobada | Estado |
| :--- | :--- | :--- |
| 1 | Persistencia con Django ORM + SQLite. | **Aprobada** |
| 2 | Usar `PROTECT` para preservar el historial clínico y los movimientos de inventario. No permitir eliminar consultas, tratamientos ni movimientos desde la aplicación. | **Aprobada** |
| 3 | El MIS de consumo contabiliza exclusivamente movimientos de salida vinculados a consultas. | **Aprobada** |
| 4 | Códigos únicos generados a partir de la PK interna (`BigAutoField`): `CLI-001`, `MAS-001`, `PRO-001`, `CON-0001`, `MOV-0001`. | **Aprobada** |
| 5 | `TratamientosConsulta.movimiento` como `OneToOneField` con `PROTECT` y validación de coherencia en la capa de servicio. | **Aprobada** |
| 6 | `Movimiento.consulta` como FK opcional con `PROTECT` y restricción: entradas sin consulta, salidas con consulta. | **Aprobada** |
| 7 | `UniqueConstraint(consulta, producto)` para impedir el mismo producto dos veces en una consulta. | **Aprobada** |
| 8 | `PROTECT` en las relaciones históricas entre los siete modelos; `CASCADE` únicamente en `ProveedoresAlternativos → Producto`. | **Aprobada** |
| 9 | Añadir `Producto.vida_util_dias` (opcional; si es nulo, el DSS lo muestra como no disponible) y las restricciones de integridad de `ProveedoresAlternativos` para el DSS. | **Aprobada** |
| 10 | TPS atómico, descuento seguro de existencias, cantidades decimales en existencia, movimientos y tratamientos, y entrada de inventario inicial al crear productos con existencias. | **Aprobada** |
| 11 | Considerar vencido un producto cuando `fecha_caducidad` sea menor que la fecha actual local de Ecuador (`America/Guayaquil`). | **Aprobada** |
| 12 | Conservar exactamente los dos indicadores MIS formales definidos en el README. | **Aprobada** |

## Modelos cubiertos

Los siete modelos del alcance son `Cliente`, `Mascota`, `Producto`, `Movimiento`,
`ProveedoresAlternativos`, `Consulta` y `TratamientosConsulta`. La matriz
siguiente resume sus relaciones y políticas de borrado.

## Matriz de relaciones y `on_delete`

| Relación | Cardinalidad | `on_delete` | Motivo |
| :--- | :--- | :--- | :--- |
| `Mascota.cliente` | N:1 | `PROTECT` | No borrar un cliente con mascotas |
| `Consulta.mascota` | N:1 | `PROTECT` | Conservar el historial clínico |
| `Movimiento.producto` | N:1 | `PROTECT` | Conservar el kardex |
| `TratamientosConsulta.producto` | N:1 | `PROTECT` | Conservar la trazabilidad |
| `TratamientosConsulta.consulta` | N:1 | `PROTECT` | No borrar consultas con tratamientos |
| `Movimiento.consulta` | N:1 (opcional) | `PROTECT` | No borrar consultas con movimientos |
| `TratamientosConsulta.movimiento` | 1:1 (opcional) | `PROTECT` | No borrar movimientos vinculados |
| `ProveedoresAlternativos.producto` | N:1 | `CASCADE` | Las alternativas no existen sin el producto |

**Regla:** `PROTECT` en todas las relaciones históricas entre los siete modelos;
`CASCADE` solo en `ProveedoresAlternativos → Producto`. Las relaciones históricas
no se anulan al borrar: se protegen para no perder la trazabilidad.

> **`registrado_por` no forma parte de la matriz aprobada:** es una FK opcional
> hacia `auth.User`. Se mantiene `SET_NULL` como comportamiento previo y su
> política definitiva queda pendiente de ratificación del equipo.

## Restricciones de integridad acordadas

| Entidad | Restricción | Finalidad |
| :--- | :--- | :--- |
| `Cliente` | `codigo` único; `cedula` única | Identificación inequívoca |
| `Mascota` | `codigo` único; `peso >= 0` si está definido | Identificación y dato válido |
| `Producto` | `existencia >= 0`; `stock_minimo >= 0`; `costo >= 0`; `vida_util_dias >= 0` si está definido | Existencias y costos no negativos |
| `Movimiento` | `cantidad > 0`; coherencia `tipo` ↔ `consulta` | Kardex válido y trazable |
| `TratamientosConsulta` | `cantidad > 0`; `UniqueConstraint(consulta, producto)` | Un producto una sola vez por consulta |
| `ProveedoresAlternativos` | `precio_unitario >= 0`; `dias_entrega >= 1`; `pedido_minimo >= 1`; `UniqueConstraint(producto, nombre)` | Datos útiles para el DSS |

Las cantidades decimales (`DecimalField(..., 2)`) aplican a `existencia`,
`stock_minimo`, `Movimiento.cantidad` y `TratamientosConsulta.cantidad`; se usan
para admitir fracciones y evitar errores de redondeo. `stock_minimo` se alinea con
`existencia`; `pedido_minimo` se mantiene entero porque no se compara con
existencia y la decisión 10 no lo incluye.

## Validaciones en la capa de servicio

- **Generación de códigos:** después del `INSERT`, con la PK disponible, se
  asigna `CLI-{pk:03d}`, `MAS-{pk:03d}`, `PRO-{pk:03d}`, `CON-{pk:04d}` o
  `MOV-{pk:04d}` antes de confirmar la transacción.
- **Coherencia tratamiento ↔ movimiento:** si el tratamiento tiene movimiento,
  deben coincidir la consulta, el producto y la cantidad; el movimiento debe ser
  de tipo `salida`.
- **Coherencia movimiento ↔ consulta:** una entrada no lleva consulta; una salida
  siempre lleva consulta. La base de datos lo refuerza con un `CheckConstraint`.
- **Atomicidad:** la consulta, sus tratamientos, sus movimientos y el descuento de
  existencias se guardan en una sola transacción. Si algo falla, se revierte todo.
- **Descuento seguro:** actualización condicional `existencia >= cantidad`; si no
  afecta filas, se rechaza la operación.
- **Entrada inicial:** al crear un producto con existencia mayor a 0 se registra
  un movimiento de entrada por esa cantidad, sin consulta.
- **Vencimiento:** `fecha_caducidad < timezone.localdate()` con zona
  `America/Guayaquil`; la fecha igual a hoy no se considera vencida y un producto
  sin `fecha_caducidad` no se marca vencido por esta regla.
- **Borrado:** no se eliminan consultas, tratamientos ni movimientos desde la
  aplicación; las correcciones de inventario usan movimientos inversos.

## Consistencia con el README

Los dos indicadores MIS quedan exactamente como están definidos en el README:

1. **Consumo de productos:** unidades consumidas del producto ÷ total de unidades
   consumidas en el período, contando solo `Movimiento` de tipo `salida` con
   `consulta` no nula.
2. **Consultas por especialidad:** consultas de la especialidad ÷ total de
   consultas del período.

No se agregan otros indicadores.

## Puntos pendientes

Las decisiones de la tabla **Estado de las decisiones** están aprobadas. Los
siguientes puntos **no** están aprobados y se separan por tipo.

### Decisiones pendientes del equipo

- **Política de `registrado_por`:** se mantiene `SET_NULL` como comportamiento
  previo; no se aprobó cambiarla a `PROTECT`. Ratificar si debe conservarse así.
- **Criterio exacto del DSS para la vida útil:** está aprobado usar
  `vida_util_dias` y contemplar su ausencia, pero no se definió cómo comparar la
  vida útil con `dias_entrega`.
- **Catálogo de especialidades veterinarias:** no está definido en los documentos
  del proyecto. No se inventan valores; `Consulta.especialidad` queda como texto
  obligatorio y el MIS se calcula sobre el valor registrado.

### Pendientes de documentación e implementación

- **Texto original de la revisión de Leonardo:** no estaba en el repositorio al
  actualizar este documento. Debe anexarse cuando esté disponible.
- **Implementación:** los siete modelos, las migraciones, el admin, el comando de
  datos y las pruebas unitarias ya están implementados en la rama
  `feat/modelos-tps-base`. Quedan pendientes las vistas, los formularios, las
  plantillas, el MIS y el DSS.

## Revisión original

> Espacio reservado para anexar el texto original de la revisión técnica de
> Leonardo Cruz. No se reproduce aquí porque el archivo no estaba disponible en el
> repositorio al momento de esta actualización.

## Registro de cambios

| Fecha | Cambio | Responsable |
| :--- | :--- | :--- |
| 2 dic 2026 | Registro de las 12 decisiones aprobadas por el equipo, la matriz de relaciones y las restricciones de integridad | Equipo (revisión de Leonardo Cruz) |
| 2 dic 2026 | Nota de trazabilidad: el texto original de la revisión no estaba en el repositorio | Santiago Vásconez |
| 2 dic 2026 | Auditoría de coherencia: se separaron decisiones aprobadas de pendientes, se retiró `registrado_por` de la matriz aprobada y se aclaró que el criterio exacto del DSS no está definido | Santiago Vásconez |
| 7 dic 2026 | Implementación de los 7 modelos, migraciones, admin, comando `poblar_vetcore` y pruebas unitarias en `feat/modelos-tps-base`; se ajustó `dias_entrega` a `>= 1` en los documentos para que coincida con el modelo implementado | Santiago Vásconez |
