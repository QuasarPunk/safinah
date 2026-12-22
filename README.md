# Safinah — Inventario y registro

**Inventario inteligente de recursos personales e institucionales.**

Safinah es una aplicación web de código abierto para incorporar, organizar, localizar y administrar recursos compartidos con facilidad. Combina un inventario estructurado, un registro de movimientos atribuibles a usuarios y un asistente de inteligencia artificial multimodal.

La aplicación está pensada para talleres, laboratorios maker, oficinas y usuarios individuales. El primer piloto institucional previsto es el laboratorio de Viedma Digital, inicialmente con datos ficticios.

> Estado del proyecto: desarrollo activo. La versión local v0.2.0 constituye la base técnica existente. El Sprint 03 inicia la transición hacia una aplicación cloud-first, multiusuario y posteriormente instalable como PWA. Las capacidades descritas como objetivo no deben confundirse con funcionalidades ya verificadas.

## 1. Objetivos

- Reducir la carga manual de información mediante instrucciones en lenguaje natural, fotografías, audio y documentos.
- Conocer qué recursos existen, cuántos quedan, dónde se encuentran, en qué estado están y quién los tiene bajo su custodia.
- Registrar los movimientos relevantes del inventario y atribuirlos al usuario autenticado que los realiza.
- Permitir el uso individual e institucional mediante espacios de trabajo independientes.
- Ofrecer una aplicación accesible desde computadoras y teléfonos sin depender de equipos personales encendidos.
- Mantener una arquitectura modular, sencilla, segura y económicamente sostenible.

## 2. Recursos admitidos

| Tipo | Ejemplo |
| --- | --- |
| Activo individual | PC, Raspberry Pi 5, impresora 3D, soldador, teléfono |
| Existencias agrupadas | 200 resistencias de 100 Ω, 12 microservos, jumpers |
| Consumible | Filamento PLA negro, estaño, adhesivos |
| Componente con especificaciones | Arduino UNO defectuoso, memoria RAM de 16 GB |
| Equipo con componentes asociados | PC con fuente, procesador, SSD y memoria RAM |
| Software instalado | Linux, VLC, Adobe Premiere Pro, Ollama y sus modelos |
| Herramienta u objeto diverso | Llave Allen de 12 mm, juguete impreso en PLA Flex |

Cada recurso puede tener nombre, categoría, ubicación, marca, modelo, cantidad, unidad, condición física, estado operativo, especificaciones técnicas, etiquetas, observaciones, relaciones y adjuntos autorizados.

El sistema distingue activos individuales, existencias agrupadas y consumibles. La disponibilidad libre se calcula considerando existencias, asignaciones y préstamos activos; no se confunde con la condición física ni con el funcionamiento. No se inventan datos desconocidos.

## 3. Espacios de trabajo (workspaces)

Una instalación podrá administrar varios inventarios independientes. Una misma cuenta podrá pertenecer a más de un workspace y tener un rol distinto en cada uno.

Ejemplos: inventario personal, laboratorio de robótica, oficina o depósito institucional. Cada workspace tiene sus propios recursos, categorías, ubicaciones, miembros, movimientos, préstamos, observaciones, notificaciones y papelera.

Los datos de un workspace no deben ser accesibles desde otro sin una pertenencia autorizada. El aislamiento se aplica en el backend y la base de datos, no solamente en la interfaz.

## 4. Usuarios, autenticación y permisos

No existen visitantes, acceso anónimo de lectura, inventarios públicos ni registro abierto. Toda consulta de equipamiento requiere una cuenta autenticada, activa y autorizada en el workspace correspondiente. No se prevé participación de menores de edad.

El usuario inicia sesión exclusivamente mediante **nombre de usuario y contraseña**. No se solicitan nombres reales, correo electrónico personal, teléfono, domicilio, documento de identidad ni otros datos personales. Se recomienda utilizar identificadores internos o seudónimos. Las contraseñas nunca se guardan ni se registran en texto plano.

