# VetCore ERP

### Sistema de gestión para clínicas veterinarias

> Proyecto final de **Fundamentos de Sistemas de Información** — PUCE
> Docente: Mgtr. Sebastián Felipe Tamayo Proaño
> **Entrega final:** viernes 11 de diciembre de 2026, 09h00

---

## Ficha rápida

| Elemento | Estado |
|---|---|
| Rama con la capa funcional | `feat/modelos-tps-base` (HEAD `f60d20a`) |
| Persistencia | SQLite mediante el ORM de Django (`django.db.backends.sqlite3`) |
| Framework | Django 6.1.3 |
| Interfaz | Bootstrap 5.3 por CDN y plantillas Django |
| Módulos funcionales | Clientes y mascotas (básico), Medicina (completo), Inventario (completo), MIS y DSS |
| Pruebas | 57 pruebas automatizadas, todas en verde |
| Integración | La rama funcional **no está fusionada** en `dev` ni en `main`; no tiene PR abierto |

> **Alcance de este README:** describe lo que existe y se puede ejecutar en el repositorio. Cuando un dato, una aprobación o una evidencia no están disponibles, se indica expresamente en lugar de darlo por cierto.

---

## 1. Descripción, alcance, stack y módulos

### 1.1 Problema y propósito

En una clínica veterinaria la atención médica y el control de medicamentos suelen llevarse por separado. Esa separación produce existencias que no coinciden con lo realmente aplicado, medicamentos que se agotan sin aviso, compras decididas sin datos y un historial clínico difícil de reconstruir.

**VetCore ERP** centraliza en una sola base de datos:

- los propietarios y sus mascotas;
- las consultas médicas y los tratamientos aplicados;
- los productos, las existencias y el kardex de entradas y salidas;
- los proveedores alternativos para reponer inventario;
- dos indicadores mensuales de gestión (MIS);
- una comparación de proveedores para apoyar la reposición (DSS).

El núcleo del sistema es la **consulta con tratamiento**. Cuando el veterinario registra un producto aplicado, el sistema descuenta el stock y crea un movimiento de salida enlazado a la consulta. Así, el kardex y la historia clínica quedan conectados y el inventario deja de ser un registro paralelo.

### 1.2 Usuarios y justificación del ERP

| Usuario | Uso principal |
|---|---|
| Veterinario | Registra consultas, diagnósticos y tratamientos; consulta el historial de una mascota. |
| Encargado de inventario | Registra productos y entradas, revisa existencias y kardex, y compara proveedores en el DSS. |
| Gerencia / coordinación | Revisa los dos indicadores MIS del período y usa el DSS para decidir la reposición. |
| Administrador | Gestiona usuarios y catálogos desde el admin de Django; el flujo clínico y el kardex son de solo lectura. |

La justificación del ERP es la integración: una sola fuente de datos evita duplicar clientes, mascotas, productos y movimientos; la transacción atómica evita descuentos parciales; y las relaciones `PROTECT` conservan el historial aunque cambien los catálogos.

### 1.3 Alcance de la entrega

| Módulo | Nivel | Operaciones incluidas |
|---|---|---|
| **Clientes y mascotas** | Básico | Registrar, listar, consultar, editar y eliminar clientes y mascotas. La eliminación queda protegida cuando existen consultas o mascotas relacionadas. |
| **Medicina** | Completo | Registrar consultas con uno o varios tratamientos (producto y cantidad), consultar el listado y el detalle con sus movimientos de inventario. |
| **Inventario** | Completo | Registrar productos, registrar entradas de stock, consultar existencias, kardex y proveedores alternativos. La existencia inicial genera un movimiento de entrada. |
| **MIS** | Completo | Dos indicadores mensuales: consumo de productos y consultas por especialidad. |
| **DSS** | Completo | Comparación de proveedores alternativos por costo total, tiempo de entrega, pedido mínimo y vida útil disponible. |
| **Administración** | Apoyo | Admin de Django con consultas, tratamientos y movimientos en solo lectura. |

**Fuera de alcance:** agenda y citas, módulo independiente de compras, finanzas y contabilidad, gestión de empleados y un catálogo formal de especialidades veterinarias. El presupuesto de compra **no está modelado**; el DSS muestra costos, pero no valida un presupuesto disponible.

### 1.4 Stack técnico

| Herramienta | Versión / uso |
|---|---|
| Python | 3.12 o superior; verificado en este entorno con 3.15.2 |
| Django | 6.1.3 |
| Base de datos | SQLite, incluida con Python |
| ORM | Modelos y migraciones de Django |
| Interfaz | Bootstrap 5.3 por CDN, plantillas Django y CSS propio |
| Pruebas | `django.test`; 57 pruebas |

### 1.5 Persistencia SQLite: declaración transparente

