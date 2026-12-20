# Arquitectura

Un proceso Uvicorn sirve FastAPI. app/main.py construye la aplicación y entrega la plantilla Jinja2. app/static contiene la interfaz y los módulos JS que llaman a la misma API. El navegador conserva solo la preferencia de tema.

app/config.py lee ajustes. app/database.py configura SQLite y crea una sesión SQLAlchemy por solicitud. app/models define tablas, app/schemas valida entradas y respuestas, app/routes traduce HTTP, app/repositories concentra consultas y app/services coordina escrituras y fotos. Las escrituras de inventario adquieren BEGIN IMMEDIATE para serializar comprobaciones y cambios. Alembic administra el esquema fuera del arranque. scripts separa catálogo y demostración.

app/ai define AIProvider y Proposal para doce tipos de operación. Los futuros proveedores solamente propondrán datos. El servidor deberá resolver coincidencias, validar y confirmar antes de ejecutar. No hay proveedor ni ejecutor de propuestas activo.

SQLite simplifica la instalación monousuario y serializa escrituras. Guardar fotografías en disco evita agrandar la base y exige coordinar ambos recursos durante la eliminación.

## Versión 0.2.0

app/routes/advanced.py delega en app/services/operations.py. Los comandos de stock, software, relaciones y coincidencias revalidan sus condiciones durante la escritura serializada. app/services/templates.py valida atributos y app/units.py define las dimensiones. El repositorio filtra y pagina en SQLite mediante CTE recursivas, JSON y comparaciones normalizadas. Las reservas se proyectan desde las relaciones vigentes. La futura IA deberá pasar por los mismos servicios después de confirmar la propuesta.

La entrada app.desktop ejecuta la misma aplicación en Uvicorn en un hilo. El proceso gráfico mantiene un mutex por carpeta de datos y usa WebView2 en el hilo principal. El ejecutable de PyInstaller solo arranca el entorno del proyecto. Las rutas relativas de configuración, recursos y almacenamiento se resuelven desde la raíz. Consultá [escritorio](DESKTOP.md) y [motor](INVENTORY_ENGINE.md).
