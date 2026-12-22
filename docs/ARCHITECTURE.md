# Arquitectura de Safinah 0.3

El navegador carga Jinja, Bootstrap, fuentes y módulos JS locales desde FastAPI. Un solo origen sirve páginas y API. El servidor de Render es efímero. PostgreSQL guarda estado, sesiones y movimientos. Storage conserva fotos técnicas privadas. Auth valida credenciales. La única preferencia persistente del navegador es el tema, además de la cookie HttpOnly.

El backend es el límite de confianza. app/routes traduce HTTP, app/database.py identifica al actor y establece contexto transaccional, app/services valida reglas y app/repositories consulta bajo RLS. Las tareas administrativas usan un proceso separado. El proveedor usa HTTPX sin sesiones globales ni credenciales en el cliente. Psycopg 3 aporta conexión síncrona SQLAlchemy y tipos nativos. Ruff es solo de desarrollo.

Los cambios en PostgreSQL y su auditoría se confirman juntos. Auth y Storage son sistemas externos con compensación y conciliación separadas. Ver [seguridad](AUTH_AND_SECURITY.md), [modelo](DATA_MODEL.md) y [operación](CLOUD_DEPLOYMENT.md).

La línea SQLite y el ejecutable corresponden a v0.2.0. El esquema cloud independiente evita ejecutar triggers SQLite en PostgreSQL. Gemini queda para Sprint 06. Solo podrá proponer cambios estructurados con confirmación, sin permisos, identidad ni SQL elegidos por el modelo.

## Identidad

La referencia vigente es Archivos/Safinah_Identidad_estetica.jpeg. Se usa una copia literal de Archivos/Logo_Safinah.jpeg en app/static/assets/logo.jpeg para cabecera, acceso, asistente y favicon. El libro y los circuitos conservan el color original y la proporción cuadrada. Obsidiana y azul nocturno estructuran el tema oscuro. El claro usa alabastro y tinta. Se conservan Cormorant, Inter y JetBrains locales.
