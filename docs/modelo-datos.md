# Modelo de Datos — VetCore ERP (IntegraSoft)

## Persistencia y convenciones de identificadores
* **Motor:** MongoDB (8 colecciones).
* **Identificadores legibles:** además del `_id` interno de MongoDB, cada entidad usa un código legible para pruebas y sustentación (`EMP-001`, `USR-001`, `CLI-001`, `MAS-001`, `CIT-001`, `CON-001`, `PRO-001`, `MOV-001`).

## Colecciones por módulo (4 módulos)
| Módulo | Colección | Campos principales |
| :--- | :--- | :--- |
| Administrativa | `Empleados` | `idEmpleado`, `nombres`, `cargo`, `especialidad` (solo veterinarios), `estado` |
| Administrativa | `Usuarios` | `idUsuario`, `idEmpleado`, `nombre_usuario`, `password_hash`, `rol` (`Veterinario`, `Recepcionista`, `Encargado de inventario`, `Administrador`) |
| Clientes y mascotas | `Clientes` | `idCliente`, `cedula`, `nombres`, `telefono`, `correo`, `direccion` |
| Clientes y mascotas | `Mascotas` | `idMascota`, `idCliente`, `nombre`, `especie`, `raza`, `sexo`, `fecha_nacimiento`, `peso`, `alergias`, `condiciones_cronicas`, `estado` |
| Médica y agenda | `Citas` | `idCita`, `idMascota`, `idEmpleado` (veterinario), `fecha_hora`, `motivo`, `estado` (`programada`, `atendida`, `cancelada`) |
| Médica y agenda | `Consultas` | `idConsulta`, `idCita`, `idMascota`, `idEmpleado`, `fecha`, `especialidad`, `diagnostico`, `tratamientos` |
| Inventario | `Productos` | `idProducto`, `nombre`, `tipo` (`medicamento`, `vacuna`, `insumo`), `existencia`, `stock_minimo`, `fecha_caducidad`, `costo`, `proveedores` |
| Inventario | `Movimientos` | `idMovimiento`, `idProducto`, `tipo` (`entrada`, `salida`), `cantidad`, `fecha`, `idConsulta`, `idEmpleado` |

## Relaciones y trazabilidad
* `Clientes` (1) ──── (N) `Mascotas` (vía `idCliente`)
* `Mascotas` (1) ──── (N) `Citas` (1) ──── (1) `Consultas` (vía `idMascota` e `idCita`)
* `Empleados` (1) ──── (N) `Citas` / `Consultas` / `Movimientos` (vía `idEmpleado`)
* `Empleados` (1) ──── (1) `Usuarios` (vía `idEmpleado`)
* `Productos` (1) ──── (N) `Movimientos` (vía `idProducto`)
* `Consultas` (1) ──── (N) `Movimientos` (trazabilidad bidireccional: `Movimientos.idConsulta` apunta a la consulta que originó la salida, y `Consultas.tratamientos[].idMovimiento` registra el movimiento generado por cada tratamiento).

## Decisiones de diseño (Embebido vs. Referenciado)
* **`tratamientos` dentro de `Consultas` (embebido):** cada ítem contiene `idProducto`, `cantidad` e `idMovimiento`; se consulta siempre junto con la consulta y no requiere colección independiente.
* **`proveedores` dentro de `Productos` (embebido):** cada proveedor incluye `nombre`, `precio_unitario`, `dias_entrega` y `pedido_minimo`, alimentando la comparación de alternativas del DSS sin crear un módulo separado de compras.
* **`Movimientos` en colección separada (referenciado):** evita que crezca indefinidamente el documento de `Productos` y permite consultar kardex y rangos de fecha con agilidad.
* **Vacunas y desparasitaciones:** se modelan como `Productos` (`tipo: "vacuna"` o `"insumo"`) aplicados dentro de `Consultas`, obteniendo el historial clínico de la mascota desde sus consultas.