La persistencia real y ejecutable es **SQLite mediante el ORM de Django**:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
```

- `db.sqlite3` es un archivo local, incluido en `.gitignore`; no se versiona.
- El esquema se reconstruye con `migrate` a partir de las migraciones del repositorio.
- Las cantidades se manejan con `Decimal`, no con `float`.
- No hay dependencias de MongoDB en `requirements.txt`: solo Django, asgiref, sqlparse y tzdata.

La rúbrica pide **persistencia en SQLite desde Django**. Este proyecto cumple ese punto con la configuración anterior, las migraciones y el uso efectivo del ORM. La propuesta inicial de cinco colecciones en MongoDB (PR #2) fue reemplazada por el modelo relacional; **no se presenta MongoDB como implementado**.

### 1.6 Arquitectura de aplicaciones

| Componente | Responsabilidad |
|---|---|
| `vetcore` | Configuración del proyecto, rutas raíz, zona horaria y base de datos. |
| `core` | Página de inicio, servicios MIS, plantillas base, mixin de códigos y comando de datos demo. |
| `clientes` | `Cliente` y `Mascota`, con sus formularios, vistas y plantillas. |
| `inventario` | `Producto`, `Movimiento` y `ProveedoresAlternativos`; TPS de entradas, kardex y DSS. |
| `medicina` | `Consulta` y `TratamientosConsulta`; TPS atómico de consulta con tratamientos. |
| `templates/` y `static/` | Layout Bootstrap, parciales, estilos y pantallas compartidas. |
| `docs/` | Modelo de datos, revisión de decisiones y arquitectura. |

```text
ERP_Academico_SI/
├── manage.py
├── requirements.txt
├── vetcore/                 # settings, urls, wsgi/asgi
├── core/                    # inicio, MIS, plantillas base, comando demo
├── clientes/                # clientes y mascotas
├── inventario/              # productos, movimientos, proveedores, DSS
├── medicina/                # consultas, tratamientos, TPS atómico
├── templates/               # base.html, home.html, partials, pantallas
├── static/                  # CSS del tema
└── docs/                    # modelo-datos, revisión, arquitectura
```

---

## 2. Cadena TPS → MIS → DSS

La cadena completa es:

```text
Consulta + tratamiento
        ↓
TPS atómico: validar → guardar → descontar stock → crear salida
        ↓
Kardex y detalle de la consulta (trazabilidad en ambos sentidos)
        ↓
MIS: consumo de productos y consultas por especialidad
        ↓
DSS: comparación de proveedores para reponer
        ↓
