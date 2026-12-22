# Informe técnico del Sprint 03 · v0.3.0

**Dictamen parcial.** La base multiusuario está implementada y probada en PostgreSQL temporal. No habilitar un inventario real. Falta verificar Supabase y la topología de Render.

## Alcance y preservación

Directorio confirmado `C:\Ali Rafiq\Desarrollo Web\Safinah\safinah`, rama main, remoto QuasarPunk/safinah. Se tomó el README reemplazado como fuente funcional y se añadieron instrucciones operativas. Se conservaron las eliminaciones originales y ambos JPEG nuevos. No se leyó ni migró el inventario local. Git ignora data, .env, entornos y binarios. El examen de archivos versionables no encontró patrones de claves Supabase, JWT, claves privadas o contraseñas largas en URI PostgreSQL. No equivale a una auditoría del historial. No se hicieron commits, pushes, despliegues, compras ni builds de escritorio. Falta formalizar LICENSE.

## Implementación

| Módulo | Cambios y alcance |
|---|---|
| Persistencia | app/config.py, database.py, models, repositories, alembic.ini, alembic/env.py y alembic/cloud/baseline.py. PostgreSQL con JSONB, UUID, NUMERIC, índices por espacio, referencias compuestas, zona UTC y RLS. Se preservaron ambas revisiones de SQLite sin stamp. |
| Motor | app/services/inventory.py, operations.py y templates.py conservan las reglas de stock y jerarquías. Bloqueo por espacio para serializar cambios complejos, con menor capacidad de escrituras simultáneas dentro de un mismo espacio. Auditoría por fila correlacionada y protección transaccional de identificadores repetidos. |
| Acceso | app/main.py, routes/api.py, advanced.py, access.py y services/identity.py. Sesiones opacas, verificación de membresía, roles por espacio, revocación, cambio obligatorio de clave temporal, recuperación restringida, CSP, CSRF y control de intentos. Borrado físico de ítems bloqueado por API, FK y permisos SQL. |
| Proveedor | app/services/provider.py e images.py. Alias opaco, HTTP sin sesiones globales, WebP privada por proxy, límites y compensación. Alias, TLS, permisos y recuperación externos pendientes. |
| Interfaz | templates/index.html y access.html, módulos JS de API, acceso e inventario, CSS y logo.jpeg. Administración, espacios, perfil, registro y asistente pendiente. Se retiraron las copias estáticas obsoletas y se corrigieron referencias residuales de escritorio. |
| Operación | scripts/runtime.sql, admin.py, demo.py, seed.py, migrate_local.py y check_photos.py. Instalación, dos espacios de ejemplo, importación restringida y comprobación de fotos. render.yaml, .env.example, .gitignore, pyproject.toml y constraints-win-py313.txt. Psycopg 3 para PostgreSQL, HTTPX para Supabase, Ruff para control de código. Desktop y build siguen opcionales. |
| Pruebas y guías | tests/conftest.py, test_browser.py, test_cloud.py, test_provider.py, test_transition.py y adaptaciones de las pruebas anteriores. scripts/smoke_web.py reutiliza el recorrido. README, AGENTS y documentos de docs actualizados. |

## Evidencia

Entorno Windows, Python 3.13.0, PostgreSQL 17.12 con ICU, Edge headless y Playwright. Resultado final de `python -m pytest -q --tb=short` con **41 aprobadas y 4 omitidas** en 76,04 s. Ruff pasó en app, scripts, tests, alembic/cloud y alembic/env.py. El chequeo general también señala cinco avisos de estilo preexistentes en la migración histórica c30a5b40e959, preservada sin editar. `pip check` y `git diff --check` pasaron. Git informó conversiones LF a CRLF en Windows. Base inicial de 32 pruebas y 33 operaciones REST. OpenAPI final generado en memoria con 41 operaciones y sin rutas de documentación expuestas.

- Migración de cero, upgrade repetido y comparación con modelos. Pruebas bajo safinah_runtime, sin contexto y con conexiones reutilizadas. Peticiones cruzadas, acceso indirecto y datos de dos inventarios. Una cuenta con diferentes roles no puede administrar el segundo inventario. El administrador de este tampoco puede tomar sus credenciales.
- Dieciocho incrementos paralelos sobre una unidad terminan en 19. Dos asignaciones concurrentes sobre una unidad dejan una sola válida. Dos revocaciones mantienen al menos un administrador. Al impedir por restricción SQL el registro de una reposición, el saldo sigue sin cambios. Envío duplicado rechazado y evento de agotamiento atribuible.
- Edge con administrador y miembro, cambio de clave inicial, elección de espacio, alta, stock, división, software, relaciones, coincidencias, plantillas, foto, registro y rechazo tras revocación. Reinicio de Uvicorn en otro puerto local conservando sesión y ficha. Registro a 360 px en ambos temas sin desborde. Imagen de 1024 px sin filtro CSS y copia idéntica al JPEG original. Contraste calculado de texto principal 16,77 a 1 y de botón principal 8,89 a 1. No constituye una auditoría integral de accesibilidad.
- Auth y Storage se sustituyeron por dobles locales y se verificó el adaptador con respuestas HTTP simuladas. La demo se ejecutó dos veces sin duplicados. La transición se ensayó con SQLite mínimo sintético en solo lectura y destino PostgreSQL vacío. La herramienta rechaza bases con fotos antiguas. No se certifica migración integral.
- Se adaptaron expectativas de anonimato, borrado y cascadas, formatos de imagen y acceso a Swagger. Las cuatro pruebas del ejecutable quedan explícitamente omitidas por pertenecer a la revisión local v0.2.0.

## Próximos controles

Seguir [instalación y comandos](CLOUD_DEPLOYMENT.md), [seguridad y recuperación](AUTH_AND_SECURITY.md) y [migración opcional](MIGRATION_FROM_LOCAL.md). Confirmar antes del piloto el alias no entregable, las altas sin mensajes, la revocación, TLS, RLS y Storage privado en un proyecto de pruebas. Revisar credenciales, límites, restauración, disponibilidad y conciliación de fallos externos. Validar Linux y Render únicamente con autorización.

El Sprint 04 debe añadir préstamos y observaciones, bloqueo por dependencias, papelera de 30 días, auditoría y avisos privados persistentes, restauración administrativa y purga independiente con reintentos. Mantener la eliminación deshabilitada hasta verificar el conjunto.
