# Arquitectura

Un proceso Uvicorn sirve FastAPI. app/main.py construye la aplicación y entrega la plantilla Jinja2. app/static contiene la interfaz y los módulos JS que llaman a la misma API. El navegador conserva solo la preferencia de tema.

app/config.py lee ajustes. app/database.py configura SQLite y crea una sesión SQLAlchemy por solicitud. app/models define tablas, app/schemas valida entradas y respuestas, app/routes traduce HTTP, app/repositories concentra consultas y app/services coordina escrituras y fotos. Las escrituras de inventario adquieren BEGIN IMMEDIATE para serializar comprobaciones y cambios. Alembic administra el esquema fuera del arranque. scripts separa catálogo y demostración.

app/ai define AIProvider y Proposal para doce tipos de operación. Los futuros proveedores solamente propondrán datos. El servidor deberá resolver coincidencias, validar y confirmar antes de ejecutar. No hay proveedor ni ejecutor de propuestas activo.

SQLite simplifica la instalación monousuario y serializa escrituras. Guardar fotografías en disco evita agrandar la base y exige coordinar ambos recursos durante la eliminación.
