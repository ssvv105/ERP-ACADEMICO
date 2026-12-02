## Alcance de la entrega

Para esta entrega se desarrollan tres módulos de negocio, con dos niveles de profundidad, más una aplicación común (`core`) que provee la página de inicio y las plantillas base. Los módulos completos sostienen el flujo integrado que se demuestra en la sustentación. El módulo básico da el apoyo necesario.

| Módulo | Nivel | Operaciones |
|---|---|---|
| **Medicina** | Completo | Registrar consultas y tratamientos, consultar historial. Incluye las consultas para los indicadores del MIS. |
| **Inventario y almacén** | Completo | Registrar productos, registrar entradas, consultar existencias y movimientos (kardex). |
| **Clientes y mascotas** | Básico | Registrar y consultar propietarios y mascotas. |


Los demás módulos del proyecto original (compras y proveedores, finanzas y contabilidad) quedan fuera de esta entrega y se plantean como ampliaciones futuras.

## Tecnologías

- Django 6.1 (Python)
- SQLite (persistencia inicial, vía Django ORM)
- Bootstrap 5.3 (interfaz)

## Arquitectura de aplicaciones

| App | Responsabilidad | Modelos |
|---|---|---|
| `core` | Página de inicio, plantillas base y utilidades comunes | — |
| `clientes` | Propietarios y mascotas | `Cliente`, `Mascota` |
| `inventario` | Existencias, kardex y proveedores de reposición | `Producto`, `Movimiento`, `ProveedoresAlternativos` |
| `medicina` | Atención clínica y tratamientos | `Consulta`, `TratamientosConsulta` |

La estructura detallada de aplicaciones, rutas y pruebas está en
[docs/arquitectura.md](docs/arquitectura.md).

## Flujo integrado (TPS)

1. El veterinario selecciona una mascota y registra una consulta.
2. Agrega un tratamiento: un medicamento o vacuna del inventario y su cantidad.
3. El sistema valida las reglas del negocio: cantidad mayor a 0, producto activo, no vencido y con stock suficiente.
4. Si es válido, guarda la consulta, registra un movimiento de salida de inventario enlazado a la consulta y descuenta la existencia.
5. **Excepción:** si el producto no tiene stock suficiente o está vencido, la operación se rechaza, se muestra el motivo y no se modifica el inventario.

Datos compartidos entre módulos: `Mascota`, `Consulta`, `Producto` y `Movimiento`, mediante claves foráneas del modelo relacional.

## Información gerencial (MIS)

| Indicador | Fórmula | Período | Pregunta de gestión |
|---|---|---|---|
| Consumo de productos | Unidades consumidas del producto ÷ total de unidades consumidas en el período | Mensual | ¿Qué productos rotan más y cuánto reponer? |
| Consultas por especialidad | Consultas de la especialidad ÷ total de consultas del período | Mensual | ¿Qué especialidades tienen más demanda? |

## Apoyo a decisiones (DSS)

- **Decisión:** cómo reponer un medicamento el próximo mes.
- **Alternativas:** proveedores alternativos registrados por producto (`ProveedoresAlternativos`), comparados por precio unitario, días de entrega y pedido mínimo.
- **Datos del ERP:** consumo registrado por las consultas, existencia, stock mínimo y proveedores alternativos.
- **Restricciones:** presupuesto y vida útil del producto.
- **Variación de un supuesto:** aumento de la demanda en 30 %, y cómo cambia la recomendación.

## Análisis del sistema de información

_Pendiente: problema, usuarios, necesidades de información, justificación del ERP y seguimiento de un dato desde el TPS hasta el MIS y el DSS._

## BPMN y modelo de datos

