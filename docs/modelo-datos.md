# Modelo de datos — VetCore ERP

**Responsable de esta adaptación:** Santiago Vásconez  
**Persistencia inicial:** SQLite mediante el ORM de Django  
**Alcance:** tres aplicaciones y cinco entidades principales, con dos tablas auxiliares normalizadas.

## 1. Criterios de diseño

- Se mantienen cinco entidades principales: `Clientes`, `Mascotas`, `Consultas`, `Productos` y `Movimientos`.
- Cada entidad dispone de un código legible y único: `idCliente`, `idMascota`, `idConsulta`, `idProducto` e `idMovimiento`.
- Las relaciones se implementan mediante claves foráneas de Django, no mediante referencias de texto sin integridad referencial.
- Los tratamientos y proveedores alternativos se almacenan en tablas auxiliares porque SQLite es una base relacional.
- No se crean entidades independientes para usuarios, empleados ni citas. Se utiliza la autenticación integrada de Django y se excluye la agenda del alcance actual.

## 2. Entidades principales

### 2.1 Clientes — aplicación `clientes`

| Campo | Tipo Django | Regla / descripción |
|---|---|---|
| `idCliente` | CharField | Código único generado por el sistema. |
| `cedula` | CharField | Identificación del propietario; opcional en el registro. |
| `nombres` | CharField | Nombres y apellidos. |
| `telefono` | CharField | Teléfono de contacto. |
| `correo` | EmailField | Correo electrónico opcional. |
| `direccion` | CharField | Dirección opcional. |
| `estado` | CharField | Estado del registro, activo o inactivo. |

### 2.2 Mascotas — aplicación `clientes`

| Campo | Tipo Django | Regla / descripción |
|---|---|---|
| `idMascota` | CharField | Código único generado por el sistema. |
| `cliente` | ForeignKey | Relación obligatoria con `Clientes.idCliente`. |
| `nombre` | CharField | Nombre de la mascota. |
| `especie` | CharField | Especie (perro, gato, etc.). |
| `raza` | CharField | Raza; opcional. |
| `sexo` | CharField | Sexo de la mascota; opcional. |
| `fechaNacimiento` | DateField | Fecha de nacimiento; opcional. |
| `peso` | DecimalField | Peso registrado; opcional. |
| `alergias` | JSONField | Lista de alergias conocidas. |
| `condicionesCronicas` | JSONField | Lista de condiciones crónicas conocidas. |
| `estado` | CharField | Estado del registro. |

### 2.3 Consultas — aplicación `medicina`

| Campo | Tipo Django | Regla / descripción |
|---|---|---|
| `idConsulta` | CharField | Código único generado por el sistema. |
| `mascota` | ForeignKey | Relación obligatoria con `Mascotas.idMascota`. |
| `veterinario` | CharField | Nombre o identificador del veterinario responsable. |
| `especialidad` | CharField | Especialidad utilizada para el indicador MIS. |
| `fecha` | DateTimeField | Fecha y hora de la consulta. |
| `diagnostico` | TextField | Diagnóstico clínico obligatorio. |
| `observaciones` | TextField | Notas adicionales opcionales. |

Los tratamientos se guardan en la tabla auxiliar `TratamientosConsulta`, descrita en la sección 3.

### 2.4 Productos — aplicación `inventario`

| Campo | Tipo Django | Regla / descripción |
|---|---|---|
| `idProducto` | CharField | Código único generado por el sistema. |
| `nombre` | CharField | Nombre o descripción del producto. |
| `tipo` | CharField | Medicamento, vacuna o insumo. |
| `existencia` | DecimalField | Stock disponible; no puede ser negativo. |
| `stockMinimo` | DecimalField | Umbral para alertas y reposición; no negativo. |
| `fechaCaducidad` | DateField | Fecha de vencimiento cuando aplique. |
| `activo` | BooleanField | Indica si el producto puede utilizarse. |
| `costo` | DecimalField | Costo unitario de referencia para inventario y DSS. |

Los proveedores alternativos se guardan en la tabla auxiliar `ProveedoresAlternativos`.

### 2.5 Movimientos — aplicación `inventario`

| Campo | Tipo Django | Regla / descripción |
|---|---|---|
| `idMovimiento` | CharField | Código único generado por el sistema. |
| `producto` | ForeignKey | Relación obligatoria con `Productos.idProducto`. |
| `tipo` | CharField | Entrada o salida. |
| `cantidad` | DecimalField | Cantidad movida; siempre mayor que cero. |
| `fecha` | DateTimeField | Fecha y hora del movimiento. |
| `consulta` | ForeignKey | Relación opcional con `Consultas.idConsulta`; se utiliza en salidas originadas por tratamientos. |
| `responsable` | CharField | Usuario o persona responsable del movimiento. |
| `observacion` | CharField | Motivo o detalle opcional. |

La tabla independiente permite consultar el kardex por producto y período sin perder el historial.

## 3. Tablas auxiliares normalizadas

### 3.1 TratamientosConsulta — aplicación `medicina`

