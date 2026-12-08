# VetCore ERP
### Sistema de gestión para clínicas veterinarias

> Proyecto final de **Fundamentos de Sistemas de Información** — PUCE
> Docente: Mgtr. Sebastián Felipe Tamayo Proaño
> **Sustentación:** miércoles 9 de diciembre de 2026 · **Entrega final:** viernes 11 de diciembre de 2026, 09h00

---

## 1. Sobre el proyecto

**VetCore ERP** es un ERP para clínicas veterinarias desarrollado en **Django** con persistencia en **SQLite** mediante el ORM de Django. Integra la atención médica con el inventario: cuando un veterinario aplica un medicamento o una vacuna en una consulta, el stock se descuenta en el inventario y el movimiento queda enlazado a la consulta que lo originó.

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
2. Agrega uno o más tratamientos: un producto del inventario (medicamento o vacuna) y su cantidad decimal.
3. El sistema valida, dentro de una sola transacción:
   - la cantidad es mayor a 0;
   - el producto está activo;
   - el producto no está vencido: `fecha_caducidad` no es menor que la fecha local de Ecuador (`America/Guayaquil`), o no tiene fecha;
   - hay existencia suficiente.
4. Si todo es válido, en la misma transacción:
   - guarda la consulta y sus tratamientos;
   - crea un **movimiento de salida** por cada tratamiento, enlazado a la consulta;
   - enlaza cada tratamiento con su movimiento (`OneToOneField`);
   - descuenta la existencia con una actualización condicional (`existencia >= cantidad`).
5. Muestra un mensaje de confirmación.

**Excepción:** si el stock es insuficiente, el producto está vencido o inactivo, o la cantidad no es válida, la operación se rechaza, se muestra el motivo y **no se guarda ni se descuenta nada** (rollback completo).

**Entrada inicial:** al crear un producto con existencia mayor a 0, el sistema registra un movimiento de entrada por esa cantidad inicial, sin consulta, para que el kardex coincida con la existencia.

**Efecto verificable entre módulos:** en Inventario baja la existencia y el kardex muestra el movimiento de salida enlazado a la consulta.

## 4. Información gerencial (MIS)

La entrega define **exactamente dos indicadores**, cada uno con fórmula, período y pregunta de gestión:

| Indicador | Fórmula | Período | Pregunta de gestión |
|---|---|---|---|
| **Consumo de productos** | Unidades consumidas del producto en salidas vinculadas a consultas ÷ total de unidades consumidas en el período en esas mismas salidas | Mensual | ¿Qué productos rotan más y cuánto reponer? |
| **Consultas por especialidad** | Consultas de la especialidad ÷ total de consultas del período | Mensual | ¿Qué especialidades tienen más demanda? |

**Regla del indicador de consumo:** solo se contabilizan movimientos de tipo `salida` con `consulta` asignada. No se incluyen entradas, ajustes ni salidas sin consulta. El catálogo de especialidades veterinarias está pendiente de definir; el indicador de consultas por especialidad se calcula sobre el valor registrado en `Consulta.especialidad`, sin inventar valores.

## 5. Apoyo a decisiones (DSS)

- **Decisión:** cómo reponer un medicamento para el próximo mes.
- **Alternativas:** proveedores alternativos registrados por producto (`ProveedoresAlternativos`), comparados por precio unitario, días de entrega y pedido mínimo.
- **Datos del ERP:** consumo registrado por las consultas, existencia actual, stock mínimo, `vida_util_dias` (opcional), fecha de caducidad y proveedores alternativos.
- **Restricciones:** presupuesto disponible, vida útil del producto y pedido mínimo.
- **Comparación:** costo total, tiempo de entrega y riesgo de quedarse sin stock mientras llega el pedido. El criterio exacto para contrastar `dias_entrega` con la vida útil queda pendiente de ratificación.
- **Supuesto que se varía:** la demanda sube un 30 % → se muestra cómo cambia la recomendación.
- **Dato no definido:** si `vida_util_dias` o `fecha_caducidad` son nulos, el DSS muestra la restricción como no disponible; no se inventa un valor.

## 6. Modelo de datos (resumen)

Siete modelos relacionales sobre SQLite, distribuidos en tres aplicaciones:

| App | Modelo | Rol |
|---|---|---|
| `clientes` | `Cliente` | Propietario de una o más mascotas |
| `clientes` | `Mascota` | Paciente de la clínica |
| `inventario` | `Producto` | Medicamento, vacuna o insumo con existencia |
| `inventario` | `Movimiento` | Entrada o salida de inventario (kardex) |
| `inventario` | `ProveedoresAlternativos` | Alternativas de reposición para el DSS |
| `medicina` | `Consulta` | Atención clínica de una mascota |
| `medicina` | `TratamientosConsulta` | Producto aplicado en una consulta |