- BPMN: _pendiente (carpeta `docs/`)_
- Arquitectura: [docs/arquitectura.md](docs/arquitectura.md) — mapa de aplicaciones, modelos, rutas y pruebas.
- Modelo de datos: [docs/modelo-datos.md](docs/modelo-datos.md)
  - **Persistencia:** SQLite mediante el ORM de Django, con migraciones versionadas y claves primarias `BigAutoField`.
  - **Cobertura:** cinco entidades principales (`Cliente`, `Mascota`, `Producto`, `Movimiento`, `Consulta`) y dos auxiliares (`TratamientosConsulta`, `ProveedoresAlternativos`), distribuidas en las aplicaciones `clientes`, `inventario` y `medicina`.
  - **Trazabilidad TPS:** cada `TratamientosConsulta` referencia mediante `OneToOneField` el `Movimiento` de salida que originó; así un movimiento no puede quedar asociado a dos tratamientos. El kardex se consulta desde `Movimiento`, con referencia opcional a la `Consulta`.
  - **Fuera de alcance (ampliaciones futuras):** agenda y citas, compras y proveedores como módulo independiente, finanzas y contabilidad.

## Estado actual

La entrega se encuentra en **preparación técnica**. Esto es lo que existe hoy:

| Área | Estado |
|---|---|
| Proyecto Django 6.1.3 | Configurado |
| Base de datos SQLite (`db.sqlite3`) | Configurada (se crea al ejecutar las migraciones) |
| Aplicaciones `core`, `clientes`, `inventario`, `medicina` | Creadas y registradas |
| Página de inicio con Bootstrap 5.3 | Disponible en `/` |
| Rutas base de las apps | Incluidas (`/clientes/`, `/inventario/`, `/medicina/`) |
| Configuración regional (`es-ec`, `America/Guayaquil`) | Aplicada |
| Pruebas de humo | 6 pruebas en `core/tests.py` |

Pendiente de implementación:

- Los siete modelos de negocio y sus migraciones.
- Las vistas, formularios y plantillas de cada módulo.
- El registro de los modelos en el administrador.
- El flujo TPS (registrar una consulta y descontar el inventario).
- Los dos indicadores MIS y la comparación de proveedores del DSS.
- Los datos de prueba del caso válido y del caso de excepción.

> **Importante:** los módulos funcionales siguen en desarrollo. Las rutas
> `/clientes/`, `/inventario/` y `/medicina/` están incluidas, pero **pueden
> responder 404** porque todavía no tienen vistas implementadas. Solo la página
> de inicio (`/`) y el administrador (`/admin/`) están operativos.

## Instrucciones de ejecución y datos de prueba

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

Esto crea `db.sqlite3` y las tablas propias de Django (autenticación, sesiones y
administrador). Los modelos de negocio todavía no existen, por lo que aún no
generan tablas propias.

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
| Administrador de Django | http://127.0.0.1:8000/admin/ |

Para detener el servidor: `Ctrl + C`.

### 9. Ejecutar las pruebas

```bash
python manage.py test
```

Las pruebas usan una base de datos temporal y no modifican `db.sqlite3`.

### Datos de prueba

Todavía **no existen datos de prueba**: los modelos, el TPS y las pantallas de
captura aún no están implementados. Cuando se completen, esta sección documentará:

- **Caso válido:** registrar una consulta con un producto con stock suficiente,
  verificando la salida de inventario y el descuento de existencias.
- **Caso de excepción:** intentar un tratamiento con stock insuficiente o con un
  producto vencido, verificando que la operación se rechaza y que el inventario no cambia.

## Equipo y aportes

| Integrante | Rol | Tareas asignadas | Aporte | Evidencia |
|---|---|---|---|---|
| Santiago Vásconez | Administrador | Repositorio y ramas, modelo de datos, base visual, README | _pendiente_ | _enlace_ |
| Henry Ariel Ramírez | Programador | Módulos y TPS en Django | _pendiente_ | _enlace_ |
| Leonardo Cruz | Supervisor | Revisión e integración del trabajo | _pendiente_ | _enlace_ |

**Revisión e integración:** los cambios se suben en ramas por integrante, se revisan mediante Pull Request y se integran en `dev`. `main` queda como rama estable de entrega.