<img width="2530" height="750" alt="diagram" src="https://github.com/user-attachments/assets/cdca0097-ed2e-4637-b0dc-58e1a6bee2d9" />
Resumen del BPMN de VetCore ERP

El archivo vetcore-bpmn.bpmn modela un solo proceso, registro de consulta con tratamiento → efecto en inventario → MIS → DSS, en una piscina con tres carriles.

Estructura
Elemento	Cantidad
Piscina	1 (VetCore ERP - Clínica veterinaria)
Carriles	3 (Veterinario, Sistema, Encargado de inventario)
Eventos de inicio	1
Eventos de fin	4
Tareas	15
Compuertas	5 (4 exclusivas, 1 paralela)
Flujos de secuencia	25
Anotación	1 (reglas de validación)
Pasos por carril

Veterinario (6 elementos)

Inicio: "Mascota llega a consulta".
Seleccionar mascota y registrar consulta.
Agregar tratamiento (producto + cantidad).
Compuerta "¿Agregar otro tratamiento?": Sí vuelve al paso 3, No pasa al Sistema.
Recibir mensaje de confirmación.
Fin: "Consulta registrada y stock descontado".

Sistema (15 elementos, el carril central)

Iniciar transacción y validar reglas de negocio (cantidad > 0, producto activo, no vencido, existencia suficiente).
Compuerta "¿Cumple las reglas?":
Sí: sigue el flujo normal.
No: va a la excepción.
Crear consulta y tratamientos (códigos CON).
Crear movimiento de salida enlazado a la consulta.
Descontar existencia con un UPDATE condicional.
Compuerta "¿Descuento aplicado?":
Sí: confirma la transacción.
No: va a la excepción.
Confirmar transacción.
Compuerta paralela: lanza la confirmación al veterinario y la verificación en inventario al mismo tiempo.
Calcular MIS (consumo por producto y cobertura de stock).
Compuerta "¿Cobertura baja?":
No: fin "Sin acción de reposición".
Sí: pasa al DSS.
Crear movimiento de entrada (sin consulta) y sumar existencia.
Fin: "Inventario repuesto".

Excepción (también en el carril Sistema)

Revertir transacción y mostrar motivo.
Fin de error: "Operación rechazada: nada se guarda". No queda consulta, tratamiento ni movimiento, y el stock no cambia.

Encargado de inventario (3 tareas)

Consultar existencias y kardex (verifica la salida enlazada a la consulta).
Evaluar reposición (DSS): Proveedor A vs B, con demanda +30 %.
Registrar entrada de stock.
Los tres caminos posibles
Camino	Recorrido	Final
Caso válido	Registrar consulta → agregar tratamientos → validar → crear consulta, movimiento y descuento → confirmar	Consulta registrada y stock descontado
Excepción	Validar (falla) o descuento sin filas afectadas → revertir y mostrar motivo	Operación rechazada, sin cambios
Reposición	Tras el caso válido: kardex → MIS → cobertura baja → DSS → entrada de stock → movimiento de entrada	Inventario repuesto

Si la cobertura no es baja, el camino termina en "Sin acción de reposición".

Qué requisito de la rúbrica cubre cada parte
Requisito	Dónde está en el diagrama
Responsables	Los tres carriles
Decisión	Compuertas exclusivas (reglas, descuento, cobertura, otro tratamiento)
Excepción	Tarea de reversión y fin de error
Efecto entre módulos	Compuerta paralela hacia el kardex del Encargado
TPS → MIS → DSS	Validación y descuento → cálculo MIS → evaluación DSS<img width="2530" height="750" alt="diagram" src="https://github.com/user-attachments/assets/87fa1371-ece6-493d-959d-317edbf4466f" />