Entrada de inventario (nuevo movimiento sin consulta)
```

### 2.1 TPS: consulta con tratamiento y efecto en inventario

**Responsables:** Veterinario, Sistema y Encargado de inventario.

**Caso válido**

1. El veterinario selecciona una mascota activa y registra una consulta con especialidad y diagnóstico.
2. Agrega uno o más tratamientos; cada uno indica un producto activo y una cantidad decimal mayor que cero.
3. El servicio `registrar_consulta_con_tratamientos` valida, dentro de una sola transacción:
   - que la mascota exista y esté activa;
   - que la especialidad y el diagnóstico no estén vacíos;
   - que la cantidad sea mayor que cero;
   - que el producto exista, esté activo y no esté vencido;
   - que no se repita el mismo producto en la consulta;
   - que haya existencia suficiente.
4. Si todo es válido, en la misma transacción:
   - crea la `Consulta` y sus `TratamientosConsulta`;
   - crea un `Movimiento` de tipo `salida` por cada tratamiento, enlazado a la consulta;
   - enlaza cada tratamiento con su movimiento mediante `OneToOneField`;
   - descuenta la existencia con una actualización condicional (`existencia >= cantidad`).
5. La pantalla muestra la confirmación con el código `CON-...` y redirige al detalle de la consulta.

**Excepción**

Si falla una validación o la actualización condicional no afecta exactamente una fila, la operación se rechaza y **se revierte por completo**: no queda consulta, no queda tratamiento, no queda movimiento y no se descuenta stock. La pantalla muestra el motivo del rechazo.

**Reglas adicionales**

- **Vencimiento:** un producto está vencido cuando `fecha_caducidad` es anterior a `timezone.localdate()` con zona `America/Guayaquil`. La fecha igual a hoy no se considera vencida; un producto sin fecha no se marca vencido por esta regla.
- **Producto repetido:** `UniqueConstraint(consulta, producto)` impide dos líneas del mismo producto en una consulta. Si se necesita más cantidad, se registra una sola línea con la cantidad total.
- **Entrada inicial:** al crear un producto con existencia mayor que cero, `Producto.save()` registra un movimiento de entrada por esa cantidad, sin consulta, en la misma transacción.
- **Correcciones:** el kardex no se edita ni se elimina desde la aplicación. Existe un servicio de movimiento inverso para revertir una salida; no se expone como pantalla principal.
- **Admin:** consultas, tratamientos y movimientos están en solo lectura; la existencia de un producto tampoco se edita después de crearlo.

### 2.2 MIS: exactamente dos indicadores mensuales

El sistema calcula **solo dos indicadores**, definidos en `core/services.py` y visibles en `/mis/`:

| Indicador | Fórmula | Período | Pregunta de gestión |
|---|---|---|---|
| **Consumo de productos** | Unidades consumidas del producto en salidas con consulta ÷ total de unidades consumidas en esas mismas salidas del período | Mensual | ¿Qué productos concentran el consumo del inventario clínico y en qué proporción dentro del período? |
| **Consultas por especialidad** | Consultas de la especialidad ÷ total de consultas del período | Mensual | ¿Qué especialidades concentran la demanda de consultas y en qué proporción dentro del período? |

**Reglas del cálculo:**

- El consumo contabiliza **solo** `Movimiento` de tipo `salida` con `consulta` no nula. No incluye entradas, ajustes ni salidas sin consulta.
- Ambos indicadores se filtran por mes y año y usan agregaciones del ORM (`Sum`, `Count`).
- El período por defecto es el mes de la última consulta registrada, o el mes actual si no hay consultas; el usuario puede cambiarlo en la pantalla.
- `Consulta.especialidad` es texto obligatorio. El catálogo de especialidades **no está aprobado**; el indicador se calcula sobre el valor registrado, sin inventar categorías.
- **No existe un tercer indicador de cobertura de stock** en esta entrega. La cobertura se usa internamente en el DSS para estimar riesgo, pero no es un indicador MIS formal.

### 2.3 DSS: decisión de reposición con proveedores alternativos

**Decisión:** cómo y con qué proveedor reponer un producto para el próximo período.

**Alternativas:** proveedores alternativos activos registrados para el producto (`ProveedoresAlternativos`). Cada alternativa tiene nombre, precio unitario, días de entrega, pedido mínimo y estado.

**Datos del ERP que alimentan el DSS:**

- consumo real del período (salidas vinculadas a consultas);
- existencia actual y stock mínimo;
- `vida_util_dias` y `fecha_caducidad` del producto, cuando existen;
- proveedores alternativos activos.

**Comparación que realiza el sistema:**

- calcula la demanda base del período; si no hay consumo, usa `stock_minimo` como referencia y lo informa en pantalla;
- aplica el supuesto variable de **demanda +30 %** (`factor_demanda = 1.30`);
- calcula unidades a pedir respetando el pedido mínimo de cada proveedor;
- calcula costo total = unidades × precio unitario;
- estima el riesgo de desabastecimiento comparando los días de entrega con la cobertura de stock;
- evalúa la vida útil disponible y recomienda la alternativa de menor costo total entre las elegibles.

**Restricciones y datos faltantes:**

- El pedido mínimo se respeta al calcular las unidades.
- Si `vida_util_dias` o `fecha_caducidad` son nulos, el DSS muestra **“Restricción no disponible”**; no inventa valores.
- **El presupuesto no está modelado**: el DSS muestra el costo total, pero no puede validar un monto disponible.
- El criterio exacto para comparar `vida_util_dias` con `dias_entrega` es **provisional** y está pendiente de ratificación. La implementación actual exige que la vida útil restante y los días hasta la caducidad, después de descontar el tiempo de entrega, no sean negativos; el resultado se marca con `criterio_vida_util_provisional = True`.

---

## 3. Modelo de datos, auditoría y estado documental

### 3.1 Los siete modelos

| App | Modelo | Rol |
|---|---|---|
| `clientes` | `Cliente` | Propietario de una o más mascotas |
| `clientes` | `Mascota` | Paciente de la clínica |
| `inventario` | `Producto` | Medicamento, vacuna o insumo con existencia |
| `inventario` | `Movimiento` | Entrada o salida de inventario (kardex) |
| `inventario` | `ProveedoresAlternativos` | Alternativas de reposición para el DSS |
| `medicina` | `Consulta` | Atención clínica de una mascota |
| `medicina` | `TratamientosConsulta` | Producto aplicado en una consulta |

**Códigos legibles generados desde la PK:**

| Entidad | Formato | Ejemplo |
|---|---|---|
| `Cliente` | `CLI-{pk:03d}` | `CLI-001` |
| `Mascota` | `MAS-{pk:03d}` | `MAS-001` |
| `Producto` | `PRO-{pk:03d}` | `PRO-001` |
| `Consulta` | `CON-{pk:04d}` | `CON-0001` |
| `Movimiento` | `MOV-{pk:04d}` | `MOV-0001` |

El código se completa después del `INSERT`, antes de confirmar la transacción. No se captura en formularios y no reemplaza a `BigAutoField`.

### 3.2 Relaciones y políticas de borrado

| Relación | Cardinalidad | `on_delete` | Motivo |
|---|---|---|---|
| `Mascota.cliente` | N:1 | `PROTECT` | No borrar un cliente con mascotas |
| `Consulta.mascota` | N:1 | `PROTECT` | Conservar el historial clínico |
| `Movimiento.producto` | N:1 | `PROTECT` | Conservar el kardex |
| `TratamientosConsulta.producto` | N:1 | `PROTECT` | Conservar la trazabilidad |
| `TratamientosConsulta.consulta` | N:1 | `PROTECT` | No borrar consultas con tratamientos |
| `Movimiento.consulta` | N:1, opcional | `PROTECT` | No borrar consultas con movimientos |
| `TratamientosConsulta.movimiento` | 1:1, opcional | `PROTECT` | No borrar movimientos vinculados |
| `ProveedoresAlternativos.producto` | N:1 | `CASCADE` | Las alternativas no existen sin el producto |

`CASCADE` es la **única** política de borrado en cascada entre los siete modelos. `registrado_por` es una FK opcional hacia `auth.User` y se mantiene con `SET_NULL`; su política definitiva está pendiente de ratificación y no forma parte de la matriz aprobada.

### 3.3 Restricciones de integridad

| Entidad | Restricciones |
|---|---|
| `Cliente` | `codigo` único; `cedula` única |
| `Mascota` | `codigo` único; `peso >= 0` si está definido |
| `Producto` | `existencia >= 0`; `stock_minimo >= 0`; `costo >= 0`; `vida_util_dias >= 0` si está definido |
| `Movimiento` | `cantidad > 0`; coherencia `tipo` ↔ `consulta`: entrada sin consulta, salida con consulta |
| `TratamientosConsulta` | `cantidad > 0`; `UniqueConstraint(consulta, producto)` |
| `ProveedoresAlternativos` | `precio_unitario >= 0`; `dias_entrega >= 1`; `pedido_minimo >= 1`; `UniqueConstraint(producto, nombre)` |

Las cantidades de existencia, stock mínimo, movimientos y tratamientos son `DecimalField(..., 2)`. El pedido mínimo de proveedores se mantiene entero. La matriz completa de campos está en [`docs/modelo-datos.md`](docs/modelo-datos.md).

### 3.4 Trazabilidad y atomicidad

- `Movimiento.consulta` indica qué consulta originó una salida.
- `TratamientosConsulta.movimiento` indica qué movimiento generó cada tratamiento.
- El `OneToOneField` impide que dos tratamientos apunten al mismo movimiento.
- La capa de servicio valida que el movimiento enlazado pertenezca a la misma consulta, al mismo producto, sea de tipo `salida` y tenga la misma cantidad.
- La consulta, sus tratamientos, sus movimientos y el descuento de existencias se ejecutan en una sola transacción (`transaction.atomic`).
- El descuento usa una actualización condicional:

```text
UPDATE inventario_producto
SET existencia = existencia - :cantidad
WHERE id = :producto_id AND existencia >= :cantidad
```

Si la actualización afecta cero filas, se revierte toda la operación. En SQLite no se depende de `SELECT ... FOR UPDATE`.

### 3.5 Auditoría del modelo y de la documentación

**Verificación realizada el 10 de diciembre de 2026 sobre `feat/modelos-tps-base` (HEAD `f60d20a`):**

| Comprobación | Resultado |
|---|---|
| `.\venv\Scripts\python.exe manage.py check` | Sin errores |
| `.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run` | `No changes detected` |
| `.\venv\Scripts\python.exe manage.py test` | 57 pruebas, todas en verde |
| Modelos, migraciones, admin, TPS, MIS, DSS y plantillas | Presentes en el código |
| `db.sqlite3` versionado | No; está en `.gitignore` |

**Concordancias encontradas:**

- Los siete modelos del documento existen en `clientes/models.py`, `inventario/models.py` y `medicina/models.py`.
- Las políticas `PROTECT`/`CASCADE`, los códigos desde la PK, las restricciones CHECK, los decimales, el `OneToOneField`, el `UniqueConstraint(consulta, producto)` y la entrada inicial coinciden en semántica con `docs/modelo-datos.md`.
- El TPS atómico, el descuento condicional y la validación de vencimiento coinciden con `docs/revision-modelo-datos.md` y `docs/arquitectura.md`.
- Los dos indicadores de `core/services.py` coinciden con las decisiones 3 y 12 de la revisión.

**Brechas y observaciones reales:**

| Hallazgo | Evidencia | Efecto |
|---|---|---|
| El nombre del `UniqueConstraint` de `TratamientosConsulta` difiere entre documento y código. | `docs/modelo-datos.md` usa `producto_unico_por_consulta`; `medicina/models.py` usa `uq_trat_consulta_producto`. | La regla es la misma; conviene alinear el nombre en la documentación o en el código. |
| `docs/arquitectura.md` sigue describiendo una “fase de preparación” y marca modelos, rutas, TPS, MIS y DSS como pendientes. | El documento conserva la tabla de estado inicial y un árbol con `models.py (pendiente)`. | Documento desactualizado respecto del código; no se modificó porque esta entrega solo actualiza el README. |
| La sección “Pendientes de implementación” de `docs/revision-modelo-datos.md` dice que faltan vistas, formularios, plantillas, MIS y DSS. | Esos elementos ya existen desde `0550ac0`. | El registro de decisiones sigue siendo válido, pero esa lista quedó obsoleta. |
| El BPMN no está integrado en esta rama ni en `dev`. | Existe `docs/bpmn-auditoria.md` en la rama `docs/bpmn-auditoria-final` y en el PR #5, abierto. | La rúbrica de BPMN no queda cubierta por el contenido de esta rama. |
| El documento BPMN del PR #5 menciona como MIS “consumo por producto y cobertura de stock”. | El código y las decisiones aprobadas implementan “consumo de productos” y “consultas por especialidad”. | Si el PR #5 se fusiona, debe corregirse esa discrepancia. |
| No está el texto original de la revisión técnica de Leonardo Cruz. | `docs/revision-modelo-datos.md` deja una sección “Revisión original” vacía y explica que el archivo no estaba en el repositorio. | La aprobación de las 12 decisiones se registra en el documento, pero no se puede contrastar con el texto original. |
| No hay revisiones de Pull Request registradas en GitHub. | Las consultas a los PR #1 a #5 devuelven listas de reviews vacías. | La revisión de Leonardo no es verificable como evento de GitHub; solo se cita en la documentación. |
| La rama funcional no está fusionada. | `origin/dev` está en `b885345`; `feat/modelos-tps-base` termina en `f60d20a`; no hay PR para esa rama. | `dev` y `main` no ejecutan todavía la capa funcional. |
| El README anterior hablaba de “presupuesto disponible” en el DSS. | No hay campo de presupuesto en los modelos ni parámetro en `comparar_proveedores`. | Esta versión retira esa afirmación: el DSS muestra costos, pero no valida presupuesto. |

### 3.6 Estado de la documentación

| Documento | Estado | Contenido |
|---|---|---|
| `README.md` | Actualizado en esta entrega | Descripción, alcance, TPS/MIS/DSS, auditoría, ejecución, casos y equipo. |
| `docs/modelo-datos.md` | Vigente; alineado en reglas | Referencia vinculante de los siete modelos, campos y restricciones; solo difiere el nombre de un `UniqueConstraint`. |
| `docs/revision-modelo-datos.md` | Decisiones vigentes; una sección desactualizada | 12 decisiones registradas como aprobadas, matriz de relaciones y pendientes de ratificación. |
| `docs/arquitectura.md` | Desactualizado | Conserva el estado de “preparación” y la lista de implementación pendiente. |
| `docs/bpmn-auditoria.md` | Solo en rama/PR #5 | BPMN y auditoría; no está en `dev` ni en esta rama. |
| Revisión original de Leonardo | Ausente | No fue incorporada al repositorio. |

### 3.7 Decisiones pendientes de ratificación

| Tema | Estado actual en el código | Qué falta |
|---|---|---|
| Política de `registrado_por` | `SET_NULL`, FK opcional a `auth.User` | Ratificar si se conserva o cambia; no se aprobó `PROTECT`. |
| Criterio de vida útil del DSS | Implementación provisional en `inventario/services.py`, marcada como provisional | Definir y aprobar cómo se compara `vida_util_dias` con `dias_entrega`. |
| Catálogo de especialidades | `Consulta.especialidad` es texto obligatorio, sin `choices` | Aprobar el catálogo y sus valores. |
| Texto original de la revisión | Sección reservada en `docs/revision-modelo-datos.md` | Anexar el documento de Leonardo Cruz. |
| BPMN | Documento en PR #5, no fusionado | Corregir la referencia al MIS y fusionar el PR. |
| Integración de la rama funcional | `feat/modelos-tps-base` sin PR | Abrir PR hacia `dev`, revisar y fusionar; después `dev` → `main`. |

---

## 4. Ejecución reproducible y casos de prueba

### 4.1 Requisitos

- Python 3.12 o superior.
- Git.
- `pip`, incluido con Python.
- Conexión a Internet para descargar Django y Bootstrap por CDN.

Verificar Python:

```powershell
python --version
```

### 4.2 Obtener la rama funcional

La capa funcional **no está en `dev` ni en `main`**. Para reproducir esta entrega:

```powershell
git clone https://github.com/ssvv105/ERP-ACADEMICO.git
cd ERP-ACADEMICO
git fetch origin
git switch feat/modelos-tps-base
git pull origin feat/modelos-tps-base
```

Si la rama no existe localmente, el comando `git switch feat/modelos-tps-base` la crea siguiendo a `origin/feat/modelos-tps-base`.

### 4.3 Crear el entorno e instalar dependencias

Desde la raíz del proyecto:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

No es obligatorio activar el entorno si se invoca directamente `.\venv\Scripts\python.exe`.

### 4.4 Migrar, crear usuario y cargar datos demo

```powershell
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
.\venv\Scripts\python.exe manage.py poblar_vetcore
```

`createsuperuser` es opcional si no se usará `/admin/`. `poblar_vetcore` es idempotente: puede ejecutarse varias veces sin duplicar los datos de demostración.

En una base recién migrada, el comando deja:

- 2 clientes y 2 mascotas;
- 7 productos (stock suficiente, stock bajo, vencido, sin stock e inactivo);
- 7 proveedores alternativos;
- 4 consultas en 3 especialidades;
- 10 movimientos (entradas iniciales y salidas vinculadas a consultas).

### 4.5 Iniciar el servidor

```powershell
.\venv\Scripts\python.exe manage.py runserver
```

Abrir `http://127.0.0.1:8000/`. Para detener el servidor: `Ctrl + C`.

