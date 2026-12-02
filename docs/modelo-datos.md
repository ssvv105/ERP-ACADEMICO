# Modelo de datos — VetCore ERP

**Responsable de esta adaptación:** Santiago Vásconez  
**Rama de trabajo:** `docs/modelo-datos-ajustado`  
**Persistencia:** MongoDB Atlas  
**Alcance:** 3 módulos y 5 colecciones de negocio.

## 1. Criterios de diseño

- Se utilizan cinco colecciones: `Clientes`, `Mascotas`, `Consultas`, `Productos` y `Movimientos`.
- MongoDB mantiene su `_id` como identificador interno. Además, cada documento tendrá un código legible para pruebas y sustentación (por ejemplo, `CLI-001`, `MAS-001`, `CON-0001`, `PRO-001`, `MOV-0001`).
- Las relaciones entre colecciones se representan mediante códigos de referencia explícitos.
- Los datos que normalmente se consultan junto con su documento principal se guardan como subdocumentos embebidos.
- No se crean colecciones independientes para usuarios, empleados, citas ni proveedores en esta entrega.

## 2. Colecciones

### 2.1 `Clientes` — módulo Clientes y mascotas

| Campo | Tipo sugerido | Regla / descripción |
|---|---|---|
| `_id` | ObjectId | Identificador interno de MongoDB. |
| `idCliente` | string | Código único, por ejemplo `CLI-001`. |
| `cedula` | string | Identificación del propietario; única cuando aplique. |
| `nombres` | string | Nombres y apellidos del propietario. |
| `telefono` | string | Teléfono de contacto. |
| `correo` | string | Correo electrónico; opcional si el negocio lo permite. |
| `direccion` | string | Dirección; opcional. |
| `estado` | string | Estado del registro, por ejemplo activo/inactivo. |

### 2.2 `Mascotas` — módulo Clientes y mascotas

| Campo | Tipo sugerido | Regla / descripción |
|---|---|---|
| `_id` | ObjectId | Identificador interno de MongoDB. |
| `idMascota` | string | Código único, por ejemplo `MAS-001`. |
| `idCliente` | string | Referencia a `Clientes.idCliente`; cada mascota tiene un propietario registrado. |
| `nombre` | string | Nombre de la mascota. |
| `especie` | string | Especie (perro, gato, etc.). |
| `raza` | string | Raza; puede ser desconocida o no aplicable. |
| `sexo` | string | Sexo de la mascota. |
| `fechaNacimiento` | date | Fecha de nacimiento, si se conoce. |
| `peso` | number | Peso registrado; opcional y sujeto a actualización. |
| `alergias` | array[string] | Alergias conocidas. |
| `condicionesCronicas` | array[string] | Condiciones crónicas conocidas. |
| `estado` | string | Estado del registro. |

### 2.3 `Consultas` — módulo Gestión médica

| Campo | Tipo sugerido | Regla / descripción |
|---|---|---|
| `_id` | ObjectId | Identificador interno de MongoDB. |
| `idConsulta` | string | Código único, por ejemplo `CON-0001`. |
| `idMascota` | string | Referencia a `Mascotas.idMascota`. |
| `veterinario` | string | Nombre o identificador de usuario Django del veterinario responsable; no requiere colección `Empleados`. |
| `especialidad` | string | Especialidad registrada para los reportes MIS. |
| `fecha` | date | Fecha y hora de la consulta. |
| `diagnostico` | string | Diagnóstico clínico. |
| `observaciones` | string | Notas adicionales; opcional. |
| `tratamientos` | array[object] | Tratamientos embebidos descritos abajo. |

Cada elemento de `tratamientos`:

| Campo | Tipo sugerido | Regla / descripción |
|---|---|---|
| `idProducto` | string | Referencia a `Productos.idProducto`. |
| `cantidad` | number | Cantidad aplicada; debe ser mayor que cero. |
| `indicaciones` | string | Indicaciones del tratamiento; opcional. |
| `idMovimiento` | string | Referencia al movimiento de salida generado por este tratamiento. |

La consulta contiene los tratamientos porque se muestran como parte del historial clínico de la mascota. Cada tratamiento conserva la referencia al movimiento de inventario que produjo.

### 2.4 `Productos` — módulo Inventario

| Campo | Tipo sugerido | Regla / descripción |
|---|---|---|
| `_id` | ObjectId | Identificador interno de MongoDB. |
| `idProducto` | string | Código único, por ejemplo `PRO-001`. |
| `nombre` | string | Nombre comercial o descripción del producto. |
| `tipo` | string | `medicamento`, `vacuna` o `insumo`. |
| `existencia` | number | Stock disponible; no puede ser negativo. |
| `stockMinimo` | number | Umbral para alertas y decisiones de reposición. |
| `fechaCaducidad` | date | Fecha de vencimiento cuando aplique; debe validarse antes de una salida clínica. |
| `activo` | boolean | Indica si el producto puede utilizarse. |
| `costo` | number | Costo unitario de referencia para inventario y DSS. |
| `proveedores` | array[object] | Alternativas de proveedor embebidas para la comparación DSS. |

