## Alcance de la entrega

Para esta entrega se desarrollan cuatro módulos, con dos niveles de profundidad. Los módulos completos sostienen el flujo integrado que se demuestra en la sustentación. Los básicos dan el apoyo necesario.

| Módulo | Nivel | Operaciones |
|---|---|---|
| **Gestión médica y agenda** | Completo | Programar citas, registrar consultas y tratamientos, consultar historial. Incluye las consultas para los indicadores del MIS. |
| **Inventario y almacén** | Completo | Registrar productos, registrar entradas, consultar existencias y movimientos (kardex). |
| **Clientes y mascotas** | Básico | Registrar y consultar propietarios y mascotas. |


Los demás módulos del proyecto original (compras y proveedores, finanzas y contabilidad) quedan fuera de esta entrega y se plantean como ampliaciones futuras.

## Tecnologías

- Django (Python)
- MongoDB (persistencia)
- Bootstrap (interfaz)

## Flujo integrado (TPS)

1. El veterinario selecciona una mascota y registra una consulta, atendiendo una cita programada.
2. Agrega un tratamiento: un medicamento o vacuna del inventario y su cantidad.
3. El sistema valida las reglas del negocio: cantidad mayor a 0, producto activo, no vencido y con stock suficiente.
4. Si es válido, guarda la consulta, registra un movimiento de salida de inventario enlazado a la consulta y descuenta la existencia.
5. **Excepción:** si el producto no tiene stock suficiente o está vencido, la operación se rechaza, se muestra el motivo y no se modifica el inventario.

Datos compartidos entre módulos: `idMascota`, `idConsulta`, `idProducto` e `idMovimiento`.

## Información gerencial (MIS)

| Indicador | Fórmula | Período | Pregunta de gestión |
|---|---|---|---|
| Consultas por especialidad | Consultas de la especialidad ÷ total de consultas | Mensual | ¿Qué especialidades tienen más demanda? |
| Consultas por día de la semana | Consultas del día ÷ semanas del período | Últimos 30 días | ¿Qué días hay más carga y cómo organizar turnos? |

## Apoyo a decisiones (DSS)

- **Decisión:** cómo reponer un medicamento el próximo mes.
- **Alternativas:** Proveedor A (más barato, entrega lenta) vs. Proveedor B (más caro, entrega rápida).
- **Datos del ERP:** consumo registrado por las consultas, existencia y stock mínimo.
- **Restricciones:** presupuesto y vida útil del producto.
- **Variación de un supuesto:** aumento de la demanda en 30 %, y cómo cambia la recomendación.

## Análisis del sistema de información

_Pendiente: problema, usuarios, necesidades de información, justificación del ERP y seguimiento de un dato desde el TPS hasta el MIS y el DSS._

## BPMN y modelo de datos

- BPMN: _pendiente (carpeta `docs/`)_
- Modelo de datos: [docs/modelo-datos.md](docs/modelo-datos.md) (carpeta `docs/`)
  - **Enfoque para los 3 módulos:** estructura diseñada en MongoDB para respaldar **Gestión médica y agenda** (`Citas`, `Consultas`), **Inventario y almacén** (`Productos`, `Movimientos`) y **Clientes y mascotas** (`Clientes`, `Mascotas`), manteniendo códigos legibles (`CLI-001`, `MAS-001`, `CIT-001`, `CON-001`, `PRO-001`, `MOV-001`).
  - **Trazabilidad entre módulos:** vinculación bidireccional mediante `idConsulta` en `Movimientos` e `idMovimiento` dentro de `Consultas.tratamientos[]`, compartiendo `idMascota` e `idProducto` en el flujo TPS.
  - **Estructura documental:** `tratamientos` embebido en `Consultas`, `proveedores` embebido en `Productos` para el DSS y `Movimientos` en colección aparte para kardex e historial sin saturar productos; vacunas y desparasitaciones gestionadas como `Productos` aplicados en consultas.

## Instrucciones de ejecución y datos de prueba

_Pendiente: pasos para ejecutar el proyecto, un caso válido y una excepción, con el resultado esperado de cada uno._

## Equipo y aportes

| Integrante | Rol | Tareas asignadas | Aporte | Evidencia |
|---|---|---|---|---|
| Santiago Vásconez | Administrador | Repositorio y ramas, modelo de datos, base visual, README | _pendiente_ | _enlace_ |
| Henry Ariel Ramírez | Programador | Módulos y TPS en Django | _pendiente_ | _enlace_ |
| Leonardo Cruz | Supervisor | Revisión e integración del trabajo | _pendiente_ | _enlace_ |

**Revisión e integración:** los cambios se suben en ramas por integrante, se revisan mediante Pull Request y se integran en `dev`. `main` queda como rama estable de entrega.