| Destino | URL |
|---|---|
| Página de inicio | `http://127.0.0.1:8000/` |
| Clientes y mascotas | `http://127.0.0.1:8000/clientes/` |
| Nuevo cliente | `http://127.0.0.1:8000/clientes/nuevo/` |
| Inventario | `http://127.0.0.1:8000/inventario/` |
| Entrada de inventario | `http://127.0.0.1:8000/inventario/entradas/` |
| Kardex | `http://127.0.0.1:8000/inventario/kardex/` |
| Proveedores alternativos | `http://127.0.0.1:8000/inventario/proveedores/` |
| Consultas médicas | `http://127.0.0.1:8000/medicina/` |
| Nueva consulta | `http://127.0.0.1:8000/medicina/nueva/` |
| MIS | `http://127.0.0.1:8000/mis/` |
| DSS | `http://127.0.0.1:8000/dss/` |
| Administrador | `http://127.0.0.1:8000/admin/` |

### 4.6 Ejecutar las pruebas

```powershell
.\venv\Scripts\python.exe manage.py test
```

Resultado esperado en este commit:

```text
Ran 57 tests
OK
```

Las pruebas usan una base temporal y no modifican `db.sqlite3`.

### 4.7 Caso válido: consulta con tratamiento

1. Ejecutar `poblar_vetcore`.
2. Abrir `/inventario/` y anotar la existencia de **Amoxicilina 250 mg** (en una base demo nueva: `20.00`).
3. Abrir `/medicina/nueva/`.
4. Seleccionar la mascota **Luna**, especialidad **Medicina general**, escribir un diagnóstico y agregar un tratamiento con **Amoxicilina 250 mg** y cantidad `2.00`.
5. Enviar el formulario.