**Códigos legibles generados desde la PK:** `CLI-001`, `MAS-001`, `PRO-001`, `CON-0001` y `MOV-0001`. Se asignan automáticamente; no se capturan en formularios y se conserva `BigAutoField` como clave primaria.

**Integridad y trazabilidad:** `PROTECT` en las relaciones históricas entre los siete modelos y `CASCADE` únicamente en `ProveedoresAlternativos → Producto`. No se eliminan consultas, tratamientos ni movimientos desde la aplicación. `TratamientosConsulta.movimiento` es `OneToOneField` con `PROTECT`; `Movimiento.consulta` es FK opcional con `PROTECT` y restricción de entradas sin consulta / salidas con consulta; `UniqueConstraint(consulta, producto)` evita repetir un producto en la consulta. Las cantidades de existencia, stock mínimo, movimientos y tratamientos son decimales; el pedido mínimo de proveedores se mantiene entero. `Producto` incluye `vida_util_dias` (opcional) y el vencimiento se evalúa con la fecha local de Ecuador.

El detalle de campos, relaciones, restricciones y reglas `on_delete` se encuentra en [`docs/modelo-datos.md`](docs/modelo-datos.md). La arquitectura de aplicaciones, integridad, atomicidad y pruebas está en [`docs/arquitectura.md`](docs/arquitectura.md). El estado de las decisiones aprobadas está en [`docs/revision-modelo-datos.md`](docs/revision-modelo-datos.md). El BPMN va en `docs/bpmn` *(pendiente)*.

## 7. Arquitectura de aplicaciones

| App | Responsabilidad | Modelos |
|---|---|---|
| `core` | Página de inicio, plantillas base y utilidades comunes | — |
| `clientes` | Propietarios y mascotas | `Cliente`, `Mascota` |
| `inventario` | Existencias, kardex y proveedores de reposición | `Producto`, `Movimiento`, `ProveedoresAlternativos` |
| `medicina` | Atención clínica y tratamientos | `Consulta`, `TratamientosConsulta` |

## 8. Estado actual

La capa funcional está **operativa** en la rama `feat/modelos-tps-base`:

| Área | Estado |
|---|---|
| Proyecto Django 6.1.3 | Configurado |
| Base de datos SQLite (`db.sqlite3`) | Configurada y migrada |
| Aplicaciones `core`, `clientes`, `inventario`, `medicina` | Con modelos, formularios, vistas y plantillas |
| Página de inicio con Bootstrap 5.3 | Disponible en `/`, con cifras reales |
| Rutas funcionales | `/clientes/`, `/inventario/`, `/medicina/`, `/mis/`, `/dss/` |
| Configuración regional (`es-ec`, `America/Guayaquil`) | Aplicada |
| Modelo de datos (7 modelos, `PROTECT`, códigos y restricciones) | Implementado con migraciones |
| TPS atómico de consultas y entradas de inventario | Implementado |
| MIS y DSS | Implementados en `/mis/` y `/dss/` |
| Administrador | Registrado; consultas, tratamientos y movimientos son de solo lectura |
| Datos de demostración | `python manage.py poblar_vetcore` (idempotente) |
| Pruebas automatizadas | 57 pruebas (ejecutar `python manage.py test`) |

Pendiente de ratificación (no bloquea la operación):

- Catálogo de especialidades veterinarias y sus valores concretos.
- Criterio exacto del DSS para contrastar `dias_entrega` con la vida útil.
- Política de `registrado_por` (`SET_NULL`).
- Anexar el texto original de la revisión de Leonardo.

## 9. Tecnologías

| Herramienta | Versión |
|---|---|
| Python | 3.12 o superior (verificado con 3.15.2) |
| Django | 6.1.3 |
| Base de datos | SQLite (incluida con Python, vía ORM de Django) |
| Bootstrap | 5.3 (CDN) |

## 10. Instrucciones de ejecución y datos de prueba

### Requisitos previos

- **Python 3.12 o superior** (Django 6.1.3 declara `Requires-Python >=3.12`).
- **Git** instalado.
- **pip**, que se incluye con Python.

Verificar la versión instalada:

```bash
python --version
```

> En Windows también se puede usar el lanzador `py` en lugar de `python`.

### 1. Clonar el repositorio y ubicarse en `dev`

El equipo trabaja sobre la rama **`dev`**: allí se integra la estructura técnica y
se desarrollará el trabajo funcional. `main` queda como rama estable de entrega.

