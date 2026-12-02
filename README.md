# VetCore ERP
### Sistema de gestión para clínicas veterinarias

> Proyecto final de **Fundamentos de Sistemas de Información** — PUCE
> Docente: Mgtr. Sebastián Felipe Tamayo Proaño
> **Sustentación:** miércoles 9 de diciembre de 2026 · **Entrega final:** viernes 11 de diciembre de 2026, 09h00

---

## 1. Sobre el proyecto

**VetCore ERP** es un ERP para clínicas veterinarias desarrollado en **Django** con persistencia en **MongoDB**. Integra la atención médica con el inventario: cuando un veterinario aplica un medicamento o una vacuna en una consulta, el stock se descuenta en el inventario y el movimiento queda enlazado a la consulta que lo originó.

**Problema que resuelve:** en una clínica, la atención médica y el control de medicamentos suelen manejarse por separado. Eso produce stock que no coincide con lo que realmente se usó, medicamentos que se agotan sin aviso y compras decididas sin datos.

## 2. Alcance de la entrega

| Módulo | Nivel | Operaciones |
|---|---|---|
| **Gestión médica** | Completo | Registrar consultas con sus tratamientos (medicamento o vacuna + cantidad) y consultar el historial de una mascota. |
| **Inventario** | Completo | Registrar productos, registrar entradas de stock, consultar existencias y kardex (movimientos). |
| **Clientes y mascotas** | Básico | Registrar y consultar propietarios y sus mascotas (datos base para las consultas). |

Fuera de esta entrega (ampliaciones futuras): agenda y citas, compras, finanzas y gestión administrativa propia. Los usuarios se manejan con el sistema de autenticación que ya incluye Django.

## 3. Flujo integrado (TPS)

**Responsables:** Veterinario, Encargado de inventario y el Sistema.

**Caso válido**
1. El veterinario selecciona una mascota y registra una consulta.
2. Agrega un tratamiento: un producto del inventario (medicamento o vacuna) y su cantidad.
3. El sistema valida las reglas del negocio:
   - la cantidad es mayor a 0,
   - el producto está activo,
   - el producto no está vencido,
   - hay stock suficiente.
4. Si todo es válido: guarda la consulta, crea un **movimiento de salida** con el `idConsulta` que lo originó y descuenta la existencia del producto.
5. Muestra un mensaje de confirmación.

**Excepción:** si el stock es insuficiente o el producto está vencido, la operación se rechaza, se muestra el motivo y **no se guarda ni se descuenta nada**.

**Efecto verificable entre módulos:** en Inventario baja la existencia y el kardex muestra el movimiento enlazado a la consulta.

## 4. Información gerencial (MIS)

Para combinar los dos enfoques elegidos por el equipo sin perder la estructura de la rúbrica, se organizan los indicadores en dos áreas: inventario y actividad médica. Cada área contiene dos métricas complementarias.

| Área / métrica | Fórmula | Período | Pregunta de gestión |
|---|---|---|---|
| **Inventario — Consumo por producto** | Suma de cantidades de movimientos de tipo salida, agrupadas por producto | Mensual | ¿Qué medicamentos y vacunas se consumen más? |
| **Inventario — Cobertura de stock** | Existencia actual ÷ consumo diario promedio (si no hay consumo: “sin consumo”) | Últimos 30 días | ¿Para cuántos días alcanza el stock actual? |
| **Actividad médica — Consultas por especialidad** | Conteo de consultas agrupadas por especialidad | Mensual | ¿Qué especialidades concentran más consultas? |
| **Actividad médica — Consultas por día** | Conteo de consultas agrupadas por día de la semana | Mensual | ¿Qué días de la semana tienen mayor demanda? |

La rúbrica solicita dos indicadores MIS; se presentarán como dos áreas de análisis (inventario y actividad médica), con dos métricas de apoyo cada una.

## 5. Apoyo a decisiones (DSS)

- **Decisión:** cómo reponer un medicamento para el próximo mes.
- **Alternativas:** Proveedor A (más barato, entrega lenta, pedido mínimo grande) vs. Proveedor B (más caro, entrega rápida).
- **Datos del ERP:** consumo diario promedio (del TPS), existencia actual y stock mínimo.
- **Restricciones:** presupuesto disponible y vida útil del producto.
- **Comparación:** costo total y riesgo de quedarse sin stock mientras llega el pedido.
- **Supuesto que se varía:** la demanda sube un 30 % → se muestra cómo cambia la recomendación.

## 6. Modelo de datos (resumen)

Cinco colecciones en MongoDB:

| Colección | Módulo | Campos principales |
|---|---|---|
| `Clientes` | Clientes y mascotas | código, cédula, nombres, teléfono, correo |
| `Mascotas` | Clientes y mascotas | código, idCliente, nombre, especie, raza, fecha de nacimiento |
| `Consultas` | Gestión médica | código, idMascota, veterinario, especialidad, fecha, diagnóstico, tratamientos embebidos |
| `Productos` | Inventario | código, nombre, tipo, existencia, stock mínimo, caducidad, activo, proveedores embebidos |
| `Movimientos` | Inventario | código, idProducto, tipo (entrada / salida), cantidad, fecha, idConsulta |