**Resultado esperado:**

- mensaje de éxito con el código `CON-...`;
- redirección al detalle de la consulta;
- el detalle muestra el tratamiento y su movimiento `MOV-...`;
- la existencia de Amoxicilina baja de `20.00` a `18.00`;
- el kardex muestra una salida de `2.00` enlazada a la consulta.

### 4.8 Caso de excepción: vencido, sin stock o atomicidad

**Producto vencido**

1. Abrir `/medicina/nueva/`.
2. Usar **Ibuprofeno veterinario (vencido)** con cantidad `1.00`.
3. Enviar.

**Resultado esperado:** mensaje de error que indica que el producto está vencido. No se crea la consulta, no se crea movimiento y la existencia del producto no cambia.

**Producto sin stock**

1. Abrir `/medicina/nueva/`.
2. Usar **Producto sin stock (demo excepción)** con cantidad `1.00`.
3. Enviar.

**Resultado esperado:** mensaje de stock insuficiente con la existencia disponible (`0.00`). No se crea la consulta ni el movimiento.

**Atomicidad**

1. Abrir `/medicina/nueva/`.
2. Agregar un tratamiento válido (por ejemplo, Amoxicilina `1.00`) y otro inválido (Ibuprofeno vencido `1.00`) en la misma consulta.
3. Enviar.

