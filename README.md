# VetCore ERP
### Sistema de gestión para clínicas veterinarias

> Proyecto final de **Fundamentos de Sistemas de Información** — PUCE  
> Docente: Mgtr. Sebastián Felipe Tamayo Proaño  
> **Sustentación:** miércoles 9 de diciembre de 2026 · **Entrega final:** viernes 11 de diciembre de 2026, 09h00

---

## 1. Sobre el proyecto

**VetCore ERP** es un ERP para clínicas veterinarias desarrollado con **Django**. Su primera versión utiliza **SQLite** para persistir la información. Integra la atención médica con el inventario: cuando un veterinario registra un tratamiento en una consulta, el sistema descuenta los productos utilizados y registra el movimiento asociado.

**Problema que resuelve:** la atención médica y el control de medicamentos pueden manejarse por separado, provocando diferencias de stock, agotamientos imprevistos y decisiones de compra sin datos integrados.

## 2. Alcance de la entrega

| Módulo | Nivel | Operaciones |
|---|---|---|
| **Gestión médica** | Completo | Registrar consultas con tratamientos y consultar el historial de mascotas. |
| **Inventario** | Completo | Registrar productos y entradas, consultar existencias y kardex. |
| **Clientes y mascotas** | Básico | Registrar y consultar propietarios y mascotas. |

Fuera de esta entrega: agenda y citas, compras, finanzas y gestión administrativa propia. Los usuarios se manejan con la autenticación integrada de Django.

## 3. Flujo integrado (TPS)

1. El veterinario selecciona una mascota y registra una consulta.
2. Agrega los productos y cantidades utilizados como tratamiento.
3. El sistema valida que la mascota esté activa, que el diagnóstico exista y que cada producto esté activo, no caducado y tenga existencias suficientes.
4. Si todo es válido, guarda la consulta, registra los tratamientos, crea movimientos de salida enlazados y descuenta las existencias.
5. Si alguna validación falla, se cancela toda la operación sin guardar cambios parciales.

**Efecto verificable entre módulos:** la existencia del producto disminuye y el kardex registra la salida vinculada con la consulta que la originó.

## 4. Información gerencial (MIS)

Se implementarán exactamente dos indicadores principales:

| Indicador | Fórmula | Período | Pregunta de gestión |
|---|---|---|---|
| Consumo de inventario por producto | Suma de cantidades de movimientos de tipo salida, agrupadas por producto | Mensual | ¿Qué productos tienen mayor consumo? |
| Consultas por especialidad | Conteo de consultas agrupadas por especialidad | Mensual | ¿Qué especialidades concentran más consultas? |

## 5. Apoyo a decisiones (DSS)

La decisión consiste en seleccionar una alternativa de proveedor para reponer un producto. Se comparan al menos dos proveedores según precio unitario, plazo de entrega y pedido mínimo. El análisis considera existencias, stock mínimo, consumo histórico, presupuesto y caducidad. También se evalúa cómo cambia la recomendación si la demanda aumenta un 30 %.

## 6. Modelo de datos

Se conservan cinco entidades principales:

- `Clientes`
- `Mascotas`
- `Consultas`
- `Productos`
- `Movimientos`

Por tratarse de una base relacional, los detalles se normalizan en dos tablas auxiliares: `TratamientosConsulta` y `ProveedoresAlternativos`. Las relaciones se implementan mediante claves foráneas para mantener integridad y trazabilidad.

- [Modelo de datos aprobado](docs/modelo-datos.md)
- [Implementación técnica y guía de ejecución](docs/implementacion.md)

## 7. Tecnologías

| Herramienta | Uso |
|---|---|
| Python | Lenguaje de programación |
| Django 6.1 | Framework web y ORM |
| SQLite | Persistencia inicial |
| Bootstrap 5 | Interfaz planificada |

**Nota sobre persistencia:** la rúbrica asigna mayor puntaje a MongoDB conectado desde Django. Se prioriza completar y probar primero el ERP con SQLite; la migración a MongoDB queda como mejora condicionada al tiempo disponible.

## 8. Flujo de trabajo Git

- `main`: versión estable; no se trabaja directamente.
- `dev`: integración del equipo; no se trabaja directamente.
- Una rama por tarea, creada desde el último `dev`.
- Pull Requests hacia `dev`, revisados por Leonardo antes de fusionarse.
- Al finalizar, integración de `dev` hacia `main`.

## 9. Plan de trabajo

| Fecha | Tarea | Responsable |
|---|---|---|
| 30 nov | Plan inicial, alcance, TPS, MIS y DSS | Henry |
| 1 dic | Adaptación del modelo de cinco entidades | Santiago |
| 1–2 dic | Diagrama BPMN | Leonardo |
| 2 dic | Adaptación de la base técnica Django + SQLite | Santiago |
| 3 dic | Clientes, mascotas e inventario | Santiago / Henry |
| 4 dic | Consulta médica, TPS y excepción | Henry |
| 5 dic | MIS y DSS | Henry |
| 6 dic | Interfaz Bootstrap y datos de prueba | Equipo |
| 7 dic | README final, documento Word y revisión | Santiago + Henry |
| 8 dic | Ensayo | Todos |
| **9 dic** | **Sustentación** | Todos |
| **11 dic, 09h00** | **Entrega final** | Todos |

## 10. Lista de verificación de la rúbrica

- [ ] Análisis del sistema: problema, usuarios, justificación y TPS → MIS → DSS.
- [ ] BPMN con responsables, decisión y excepción; modelo de datos.
- [ ] Dos módulos con operaciones, efecto entre módulos y trazabilidad.
- [ ] MIS: dos indicadores con fórmula, período y pregunta.
- [ ] DSS: decisión, alternativas y variación de supuesto.
- [ ] Persistencia desde Django.
- [ ] Gestión del equipo, roles y aportes verificables.
- [ ] Interfaz, navegación y mensajes.
- [ ] Caso válido y excepción reproducibles.

## 11. Registro de cambios

| Fecha | Cambio | Responsable | Evidencia |
|---|---|---|---|
| 30 nov 2026 | Plan inicial del proyecto, alcance, TPS, MIS y DSS | Henry Ariel Ramírez | [PR #1](https://github.com/ssvv105/ERP-ACADEMICO/pull/1) |
| 1 dic 2026 | Adaptación del modelo a cinco entidades, relaciones, reglas TPS y métricas MIS | Santiago Vásconez | [PR #2 fusionado](https://github.com/ssvv105/ERP-ACADEMICO/pull/2) |
| 2 dic 2026 | Base técnica Django + SQLite, relaciones y servicio TPS transaccional | Santiago Vásconez | [PR #3](https://github.com/ssvv105/ERP-ACADEMICO/pull/3) |

## 12. Equipo

| Integrante | Rol | Responsabilidad |
|---|---|---|
| Santiago Vásconez | Administrador | Repositorio, documentación, datos de prueba y coordinación. |
| Henry Ariel Ramírez | Programador | Django, módulos, TPS, MIS, DSS e interfaz. |
| Leonardo Cruz | Supervisor | BPMN y revisión de Pull Requests. |

## 13. Estado de implementación

La base técnica Django + SQLite y los modelos relacionales iniciales están preparados en el PR #3. La revisión y validación local de migraciones, el desarrollo de pantallas, los reportes MIS, el comparador DSS y las pruebas automatizadas siguen pendientes.