> Estos pasos deben seguirse **cuando la estructura técnica ya esté publicada en
> `dev`**. Si todavía no lo está, la rama no incluirá las aplicaciones ni la
> configuración preparada.

```bash
git clone https://github.com/ssvv105/ERP-ACADEMICO.git
cd ERP-ACADEMICO
git switch dev
git pull origin dev
```

Si el proyecto ya está descargado, abrir una terminal en su carpeta raíz (donde
se encuentra `manage.py`) y asegurarse de trabajar sobre `dev`:

```bash
git switch dev
git pull origin dev
```

### 2. Crear el entorno virtual

Desde la raíz del proyecto:

```bash
python -m venv venv
```

### 3. Activar el entorno virtual

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la ejecución de scripts, habilitarla solo para la sesión actual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**Windows CMD:**

```bat
venv\Scripts\activate.bat
```

Cuando el entorno está activo, el prompt muestra el prefijo `(venv)`.

### 4. Instalar las dependencias

```bash
python -m pip install -r requirements.txt
```

Dependencias declaradas: Django 6.1.3, asgiref 3.13.0, sqlparse 0.6.1 y tzdata 2026.6.

### 5. Ejecutar las migraciones

```bash
python manage.py migrate
```

Esto crea `db.sqlite3` y todas las tablas del proyecto: autenticación, sesiones,
administrador y las siete tablas de negocio.

### 6. Crear un superusuario

```bash
python manage.py createsuperuser
```

Se solicitarán nombre de usuario, correo (opcional) y contraseña.

### 7. Iniciar el servidor

```bash
python manage.py runserver
```

### 8. Acceder al sistema

| Destino | URL |
|---|---|
| Página de inicio | http://127.0.0.1:8000/ |
| Clientes y mascotas | http://127.0.0.1:8000/clientes/ |
| Inventario | http://127.0.0.1:8000/inventario/ |
| Kardex | http://127.0.0.1:8000/inventario/kardex/ |
| Proveedores alternativos | http://127.0.0.1:8000/inventario/proveedores/ |
| Consultas médicas | http://127.0.0.1:8000/medicina/ |
| MIS: indicadores mensuales | http://127.0.0.1:8000/mis/ |
| DSS: comparación de proveedores | http://127.0.0.1:8000/dss/ |
| Administrador de Django | http://127.0.0.1:8000/admin/ |

Para detener el servidor: `Ctrl + C`.

### 9. Ejecutar las pruebas

```bash
python manage.py test
```

Las pruebas usan una base de datos temporal y no modifican `db.sqlite3`.

### Datos de demostración

El comando `poblar_vetcore` carga datos idempotentes para la sustentación:

```bash
python manage.py poblar_vetcore
```

Incluye dos clientes, dos mascotas, productos con stock suficiente, stock bajo,
un producto vencido y uno sin stock, proveedores alternativos, y cuatro consultas
en tres especialidades para alimentar el MIS y el DSS.

- **Caso válido:** registrar una consulta con un producto con stock suficiente,
  verificando la salida de inventario, el descuento de existencias y la
  trazabilidad con la consulta.
- **Caso de excepción:** intentar un tratamiento con stock insuficiente o con un
  producto vencido (`fecha_caducidad` menor que la fecha local de Ecuador),
  verificando que la operación se rechaza por completo y que el inventario no
  cambia. Use `Ibuprofeno veterinario (vencido)` o
  `Producto sin stock (demo excepción)`.
- **Caso atómico:** una consulta con un tratamiento válido y otro inválido no
  debe dejar consulta, movimiento ni descuento parcial.
- **Caso de entrada inicial:** crear un producto con existencia mayor a 0 debe
  generar un movimiento de entrada inicial sin consulta.
- **MIS:** abrir `/mis/` y cambiar el período; se muestran los dos indicadores con
  fórmula, pregunta de gestión, valores y porcentajes.
- **DSS:** abrir `/dss/`, elegir un producto y un período; se compara la demanda
  base con el escenario +30 %, el costo, el tiempo de entrega, el pedido mínimo
  y el riesgo. `Meloxicam 2 mg (demo DSS)` tiene dos proveedores para comparar.

## 11. Cómo trabajamos en GitHub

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

## 12. Plan de trabajo

