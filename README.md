# VetCore ERP
### Sistema de gestión para clínicas veterinarias

> Proyecto final de **Fundamentos de Sistemas de Información** — PUCE  
> Docente: Mgtr. Sebastián Felipe Tamayo Proaño  
> **Sustentación:** miércoles 9 de diciembre de 2026 · **Entrega final:** viernes 11 de diciembre de 2026, 09h00

---

## 1. Sobre el proyecto

**VetCore ERP** es un ERP para clínicas veterinarias desarrollado en **Django** con persistencia en **MongoDB Atlas**. Integra la atención médica con el inventario: cuando un veterinario aplica un medicamento o vacuna en una consulta, el stock se descuenta y el movimiento queda enlazado a la consulta que lo originó.

**Problema que resuelve:** la atención médica y el control de medicamentos suelen manejarse por separado. Esto puede producir diferencias de stock, agotamientos imprevistos y decisiones de compra sin datos.

## 2. Alcance de la entrega

| Módulo | Nivel | Operaciones |
|---|---|---|
| **Gestión médica** | Completo | Registrar consultas con tratamientos y consultar historial de mascotas. |
| **Inventario** | Completo | Registrar productos y entradas, consultar existencias y kardex. |
| **Clientes y mascotas** | Básico | Registrar y consultar propietarios y mascotas. |

Fuera de esta entrega: agenda y citas, compras, finanzas y gestión administrativa propia. Los usuarios se manejan con la autenticación integrada de Django.

## 3. Flujo integrado (TPS)

1. El veterinario selecciona una mascota y registra una consulta.
2. Agrega los productos y cantidades utilizados como tratamiento.
3. El sistema valida cantidad mayor que cero, producto existente y activo, caducidad y stock suficiente.
4. Si todo es válido, guarda la consulta, crea movimientos de salida enlazados y descuenta las existencias.
5. Si alguna validación falla, se cancela toda la operación sin guardar cambios parciales.

## 4. Información gerencial (MIS)

| Área / métrica | Fórmula | Período |
|---|---|---|
| Inventario — Consumo por producto | Suma de salidas agrupadas por producto | Mensual |
| Inventario — Cobertura de stock | Existencia actual ÷ consumo diario promedio | Últimos 30 días |
| Actividad médica — Consultas por especialidad | Conteo agrupado por especialidad | Mensual |
| Actividad médica — Consultas por día | Conteo agrupado por día de semana | Mensual |

Se presentan dos áreas de análisis con dos métricas complementarias cada una, manteniendo la estructura acordada para la rúbrica.

## 5. Apoyo a decisiones (DSS)

La decisión consiste en reponer un medicamento comparando proveedores por costo, plazo de entrega y pedido mínimo. Se consideran consumo promedio, existencia, stock mínimo, presupuesto y caducidad. Se evalúa también el escenario de demanda +30 %.

## 6. Modelo de datos

El sistema conserva cinco colecciones: `Clientes`, `Mascotas`, `Consultas`, `Productos` y `Movimientos`. Los tratamientos se embeben en consultas y los proveedores alternativos en productos. La trazabilidad se mantiene mediante `Movimientos.idConsulta` y `Consultas.tratamientos[].idMovimiento`.

- [Modelo de datos aprobado](docs/modelo-datos.md)
- [Implementación técnica y guía de ejecución](docs/implementacion.md)

## 7. Tecnologías

| Herramienta | Versión |
|---|---|
| Python | 3.12 o superior |
| Django | 6.1 |
| django-mongodb-backend | 6.1 |
| MongoDB | Atlas |
| Bootstrap | 5 (interfaz pendiente) |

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
| 1 dic | Adaptación del modelo de cinco colecciones | Santiago |
| 1–2 dic | Diagrama BPMN | Leonardo |
| 2 dic | Proyecto Django base y conexión Atlas | Henry / equipo |
| 3 dic | Clientes, mascotas e inventario | Henry / equipo |
| 4 dic | Consulta médica, TPS y excepción | Henry / equipo |
| 5 dic | MIS y DSS | Henry / equipo |
| 6 dic | Interfaz Bootstrap y datos de prueba | Equipo |
| 7 dic | README final, documento Word y revisión | Santiago + Henry |
| 8 dic | Ensayo | Todos |
| **9 dic** | **Sustentación** | Todos |
| **11 dic, 09h00** | **Entrega final** | Todos |

## 10. Lista de verificación de la rúbrica

- [ ] Análisis del sistema: problema, usuarios, justificación y TPS → MIS → DSS.
- [ ] BPMN con responsables, decisión y excepción; modelo de datos.
- [ ] Dos módulos con operaciones, efecto entre módulos y trazabilidad.
- [ ] MIS: dos áreas/indicadores con fórmula, período y pregunta.
- [ ] DSS: decisión, alternativas y variación de supuesto.
- [ ] Persistencia MongoDB desde Django.
- [ ] Gestión del equipo, roles y aportes verificables.
- [ ] Interfaz, navegación y mensajes.
- [ ] Caso válido y excepción reproducibles.

## 11. Registro de cambios

| Fecha | Cambio | Responsable | Evidencia |
|---|---|---|---|
| 30 nov 2026 | Plan inicial del proyecto, alcance, TPS, MIS y DSS | Henry Ariel Ramírez | [PR #1](https://github.com/ssvv105/ERP-ACADEMICO/pull/1) |
| 1 dic 2026 | Adaptación del modelo a cinco colecciones, relaciones, reglas TPS y métricas MIS | Santiago Vásconez | [PR #2 fusionado](https://github.com/ssvv105/ERP-ACADEMICO/pull/2) |
| 2 dic 2026 | Base Django, configuración MongoDB, modelos de cinco colecciones y servicio TPS inicial | Santiago Vásconez | PR de implementación (en revisión) |

## 12. Equipo

| Integrante | Rol | Responsabilidad |
|---|---|---|
| Santiago Vásconez | Administrador | Repositorio, documentación, datos de prueba y coordinación. |
| Henry Ariel Ramírez | Programador | Django, módulos, TPS, MIS, DSS e interfaz. |
| Leonardo Cruz | Supervisor | BPMN y revisión de Pull Requests. |

## 13. Estado de implementación

**Primera base técnica creada:** proyecto Django, configuración de MongoDB, modelos de negocio, administración inicial, entrada de inventario y servicio transaccional de consultas. La interfaz Bootstrap, reportes MIS, comparador DSS y pruebas de integración siguen pendientes.