La administración de cuentas comprende alta autorizada, activación, revocación de membresías y restablecimiento de contraseña sin depender de correo personal. El rol se define por workspace.

| Operación | Usuario autorizado | Administrador del workspace |
| --- | :---: | :---: |
| Consultar inventario, registro y disponibilidad | Sí | Sí |
| Crear y modificar recursos | Sí | Sí |
| Registrar consumos, roturas, ajustes y traslados | Sí | Sí |
| Gestionar software, componentes y observaciones | Sí | Sí |
| Registrar préstamos y devoluciones | Sí | Sí |
| Confirmar propuestas de IA e importaciones | Sí | Sí |
| Enviar ítems a la papelera | Sí | Sí |
| Consultar y restaurar la papelera | No | Sí |
| Recibir notificaciones privadas de eliminación | No | Sí |
| Autorizar o revocar miembros | No | Sí |
| Administrar configuración del workspace | No | Sí |
| Alterar o borrar el registro de movimientos | No | No |

Los permisos se comprueban en cada operación del servidor. El administrador de un workspace no adquiere autoridad sobre otros. El aprovisionamiento inicial de la instalación y del primer administrador es una operación controlada, no un registro público.

### Identidad técnica

La integración prevista utiliza Supabase Auth como servicio de credenciales, con una adaptación de nombre de usuario a un identificador interno no personal si el proveedor lo requiere. Este detalle es exclusivamente del backend y no modifica la experiencia de inicio de sesión. Su viabilidad debe verificarse en el Sprint 03; no se pedirá un correo real como solución alternativa automática.

## 5. Registro de movimientos

El inventario representa el estado actual; el registro explica cómo llegó a ese estado.

Se registran, entre otras operaciones, altas, ediciones, reposiciones, consumos, agotamientos, retiros, devoluciones, traslados, roturas, reparaciones, ajustes, cambios de software o componentes, eliminaciones y restauraciones.

Cada evento incluye un identificador, workspace, recurso o referencia afectada, tipo de operación, identificador y nombre de usuario del actor, fecha y hora del servidor y los datos mínimos necesarios para comprender el cambio (por ejemplo, cantidad anterior y posterior). Puede incluir una observación pertinente.

Los movimientos se generan en el backend dentro de la misma transacción que la modificación de datos. Ningún cliente ni modelo de IA puede elegir el actor de auditoría. El registro es de solo lectura para los usuarios y administradores; las correcciones se realizan mediante nuevos movimientos.

No se conservan conversaciones, prompts, respuestas de IA, grabaciones ni historiales de navegación. El registro de actividad no es un historial del chat.

## 6. Préstamos y observaciones

Un préstamo conserva el recurso como parte del inventario y reduce su disponibilidad libre mientras está bajo custodia.

Cada préstamo identifica el recurso, cantidad, usuario que lo retira, usuario que registra la operación, fecha de retiro, fecha de devolución prevista opcional, estado y fecha de devolución efectiva. Solo se admiten usuarios autorizados del mismo workspace. No se almacenan domicilios ni otros datos personales.

Las observaciones complementan las fichas y movimientos. Ejemplo: «Me lo llevo a casa hasta el lunes». El responsable y la fecha de devolución, cuando corresponda, se registran además en campos estructurados. No deben incluir direcciones, credenciales ni información personal.

El sistema debe impedir sobreasignaciones y retiros incompatibles con las existencias o asignaciones vigentes.

## 7. Eliminación, notificaciones y papelera

Cualquier usuario autorizado puede eliminar un ítem de su workspace. La acción requiere confirmación y produce simultáneamente:

1. La exclusión del ítem del inventario activo.
2. Un movimiento que identifica quién eliminó qué y cuándo.
3. Una notificación privada dentro de Safinah para los administradores autorizados del workspace.
4. La incorporación del ítem a una papelera recuperable durante 30 días.