**Resultado esperado:** la operación se rechaza completa. No queda consulta, no queda tratamiento, no queda movimiento y la existencia de Amoxicilina no cambia.

El producto **Producto inactivo (demo excepción)** no aparece en el formulario porque la vista solo ofrece productos activos; la regla de rechazo por inactividad se verifica en el servicio y en las pruebas automatizadas.

### 4.9 Entrada inicial y movimientos

1. Abrir `/inventario/nuevo/`.
2. Crear un producto con existencia inicial `5.00`.
3. Guardar y revisar `/inventario/kardex/`.

**Resultado esperado:** el producto recibe un código `PRO-...` y se crea un movimiento de entrada `MOV-...` por `5.00`, sin consulta. Si el producto se crea con existencia `0.00`, no se genera movimiento inicial.

Las entradas posteriores se registran en `/inventario/entradas/`; también crean un movimiento de entrada sin consulta y actualizan la existencia de forma atómica.

### 4.10 MIS y DSS con los datos demo

**MIS**

1. Abrir `/mis/`.
2. Revisar el período seleccionado y cambiar de mes si es necesario.

**Resultado esperado:** dos tablas, una por indicador, con fórmula, pregunta de gestión, valores y porcentajes. En una base demo nueva del mismo mes, **antes de registrar las consultas de los casos 4.7 a 4.9**: 4 consultas (Medicina general 1, Dermatología 1, Traumatología 2) y 13 unidades consumidas (Amoxicilina 3, Solución fisiológica 2, Meloxicam 8). Los valores dependen del período y de las consultas que se hayan registrado después.