Parte 2. Auditoría
Estado general
Área	Estado según documentos
Documentación de diseño	Buena y detallada
Implementación	Solo “preparación”: Django, apps, página de inicio y rutas vacías
Modelos, migraciones, vistas, TPS, MIS, DSS, pruebas	Pendientes (al 2 dic)
BPMN	Generado hoy (no estaba en el repositorio)
Hallazgo central: el plan marcaba el TPS para el 4 dic y el MIS/DSS para el 5 dic, pero los documentos del 2 dic dicen que nada de eso existe. Si ese estado no cambió, la sustentación de mañana está en riesgo serio.

Hallazgos críticos
#	Hallazgo	Impacto	Acción sugerida
C1	MongoDB vs SQLite. El README dice Django + MongoDB (django-mongodb-backend, Atlas) con 5 colecciones. La arquitectura y la revisión dicen Django ORM + SQLite con 7 modelos relacionales.	La rúbrica pide “persistencia en MongoDB” (10 pts). Puede perderse ese bloque y contradice el README.	Decidir hoy una sola opción. Si es SQLite, justificarlo por escrito y actualizar README y rúbrica. Si es MongoDB, rehacer los on_delete, CHECK y UniqueConstraint, que son conceptos relacionales.
C2	Los indicadores MIS no coinciden. El README define “Consumo por producto” y “Cobertura de stock”. La revisión dice que los dos indicadores quedan “exactamente como en el README” pero menciona “Consultas por especialidad”, que el README no contiene.	La decisión 12 apunta a una definición inexistente. La rúbrica pide dos indicadores con fórmula, período y pregunta (10 pts).	Fijar los dos oficiales y corregir revision-modelo-datos.md y las pruebas de arquitectura.md.
C3	Implementación sin evidencia (modelos, TPS, MIS, DSS, interfaz, datos de prueba).	Sin esto no se puede demostrar el caso válido ni la excepción (5 pts) ni los módulos (20 pts).	Priorizar un camino mínimo demostrable: Cliente → Mascota → Producto → Consulta con TPS → kardex. Luego MIS y DSS.
C4	Los CHECK impiden correcciones de inventario válidas. El CHECK prohíbe salidas sin consulta, pero la regla de correcciones dice usar “movimientos inversos”. Corregir una entrada errónea requeriría una salida sin consulta; dar de baja stock vencido o con merma, igual. La arquitectura también prueba “se excluyen salidas sin consulta”, que el CHECK vuelve imposibles.	Contradicción interna: la regla de corrección no se puede cumplir.	Añadir un tipo ajuste (o permitir salidas sin consulta con un motivo). Revisar la decisión 3 y el CHECK.
C5	Una corrección de consulta inflaría el MIS. Si se corrige una salida con una entrada inversa, el MIS sigue contando la salida original.	El consumo y la cobertura quedan sobrestimados.	Definir cómo se excluyen las reversiones, por ejemplo con un campo que enlace el movimiento original.
Hallazgos de diseño e inconsistencias
#	Hallazgo	Acción sugerida
M1	Restricción de presupuesto del DSS sin dato. El README la exige, pero no hay campo ni modelo para el presupuesto.	Definirlo como parámetro de entrada del DSS.
M2	Criterio de vida útil vs dias_entrega sin definir. Además, si falta fecha_caducidad el DSS muestra la restricción como no disponible, aunque exista vida_util_dias.	Escribir la regla, por ejemplo: la vida útil restante al llegar el pedido debe ser mayor a un mínimo.
M3	Umbral de “cobertura baja” no definido. No hay criterio para disparar la reposición. Mi BPMN usa la pregunta “¿Cobertura baja?” sin regla.	Definirlo, por ejemplo: cobertura menor a dias_entrega o existencia ≤ stock_minimo.
M4	Tipo insumo en tratamientos. El README dice “medicamento o vacuna” para tratamientos, pero el tipo de producto incluye insumo.	Decidir si un insumo puede usarse en un tratamiento.
M5	Consulta.especialidad sin catálogo ni origen. No está en el README y no hay valores aprobados. Un texto libre ensucia cualquier agrupación.	Definir un catálogo corto (choices) o quitar el campo.
M6	veterinario vs registrado_por. El README tiene veterinario como dato de la consulta y la arquitectura menciona registrado_por (FK a auth.User). Queda incierto si son lo mismo.	Aclarar si el veterinario es el usuario autenticado.
M7	registrado_por con SET_NULL. Borrar un usuario pierde quién hizo el registro, lo contrario de la trazabilidad buscada. Está pendiente de ratificar.	Usar PROTECT o desactivar usuarios en vez de borrarlos.
M8	Roles y permisos no definidos. Se habla de Veterinario y Encargado, pero no de grupos de Django ni de qué puede hacer cada uno.	Definir al menos dos grupos y restringir las vistas.
M9	Generación de código tras el INSERT. El código es único pero se asigna después de conocer la PK. Si el campo es texto vacío por defecto, dos inserciones chocarían en la unicidad.	Usar null=True mientras se asigna, o un valor temporal.
M10	README desactualizado. Dice 5 colecciones y proveedores anidados; el resto de la documentación ya tiene 7 modelos. Aclara también que docs/modelo-datos.md y el BPMN eran “pendientes”.	Actualizar la sección 6 del README.
M11	Falta el texto original de la revisión de Leonardo y esta no se puede verificar. Las 12 decisiones “se basan” en ella.	Anexarlo. Si no existe, dejar constancia de que las decisiones fueron acordadas por el equipo.
Hallazgos de gestión
Dependencia de una sola persona: Henry concentra casi toda la programación. Si se atrasa, no hay respaldo.
Sin revisión independiente de lo de Leonardo: él aprueba los Pull Requests, pero escribió el BPMN y la revisión del modelo. Esos aportes no tienen revisor, y la rúbrica pide “revisión”.
Evidencia de aportes pendiente: la tabla del equipo tiene “Aporte” y “Evidencia” en blanco (5 pts de gestión).
Cronograma vencido: casi todas las fechas del plan (3 al 7 dic) ya pasaron sin evidencia en los documentos.
Pendientes de entrega final: análisis del sistema de información, instrucciones de ejecución, datos de prueba con resultado esperado y enlaces de evidencia.
Lo que está bien
Reglas de integridad claras, coherentes entre arquitectura.md y revision-modelo-datos.md.
TPS bien definido: una transacción atómica, descuento condicional y reversión total en la excepción.
Trazabilidad en dos sentidos, enlazada y validada.
Estrategia de pruebas completa y alineada con cada requisito.
Zona horaria de Ecuador bien resuelta para el vencimiento.
Decisiones aprobadas separadas de las pendientes.
Estado frente a la rúbrica
Criterio	Pts	Estado según documentos
Análisis del sistema de información	20	Pendiente (listado como falta en el README)
BPMN y modelo de datos	15	BPMN listo (hoy); modelo documentado. Falta el diagrama del modelo y resolver C1
Dos módulos, efecto entre módulos y trazabilidad	20	Diseñado; sin implementación
MIS	10	Hay que resolver C2
DSS	10	Faltan M1, M2 y M3
Persistencia en MongoDB	10	En conflicto (C1)
Gestión del equipo	5	Faltan aportes y evidencia
Interfaz	5	Solo la portada
Caso válido y excepción	5	Sin implementar; faltan datos de prueba
Plan sugerido para hoy y mañana
Hoy: decidir MongoDB o SQLite (C1) y los dos indicadores MIS (C2).
Hoy: implementar el camino mínimo: modelos, TPS con excepción y kardex. Cargar datos de prueba con un caso válido y una excepción.
Hoy: MIS de los dos indicadores y un DSS sencillo con la variación de +30 %, definiendo M1, M2 y M3 en una línea cada una.
Antes del 11 dic: corregir C4 y C5 (aunque sea documentando la limitación), actualizar el README y subir el BPMN y el diagrama del modelo.
Para la sustentación: preparar el discurso sobre lo que funciona y declarar con honestidad lo pendiente.