**Trazabilidad en los dos sentidos:** `Movimientos.idConsulta` indica qué consulta originó la salida, y `Consultas.tratamientos[].idMovimiento` indica qué movimiento generó cada tratamiento.

El detalle de campos, relaciones, reglas del TPS y decisiones de diseño se encuentra en [`docs/modelo-datos.md`](docs/modelo-datos.md). El BPMN va en `docs/bpmn` *(pendiente)*.

## 7. Tecnologías

| Herramienta | Versión |
|---|---|
| Python | 3.12 o superior (el equipo usa 3.14) |
| Django | 6.1 |
| django-mongodb-backend | 6.1 |
| MongoDB | Atlas (en la nube) |
| Bootstrap | 5 (interfaz) |

## 8. Cómo trabajamos en GitHub

1. **Nadie trabaja directo en `main` ni en `dev`.**
   - `main` = versión estable para la entrega.
   - `dev` = donde se junta el trabajo de todos.
2. **Una rama por tarea**, creada desde el `dev` más reciente:
   ```bash
   git checkout dev
   git pull origin dev
   git checkout -b feat/nombre-de-la-tarea
   ```
3. Se hacen commits pequeños con mensajes claros y se sube la rama:
   ```bash
   git push -u origin feat/nombre-de-la-tarea
   ```
4. Se abre un **Pull Request hacia `dev`**. **Leonardo (Supervisor)** revisa el cambio y lo aprueba antes de fusionarlo. Cada PR queda como evidencia de qué se hizo, cuándo y quién lo integró.
5. Al final, cuando `dev` está estable, se fusiona `dev` → `main`.

**Nombres de ramas:** `feat/...` para funcionalidades, `docs/...` para documentación, `fix/...` para correcciones.

## 9. Plan de trabajo

| Fecha | Tarea | Rama | Responsable |
|---|---|---|---|
| Lun 30 nov | Plan del proyecto en este README | `docs/readme-plan` | Henry |
| Mar 1 dic | Modelo de datos y diagrama | `docs/modelo-datos` | Henry |
| Mar 1 – Mié 2 dic | Diagrama BPMN (responsables, decisión y excepción) | `docs/bpmn` | Leonardo |
| Mié 2 dic | Proyecto Django base y conexión a MongoDB Atlas | `feat/django-base` | Henry |
| Jue 3 dic | Clientes, mascotas e inventario | `feat/clientes-inventario` | Henry |
| Vie 4 dic | Consulta médica, TPS y excepción | `feat/consulta-tps` | Henry |
| Sáb 5 dic | MIS (2 áreas de análisis) y DSS | `feat/mis-dss` | Henry |
| Dom 6 dic | Interfaz Bootstrap y mensajes | `feat/interfaz` | Henry |
| Dom 6 dic | Datos de prueba (caso válido y excepción) | `feat/datos-prueba` | Santiago |
| Lun 7 dic | README final, documento Word y merge `dev` → `main` | `docs/readme-final` | Santiago + Henry |
| Mar 8 dic | Ensayo de la sustentación | — | Todos |
| **Mié 9 dic** | **Sustentación** | — | Todos |
| Vie 11 dic, 09h00 | Entrega final | — | Todos |

Tareas permanentes: **Santiago** administra el repositorio y protege `main`; **Leonardo** revisa los Pull Requests.

## 10. Lista de verificación (rúbrica)

- [ ] Análisis del sistema de información: problema, usuarios, justificación del ERP, TPS → MIS → DSS (20)
- [ ] BPMN con responsables, decisión y excepción, y modelo de datos (15)
- [ ] Dos módulos con operaciones propias, efecto entre módulos y trazabilidad (20)
- [ ] MIS: dos indicadores/áreas con fórmula, período y pregunta (10)
- [ ] DSS: decisión, alternativas con datos y variación de un supuesto (10)
- [ ] Persistencia en MongoDB desde Django (10)
- [ ] Gestión del equipo: roles, aportes verificables, revisión (5)
- [ ] Interfaz: navegación, pantallas legibles, mensajes (5)
- [ ] Caso válido y excepción demostrados, ejecución reproducible (5)

## 11. Registro de cambios

| Fecha | Cambio | Responsable | Evidencia |
|---|---|---|---|
| 30 nov 2026 | Plan inicial del proyecto, alcance, TPS, MIS y DSS | Henry Ariel Ramírez | PR #1 |
| 1 dic 2026 | Adaptación del modelo de datos a cinco colecciones; actualización de relaciones, reglas TPS y métricas MIS | **Santiago Vásconez** | PR de `docs/modelo-datos-ajustado` (pendiente de revisión) |

## 12. Pendiente para la entrega final

- Análisis del sistema de información
- Instrucciones de ejecución
- Datos de prueba con el resultado esperado
- Enlaces a la evidencia de cada integrante

## 13. Equipo

| Integrante | Rol | Tareas | Aporte | Evidencia |
|---|---|---|---|---|
| Santiago Vásconez | Administrador | Repositorio, protección de `main`, datos de prueba, README final, documento Word | *pendiente* | *enlace* |
| Henry Ariel Ramírez | Programador | Modelo de datos, proyecto Django, módulos, TPS, MIS, DSS, interfaz | *pendiente* | *enlace* |
| Leonardo Cruz | Supervisor | Diagrama BPMN y revisión de Pull Requests | *pendiente* | *enlace* |