**DSS**

1. Abrir `/dss/`.
2. Seleccionar **Meloxicam 2 mg (demo DSS)**.
3. Revisar las dos alternativas y el escenario +30 %.

**Resultado esperado:** se muestran dos proveedores, la demanda base, la demanda con +30 %, las unidades a pedir, el costo total, el tiempo de entrega, el pedido mínimo, el riesgo y la restricción de vida útil. Con los datos demo, la alternativa de menor costo total es **Farmacéutica Andina** (7 días de entrega), mientras **Distribuidora VetSalud** entrega en 2 días pero tiene mayor costo total. La recomendación prioriza costo; el riesgo y la vida útil se muestran para que la persona decida.

---

## 5. Equipo, aportes y evidencia

### 5.1 Roles y aportes verificables

La siguiente tabla distingue el **rol declarado en el plan** del **aporte que puede verificarse en Git/GitHub**. No se asignan aportes sin evidencia.

| Integrante | GitHub | Rol declarado | Aporte verificable | Evidencia | Límite de la evidencia |
|---|---|---|---|---|---|
| **Santiago Vásconez** | `@ssvv105` | Administrador del repositorio y responsable técnico | Modelo relacional, documentación, implementación de modelos, TPS, MIS, DSS, interfaz y pruebas | PR #2, PR #3 y PR #4; commits `0fe512d`, `9b943e3`, `0550ac0`, `f60d20a`, `ede0816` | Concentra la mayor parte de la autoría del historial inspeccionado. |
| **Henry Ariel Ramírez** | `@elarielillo` | Programador (según el plan inicial) | Plan inicial del proyecto: alcance, TPS, MIS, DSS, modelo y cronograma | PR #1; commit `6772be5` | No se encontraron commits de código con su autoría en el historial inspeccionado; no se le atribuyen módulos. |
| **Leonardo Cruz** | `@leotrex090` | Supervisor / revisor | BPMN y auditoría del repositorio en una rama no integrada | PR #5; commits `521d500`, `cc83e89`; `docs/bpmn-auditoria.md` | La revisión técnica se cita en `docs/revision-modelo-datos.md`, pero el texto original no está en el repositorio y no hay una revisión de PR registrada en GitHub. |

### 5.2 Pull Requests y estado real

| PR | Rama | Autor | Estado | Contenido |
|---|---|---|---|---|
| #1 | `docs/readme-plan` | `@elarielillo` | Fusionado | Plan inicial del proyecto. |
| #2 | `docs/modelo-datos-ajustado` | `@ssvv105` | Fusionado | Modelo inicial de cinco colecciones, reemplazado después por el modelo relacional. |
| #3 | `feat/implementacion-django-base` | `@ssvv105` | Abierto | Base técnica Django + SQLite; la implementación continuó en `feat/modelos-tps-base`. |
| #4 | `docs/revision-modelo-datos` | `@ssvv105` | Fusionado | Auditoría de coherencia y registro de las 12 decisiones. |
| #5 | `docs/bpmn-auditoria-final` | `@leotrex090` | Abierto | Documento BPMN y auditoría; no está fusionado. |

**Comparación de la rama funcional con `dev`:**

`https://github.com/ssvv105/ERP-ACADEMICO/compare/dev...feat/modelos-tps-base?expand=1`

### 5.3 Flujo de trabajo declarado y lo que muestra el historial

**Flujo declarado:**

1. `main` es la versión estable de entrega.
2. `dev` integra el trabajo del equipo.
3. Cada tarea se hace en una rama `feat/...`, `docs/...` o `fix/...`.
4. Se abre un Pull Request hacia `dev`.
5. Otro integrante revisa y aprueba antes de fusionar.
6. Cuando `dev` está estable, se fusiona `dev` → `main`.

**Lo que muestra el historial:**

- Los PR #1, #2 y #4 están fusionados.
- Los PR #3 y #5 están abiertos.
- No hay revisiones de PR registradas en GitHub para #1 a #5.
- La rama funcional `feat/modelos-tps-base` no tiene PR y no está en `dev` ni en `main`.
- La aprobación de las 12 decisiones está asentada en `docs/revision-modelo-datos.md`, pero no como revisión de GitHub.

### 5.4 Cronología verificable