Solo los administradores pueden acceder a la papelera y restaurar recursos. Las notificaciones se consultan dentro de la aplicación, sin correo, SMS ni notificaciones push en el MVP. No son públicas ni visibles para usuarios sin el rol correspondiente.

Al vencer los 30 días (contados desde la eliminación), una tarea programada independiente de la actividad del frontend purga el recurso y los archivos que le correspondan. La restauración deja de estar disponible al vencimiento aunque la limpieza física aún esté pendiente. La purga conserva un evento mínimo de auditoría, no una copia recuperable de la ficha. La limpieza debe tolerar reintentos y fallos parciales.

Se conserva la evidencia mínima de quién eliminó el recurso, su referencia/nombre y cuándo. La restauración también se registra. La retención de copias de seguridad e infraestructura se documentará por separado; la eliminación funcional no implica borrado forense inmediato.

No se deben eliminar ítems con préstamos o asignaciones activas sin resolver previamente esas dependencias. Las existencias agotadas permanecen en el inventario con cantidad cero; no equivalen a una eliminación.

## 8. Asistente inteligente

El asistente será una interfaz central de Safinah. Gemini API es el proveedor inicial seleccionado; los servicios de negocio se mantienen desacoplados para permitir otras integraciones futuras.

### Entradas

- Texto en lenguaje natural.
- Fotografías y etiquetas técnicas.
- Audio breve: grabar, interpretar y responder por escrito; sin almacenar la grabación ni generar audio de respuesta.
- Documentos: Word (.docx), PDF, Markdown (.md), texto (.txt), CSV y Excel (.xlsx), con limitaciones de extracción explicitadas. Los PDF escaneados requieren OCR o visión compatible; no se presupone su lectura completa.

### Consultas de ejemplo

- «¿Tenemos llave Allen del 12?»
- «¿Dónde está el PLA negro?»
- «¿Quedan microservos en buen estado?»
- «¿Quién tiene la Ender 3 Pro?»
- «Agregá 200 resistencias de 100 Ω al laboratorio».
- «Se agotó el filamento rojo».
- «Instalé VLC en la PC de trabajo».

Las consultas deben basarse en el inventario autorizado. La IA interpreta instrucciones y propone acciones estructuradas; el backend resuelve coincidencias, verifica roles, valida los datos y ejecuta las operaciones. La IA nunca ejecuta SQL arbitrario ni determina permisos. Las escrituras requieren confirmación; las consultas de solo lectura no modifican datos.

### Importación de documentos

Al adjuntar un documento, Safinah muestra los recursos interpretados en una vista previa editable. Cada propuesta puede confirmarse individualmente, excluirse, corregirse o confirmarse junto con todas las restantes seleccionadas. Los datos no se incorporan antes de la autorización.

Se distinguen existencias reales, listas de compras, materiales requeridos y especificaciones de referencia. Las coincidencias se revisan y la reimportación no incrementa cantidades automáticamente. Los archivos se procesan temporalmente y se descartan salvo que el usuario decida conservar un adjunto técnico autorizado.

### Privacidad y cuotas de IA

Solo se procesa información técnica no confidencial y no se envían credenciales, nombres de usuario, identificadores de responsables ni registros personales al proveedor. Las respuestas sobre custodia o autoría se completan localmente con datos autorizados del servidor. El proveedor de IA es externo y está sujeto a sus condiciones y límites de uso. La aplicación manual debe funcionar si la IA no está disponible. No se realiza fallback pago automático.

## 9. Arquitectura objetivo

```mermaid
flowchart TD
    A[PC / Teléfono / Tablet] -->|HTTPS| B[Safinah Web / PWA]
    B --> C[FastAPI en Render]
    C --> D[Servicios de inventario y autorización]
    D --> E[PostgreSQL en Supabase]
    C --> F[Supabase Auth]
    D --> G[Supabase Storage privado]
    C --> H[Gemini API]
    I[Tarea programada de purga] --> E
    I --> G
```