| Fecha | Tarea | Rama | Responsable |
|---|---|---|---|
| Lun 30 nov | Plan del proyecto en este README | `docs/readme-plan` | Henry |
| Mar 1 dic | Modelo de datos y diagrama | `docs/modelo-datos` | Henry |
| Mar 1 – Mié 2 dic | Diagrama BPMN (responsables, decisión y excepción) | `docs/bpmn` | Leonardo |
| Mié 2 dic | Revisión del modelo y aprobación de las decisiones de integridad, trazabilidad y DSS | `docs/revision-modelo-datos` | Leonardo + equipo |
| Mié 2 dic | Proyecto Django base sobre SQLite (preparación técnica publicada en `dev`) | `feat/django-base` | Henry |
| Jue 3 dic | Clientes, mascotas e inventario | `feat/clientes-inventario` | Henry |
| Vie 4 dic | Consulta médica, TPS y excepción | `feat/consulta-tps` | Henry |
| Sáb 5 dic | MIS (2 indicadores) y DSS | `feat/mis-dss` | Henry |
| Dom 6 dic | Interfaz Bootstrap y mensajes | `feat/interfaz` | Henry |
| Dom 6 dic | Datos de prueba (caso válido y excepción) | `feat/datos-prueba` | Santiago |
| Lun 7 dic | README final, documento Word y merge `dev` → `main` | `docs/readme-final` | Santiago + Henry |
| Mar 8 dic | Ensayo de la sustentación | — | Todos |
| **Mié 9 dic** | **Sustentación** | — | Todos |
| Vie 11 dic, 09h00 | Entrega final | — | Todos |

Tareas permanentes: **Santiago** administra el repositorio y protege `main`; **Leonardo** revisa los Pull Requests.

## 13. Lista de verificación (rúbrica)

- [ ] Análisis del sistema de información: problema, usuarios, justificación del ERP, TPS → MIS → DSS (20)
- [ ] BPMN con responsables, decisión y excepción, y modelo de datos (15)
- [ ] Dos módulos con operaciones propias, efecto entre módulos y trazabilidad (`PROTECT`, códigos, restricciones) (20)
- [ ] MIS: dos indicadores/áreas con fórmula, período y pregunta (10)
- [ ] DSS: decisión, alternativas con datos y variación de un supuesto (10)
- [ ] Persistencia en SQLite desde Django (10)
- [ ] Gestión del equipo: roles, aportes verificables, revisión (5)
- [ ] Interfaz: navegación, pantallas legibles, mensajes (5)
- [ ] Caso válido y excepción demostrados, ejecución reproducible (5)

## 14. Registro de cambios

| Fecha | Cambio | Responsable | Evidencia |
|---|---|---|---|
| 30 nov 2026 | Plan inicial del proyecto, alcance, TPS, MIS y DSS | Henry Ariel Ramírez | PR #1 |
| 1 dic 2026 | Versión anterior del modelo (cinco colecciones); relaciones, reglas TPS y métricas MIS, reemplazada por el modelo relacional | **Santiago Vásconez** | PR #2 |
| 2 dic 2026 | Preparación técnica: 4 apps, rutas, plantillas Bootstrap, pruebas y documentación; modelo migrado a SQLite (7 modelos relacionales) | **Santiago Vásconez** | commit `0fe512d` |
| 2 dic 2026 | Aprobación de las 12 decisiones de modelo de datos: `PROTECT`, códigos desde la PK, `OneToOneField`, CHECKs, cantidades decimales, `vida_util_dias` y TPS atómico | **Equipo** (revisión de Leonardo Cruz) | `docs/revision-modelo-datos.md` |
| 2 dic 2026 | Auditoría final de coherencia documental: modelos, `PROTECT`/`CASCADE`, TPS/MIS/DSS, códigos, decimales, `vida_util_dias` y separación de pendientes | **Santiago Vásconez** | `docs/revision-modelo-datos.md` |

## 15. Pendiente para la entrega final

- Análisis del sistema de información
- Datos de prueba con el resultado esperado
- Enlaces a la evidencia de cada integrante
- Definir el catálogo de especialidades veterinarias y sus valores concretos; no se inventan en esta entrega
- Ratificar la política de `registrado_por`: se mantiene `SET_NULL` como comportamiento previo y no se aprobó `PROTECT`
- Definir el criterio exacto del DSS para comparar `dias_entrega` con la vida útil del producto
- Anexar el texto original de la revisión de Leonardo en `docs/revision-modelo-datos.md` (no estaba en el repositorio al actualizar la documentación)

## 16. Equipo

| Integrante | Rol | Tareas | Aporte | Evidencia |
|---|---|---|---|---|
| Santiago Vásconez | Administrador | Repositorio, protección de `main`, datos de prueba, README final, documento Word | *pendiente* | *enlace* |
| Henry Ariel Ramírez | Programador | Modelo de datos, proyecto Django, módulos, TPS, MIS, DSS, interfaz | *pendiente* | *enlace* |
| Leonardo Cruz | Supervisor | Diagrama BPMN y revisión de Pull Requests | *pendiente* | *enlace* |