| Campo | Tipo Django | Regla / descripción |
|---|---|---|
| `consulta` | ForeignKey | Consulta a la que pertenece el tratamiento. |
| `producto` | ForeignKey | Producto utilizado. |
| `cantidad` | DecimalField | Cantidad aplicada; mayor que cero. |
| `indicaciones` | CharField | Indicaciones opcionales. |
| `movimiento` | OneToOneField | Movimiento de salida generado por este tratamiento. |

Esta tabla reemplaza los tratamientos embebidos. Permite consultar el historial clínico y mantener una relación verificable con el movimiento de inventario correspondiente.

### 3.2 ProveedoresAlternativos — aplicación `inventario`

| Campo | Tipo Django | Regla / descripción |
|---|---|---|
| `producto` | ForeignKey | Producto al que ofrece alternativa el proveedor. |
| `nombre` | CharField | Nombre del proveedor. |
| `precioUnitario` | DecimalField | Precio unitario ofertado. |
| `diasEntrega` | PositiveIntegerField | Plazo estimado de entrega. |
| `pedidoMinimo` | PositiveIntegerField | Cantidad mínima de compra. |

Esta tabla permite comparar al menos dos alternativas de proveedor en el DSS sin desarrollar un módulo completo de compras.

## 4. Relaciones y trazabilidad

- `Clientes (1) → (N) Mascotas`, mediante `Mascota.cliente`.
- `Mascotas (1) → (N) Consultas`, mediante `Consulta.mascota`.
- `Productos (1) → (N) Movimientos`, mediante `Movimiento.producto`.
- `Consultas (1) → (N) Movimientos`, mediante `Movimiento.consulta`.
- `Consultas (1) → (N) TratamientosConsulta`.
- `Productos (1) → (N) TratamientosConsulta`.
- Cada `TratamientosConsulta` se relaciona con un único `Movimiento` mediante `movimiento`.
- `Productos (1) → (N) ProveedoresAlternativos`.

**Trazabilidad bidireccional:** desde una consulta se identifican sus tratamientos y movimientos de salida; desde un movimiento se identifica la consulta que lo originó.

## 5. Reglas de negocio del TPS

Al registrar una consulta con tratamientos, el sistema debe validar:

1. La mascota debe existir y estar activa.
2. El diagnóstico es obligatorio.
3. Cada tratamiento debe indicar un producto existente.
4. La cantidad solicitada debe ser mayor que cero.
5. El producto debe estar activo y no debe estar vencido, cuando tenga fecha de caducidad.
6. La existencia debe ser suficiente para cubrir la cantidad solicitada.
7. Si todo es válido, se guarda la consulta, se registra cada tratamiento, se crea un movimiento de salida y se descuenta la existencia.
8. Si una validación falla, no se debe guardar parcialmente la consulta ni modificar el inventario.

Las operaciones se ejecutan con `django.db.transaction.atomic`, de forma que los cambios se confirman juntos o se revierten juntos.

Las entradas de inventario aumentan la existencia y crean un movimiento de tipo `entrada`. Las salidas disminuyen la existencia y crean un movimiento de tipo `salida`.

## 6. Datos para los dos indicadores MIS

| Indicador | Fórmula | Período | Pregunta de gestión |
|---|---|---|---|
| Consumo de inventario por producto | Suma de cantidades de movimientos de tipo salida, agrupadas por producto | Mensual | ¿Qué productos tienen mayor consumo? |
| Consultas por especialidad | Conteo de consultas agrupadas por especialidad | Mensual | ¿Qué especialidades concentran más consultas? |

## 7. Decisiones de alcance

| Elemento | Decisión | Justificación |
|---|---|---|
| Usuarios | Autenticación integrada de Django | Evita duplicar credenciales y permisos. |
| Empleados | No se crea entidad independiente | El responsable se identifica con el usuario o nombre registrado en la consulta. |
| Citas | Fuera del alcance actual | La entrega prioriza consultas médicas e inventario. |
| Proveedores | Tabla auxiliar relacionada con Productos | Permite comparar alternativas para el DSS. |
| Tratamientos | Tabla auxiliar relacionada con Consultas, Productos y Movimientos | Mantiene normalización y trazabilidad. |
| Movimientos | Entidad independiente | Conserva el kardex de entradas y salidas. |

## 8. Consideraciones de implementación

- Los códigos legibles deben tener restricción de unicidad.
- Las claves foráneas mantienen la integridad de las relaciones.
- Las cantidades y existencias deben validarse para impedir valores negativos o iguales a cero donde no corresponda.
- Los cambios de consulta, tratamientos, movimientos y existencias deben mantenerse consistentes ante errores.
- Los nombres de los atributos podrán ajustarse a las convenciones del código, sin alterar las relaciones ni las reglas de negocio.

---

**Historial de cambios**

| Fecha | Cambio | Responsable |
|---|---|---|
| 1 dic 2026 | Adaptación del modelo a cinco entidades principales y definición de relaciones, reglas TPS y datos MIS | Santiago Vásconez |
| 2 dic 2026 | Adaptación del modelo documental a Django + SQLite y normalización de tratamientos y proveedores | Santiago Vásconez |