| Capa | Tecnología seleccionada |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn |
| Interfaz | Jinja2, HTML, CSS, Bootstrap, JavaScript |
| Base de datos | PostgreSQL en Supabase |
| ORM y migraciones | SQLAlchemy, Alembic |
| Validación | Pydantic |
| Autenticación | Supabase Auth mediante adaptación de username |
| Archivos | Supabase Storage privado |
| IA | Gemini API (modelo configurable) |
| Alojamiento | Render |
| Tareas programadas | Supabase Cron o mecanismo administrado equivalente validado |
| Distribución móvil | PWA sobre HTTPS |
| Pruebas | Pytest, Playwright |
| Código y documentación | GitHub |

El motor de inventario existente se reutiliza. SQLite y el ejecutable de Windows pertenecen a la etapa local v0.2.0: no son prioridades de la nueva arquitectura ni deben mantenerse como un producto paralelo. La aplicación cloud usa una sola base de datos centralizada y no depende de una computadora personal encendida.

## 10. MVP gratuita y disponibilidad

La primera versión se diseña para planes gratuitos de Render, Supabase y Gemini, con datos ficticios durante el lanzamiento inicial. No incluye suscripciones, publicidad, cobros ni funcionalidades comerciales.

Los planes gratuitos pueden suspender servicios por inactividad, limitar almacenamiento o consumo y presentar arranques en frío. Por eso la MVP no promete disponibilidad 24/7 garantizada. Requiere Internet; no se incluyen escrituras offline ni sincronización de bases locales.

Se minimiza el número de fotografías y su tamaño. Los adjuntos se conservan solo cuando aporten valor técnico. El sistema aplicará límites configurables y compresión de imágenes sin perder legibilidad de etiquetas. Los audios y documentos utilizados solo para interpretación no se archivan.

Render no es almacenamiento persistente: los datos y archivos definitivos deben residir en PostgreSQL y Storage. Las tareas de limpieza no pueden depender de que alguien abra Safinah. Cuando la institución necesite mayor disponibilidad, capacidad o garantías de servicio se evaluarán planes pagos, sin cambiar el motor de negocio.

## 11. Seguridad y operación

- HTTPS en producción; sesiones seguras, protección CSRF, validación de orígenes y controles de acceso en servidor.
- Sin lectura anónima, registro público, buckets públicos ni credenciales administrativas en clientes.
- Aislamiento entre workspaces, claves foráneas coherentes y operaciones transaccionales.
- Control de concurrencia para evitar pérdidas de stock, préstamos duplicados y modificaciones simultáneas inconsistentes.
- Adjuntos privados con validación de contenido, límites y acceso autorizado.
- Claves de infraestructura e IA únicamente en configuración del servidor; nunca en el repositorio ni en el frontend.
- Datos institucionales separados del código; pruebas y demos con datos ficticios y almacenamiento aislado.
- Diagnósticos técnicos mínimos sin contraseñas, contenido de chat, audios ni información privada.
- Recuperación y copias de seguridad según capacidades del entorno y política institucional; restauración probada antes de depender del sistema en producción.

## 12. Desarrollo y documentación

El repositorio conserva el código, migraciones, pruebas, documentación, recursos visuales autorizados y datos de demostración ficticios. Las instrucciones operativas se mantienen en `AGENTS.md`.

Estructura orientativa (ajustar a la implementación vigente):

```text
app/               # Aplicación, modelos, repositorios, servicios y rutas
alembic/           # Migraciones
Archivos/          # Identidad visual y logotipo vigentes
docs/              # Arquitectura, modelo de datos, seguridad y hoja de ruta
scripts/           # Herramientas de desarrollo y administración
tests/             # Pruebas aisladas
.env.example       # Configuración de ejemplo sin secretos
pyproject.toml     # Dependencias y configuración del proyecto
README.md
AGENTS.md
```

### Instalación y configuración