Cada elemento de `proveedores` puede contener `nombre`, `precioUnitario`, `diasEntrega` y `pedidoMinimo`. Se mantiene embebido porque el alcance contempla comparar alternativas de abastecimiento, no desarrollar un módulo completo de compras.

### 2.5 `Movimientos` — módulo Inventario

| Campo | Tipo sugerido | Regla / descripción |
|---|---|---|
| `_id` | ObjectId | Identificador interno de MongoDB. |
| `idMovimiento` | string | Código único, por ejemplo `MOV-0001`. |
| `idProducto` | string | Referencia a `Productos.idProducto`. |
| `tipo` | string | `entrada` o `salida`. |
| `cantidad` | number | Cantidad movida; siempre mayor que cero. |
| `fecha` | date | Fecha y hora del movimiento. |
| `idConsulta` | string | Referencia opcional a `Consultas.idConsulta`; se informa en salidas originadas por tratamientos. |
| `responsable` | string | Usuario Django que registra el movimiento, cuando corresponda. |
| `observacion` | string | Motivo o detalle; opcional. |

La colección separada permite consultar el kardex por producto y por período sin hacer crecer indefinidamente el documento de producto.

## 3. Relaciones y trazabilidad

- `Clientes (1) → (N) Mascotas`, mediante `Mascotas.idCliente`.
- `Mascotas (1) → (N) Consultas`, mediante `Consultas.idMascota`.
- `Productos (1) → (N) Movimientos`, mediante `Movimientos.idProducto`.
- `Consultas (1) → (N) Movimientos`, mediante `Movimientos.idConsulta` para salidas originadas por tratamientos.
- `Consultas.tratamientos[].idMovimiento` permite volver desde cada tratamiento al movimiento que generó.

**Trazabilidad bidireccional:** desde una consulta se identifican los movimientos de sus tratamientos; desde un movimiento de salida se identifica la consulta que lo originó.

## 4. Reglas de negocio del TPS

Al registrar una consulta con tratamientos, el sistema debe validar cada producto antes de confirmar la operación:

1. La cantidad solicitada debe ser mayor que cero.
2. El producto debe existir y estar activo.
3. El producto no debe estar vencido, cuando tenga fecha de caducidad.
4. La existencia debe ser suficiente.
5. Si todas las validaciones son correctas, se guarda la consulta, se registra un movimiento de salida por cada producto aplicado y se actualiza la existencia.
6. Si una validación falla, no se debe guardar parcialmente la consulta ni modificar el inventario. La operación debe ejecutarse de forma atómica o con un mecanismo de compensación que garantice ese resultado.

Las entradas de inventario crean movimientos de tipo `entrada` y aumentan la existencia. Las salidas disminuyen la existencia.

## 5. Datos para los indicadores MIS

El modelo conserva los campos necesarios para las dos áreas de información gerencial acordadas:

### Área de inventario
- Consumo por producto: suma de cantidades de movimientos de tipo `salida` agrupadas por producto y período.
- Cobertura de stock: existencia actual dividida para el consumo diario promedio del período analizado. Si no existe consumo, mostrar “sin consumo”.

### Área de gestión médica
- Consultas por especialidad: conteo de documentos de `Consultas` agrupado por `especialidad` y período.
- Consultas por día de la semana: conteo de documentos de `Consultas` agrupado por día de la semana y período.

Estas cuatro medidas se presentan como dos áreas o grupos de indicadores (inventario y actividad médica), para mantener alineación con la rúbrica que solicita dos indicadores MIS y, a la vez, incluir los dos enfoques seleccionados por el equipo.

## 6. Decisiones de alcance

| Elemento | Decisión | Justificación |
|---|---|---|
| Usuarios | Autenticación integrada de Django | Evita duplicar credenciales y roles en una colección propia. |
| Empleados | No se crea colección | El responsable se identifica mediante el usuario Django y el campo `veterinario` en la consulta. |
| Citas | Fuera del alcance actual | La entrega prioriza consultas médicas e inventario; no se programa agenda. |
| Proveedores | Subdocumentos en `Productos` | Suficiente para comparar alternativas del DSS sin implementar compras. |
| Tratamientos | Subdocumentos en `Consultas` | Se consultan junto con el historial médico. |
| Movimientos | Colección independiente | Mantiene historial de kardex y trazabilidad de entradas y salidas. |

## 7. Consideraciones de implementación

- Los códigos legibles deben tener una restricción de unicidad.
- Los campos de cantidad y existencia deben validarse en la lógica de negocio; no aceptar valores negativos.
- Las fechas deben almacenarse como fechas BSON y mostrarse con una zona horaria coherente.
- Los cambios de consulta, movimientos y existencias deben mantenerse consistentes ante errores.
- Los nombres de campos podrán adaptarse a la convención de código que adopte el equipo, sin alterar las relaciones ni las reglas de negocio.

---
**Historial de cambios**

| Fecha | Cambio | Responsable |
|---|---|---|
| 1 dic 2026 | Adaptación del modelo de ocho a cinco colecciones, relaciones, reglas TPS y datos para MIS | Santiago Vásconez |