| Fecha | Hecho | Evidencia |
|---|---|---|
| 11 nov 2026 | Commit inicial del repositorio | `d547907` |
| 30 nov 2026 | Plan inicial del proyecto | PR #1; commit `6772be5` de `@elarielillo` |
| 1 dic 2026 | Modelo de cinco colecciones y adaptación inicial | PR #2; commits de `@ssvv105` |
| 2 dic 2026 | Base técnica Django + SQLite y documentación | PR #3; commit `0fe512d` |
| 7 dic 2026 | Modelos, migraciones, admin, TPS y pruebas | `9b943e3` |
| 7 dic 2026 | TPS, MIS, DSS, formularios, vistas y Bootstrap | `0550ac0` |
| 7 dic 2026 | Corrección de barras MIS y tabla de productos | `f60d20a` |
| 7 dic 2026 | Auditoría de coherencia del modelo | `ede0816`; PR #4 |
| 8 dic 2026 | BPMN y auditoría en rama separada | `521d500`, `cc83e89`; PR #5 de `@leotrex090` |

### 5.5 Cobertura de la rúbrica

| Criterio | Evidencia en el repositorio | Estado |
|---|---|---|
| Análisis del sistema: problema, usuarios, justificación, TPS → MIS → DSS | Secciones 1 y 2 de este README | Cubierto en el README; no hay un documento de análisis independiente. |
| BPMN con responsables, decisión y excepción | `docs/bpmn-auditoria.md` solo en PR #5, no fusionado | Parcial: falta integrar y corregir el documento. |
| Modelo de datos | Siete modelos, migraciones y `docs/modelo-datos.md` | Cubierto. |
| Dos módulos con operaciones propias y efecto entre módulos | Medicina e Inventario; TPS atómico y kardex | Cubierto. |
| Trazabilidad con `PROTECT`, códigos y restricciones | Modelos, servicios y pruebas | Cubierto. |
| MIS: dos indicadores con fórmula, período y pregunta | `core/services.py`, `/mis/` y pruebas | Cubierto. |
| DSS: decisión, alternativas, datos y variación de un supuesto | `inventario/services.py`, `/dss/` y pruebas | Cubierto; el criterio de vida útil es provisional. |
| Persistencia en SQLite desde Django | `settings.py`, migraciones y `db.sqlite3` local | Cubierto. |
| Gestión del equipo: roles, aportes y revisión | Sección 5 y PRs #1 a #5 | Parcial: falta una revisión de PR registrada y el texto de Leonardo. |
| Interfaz: navegación, pantallas y mensajes | Plantillas Bootstrap y mensajes de éxito/error | Cubierto. |
| Caso válido y excepción reproducibles | Secciones 4.7 a 4.9 y 57 pruebas | Cubierto. |

### 5.6 Pendientes para cerrar la entrega

1. Abrir un PR de `feat/modelos-tps-base` hacia `dev`, revisarlo y fusionarlo; después fusionar `dev` → `main`.
2. Corregir `docs/arquitectura.md` para que refleje la implementación actual.
3. Alinear el nombre del `UniqueConstraint` de `TratamientosConsulta` entre `docs/modelo-datos.md` y `medicina/models.py`.
4. Actualizar la sección “Pendientes de implementación” de `docs/revision-modelo-datos.md`.
5. Corregir el BPMN del PR #5: el MIS implementado es “consultas por especialidad”, no “cobertura de stock”.
6. Anexar el texto original de la revisión de Leonardo Cruz.
7. Ratificar la política de `registrado_por`, el criterio de vida útil del DSS y el catálogo de especialidades.

---

## Fuentes y trazabilidad

### Documentos del repositorio

- [`docs/modelo-datos.md`](docs/modelo-datos.md) — referencia vinculante de los siete modelos.
- [`docs/revision-modelo-datos.md`](docs/revision-modelo-datos.md) — 12 decisiones registradas y pendientes.
- [`docs/arquitectura.md`](docs/arquitectura.md) — arquitectura; su estado inicial está desactualizado.

### Código relevante

- `core/services.py` — cálculo de los dos indicadores MIS y períodos disponibles.
- `medicina/services.py` — TPS atómico de consulta con tratamientos.
- `inventario/services.py` — entrada de inventario, movimiento inverso y DSS.
- `core/management/commands/poblar_vetcore.py` — datos demo idempotentes.
- `clientes/tests.py`, `core/tests.py`, `inventario/tests.py`, `medicina/tests.py` — 57 pruebas.

### Pull Requests

- PR #1: `https://github.com/ssvv105/ERP-ACADEMICO/pull/1`
- PR #2: `https://github.com/ssvv105/ERP-ACADEMICO/pull/2`
- PR #3: `https://github.com/ssvv105/ERP-ACADEMICO/pull/3`
- PR #4: `https://github.com/ssvv105/ERP-ACADEMICO/pull/4`
- PR #5: `https://github.com/ssvv105/ERP-ACADEMICO/pull/5`

### Comparación de la rama funcional

`https://github.com/ssvv105/ERP-ACADEMICO/compare/dev...feat/modelos-tps-base?expand=1`

---

**Última verificación:** 10 de diciembre de 2026, sobre `feat/modelos-tps-base` (`f60d20a`).

`manage.py check` sin errores · `makemigrations --check` sin cambios · 57 pruebas OK.