La base v0.3.0 está en validación. Consultá el [informe del Sprint 03](docs/SPRINT_03.md) con 41 pruebas aprobadas y cuatro históricas omitidas. Seguí la [guía operativa](docs/CLOUD_DEPLOYMENT.md) para preparar PostgreSQL, configurar Supabase, inicializar cuentas, cargar la demo y arrancar FastAPI. [Seguridad](docs/AUTH_AND_SECURITY.md) y [transición opcional](docs/MIGRATION_FROM_LOCAL.md). Supabase remoto, compatibilidad del alias y Render siguen pendientes. No usar con inventario real.

Pruebas aisladas en Windows con Python 3.13, Node/npm y Edge, desde la raíz y con el entorno virtual activado.

```powershell
python -m pip install -c constraints-win-py313.txt -e ".[test,ui]"
npm.cmd install --prefix .venv/pg --ignore-scripts @embedded-postgres/windows-x64@17.12.0-beta.19 --no-audit --no-fund
python -m pytest -q
python -m ruff check app scripts tests alembic/cloud alembic/env.py
python -m pip check
git diff --check
```

El paquete auxiliar aporta binarios PostgreSQL 17.12 solo para pruebas. Se puede definir PG_BIN con la ruta a binarios propios en su lugar.

Los valores de configuración reales deben residir en el entorno privado. No se debe ejecutar una migración ni un seed de prueba sobre un inventario institucional. La instalación local v0.2.0 se conserva mediante Git como referencia histórica.

### Hoja de ruta

| Sprint | Objetivo | Estado de referencia |
| --- | --- | --- |
| 01 | Fundación e inventario local | Implementado según informe de desarrollo |
| 02 | Motor avanzado y prototipo de escritorio | Implementado según informe de desarrollo |
| 03 | PostgreSQL, Supabase, workspaces, autenticación, almacenamiento y auditoría base | Parcial, validación cloud pendiente |
| 04 | Préstamos, observaciones, registro completo, papelera y notificaciones | Planificado |
| 05 | Despliegue cloud, PWA y acceso móvil | Planificado |
| 06 | Gemini, chat multimodal e importación documental | Planificado |
| 07 | Piloto institucional y validación con usuarios adultos autorizados | Planificado |
| 08 | Estabilización, documentación y publicación de versión estable | Planificado |

Los sprints se consideran completados únicamente tras verificar sus criterios de aceptación. No se habilitan operaciones destructivas ni acceso institucional antes de disponer de sus controles correspondientes.

## 13. Identidad visual

Safinah conserva su paleta editorial y técnica. Los recursos visuales válidos son el **nuevo logotipo y la nueva propuesta de identidad estética** presentes en `Archivos/` o en la carpeta equivalente del repositorio. Los recursos anteriores fueron retirados intencionalmente por el autor; no deben recuperarse ni utilizarse como fuente vigente.

La interfaz debe conservar los colores reales del nuevo logotipo, respetar su proporción, evitar filtros monocromáticos y funcionar en temas claro y oscuro. Los nombres de archivo y formatos concretos se verifican en el repositorio antes de modificar referencias.

## 14. Contribuciones y licencia

Safinah es un proyecto de código abierto destinado a compartirse libremente en GitHub. Las contribuciones deben preservar la privacidad, la modularidad, el aislamiento de datos y los controles de inventario. No se incluyen inventarios reales, fotografías institucionales ni claves de acceso en issues, ejemplos o commits.

Consultar el archivo `LICENSE` del repositorio para conocer los términos aplicables. Si aún no existe, la licencia específica debe formalizarse con autorización del titular antes de distribuir el código como software libre; no se presume una licencia no aprobada.

## 15. Referencias técnicas

- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLAlchemy](https://docs.sqlalchemy.org/)
- [Alembic](https://alembic.sqlalchemy.org/)
- [Supabase](https://supabase.com/docs)
- [Render](https://render.com/docs)
- [Gemini API](https://ai.google.dev/gemini-api/docs)
- [PWA — MDN](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps)

---

**Safinah — Inventario y registro.** Código abierto, conocimiento organizado y responsabilidad compartida.
