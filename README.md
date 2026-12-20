# Safinah 0.2.0

Inventario técnico local para talleres y laboratorios. Gestioná existencias, traslados, componentes, software, fichas técnicas y fotografías. El asistente muestra ejemplos y permanece desconectado. Solo se conserva el estado actual.

## Abrir en Windows

Si ya está compilado, hacé doble clic en **dist\Safinah.exe**. No es necesario iniciar Uvicorn aparte. La X de la ventana cierra también el servidor de esa instancia. [Escritorio, compilación y acceso directo](docs/DESKTOP.md) · [Operaciones de inventario](docs/INVENTORY_ENGINE.md).

## Instalación como servidor

Usá Python 3.12 o superior con venv y pip desde la raíz del repositorio. Probado en Windows con Python 3.13.0. Se necesita conexión para instalar paquetes.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c constraints-win-py313.txt -e ".[test]"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

### Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
python -m alembic upgrade head
python -m scripts.seed
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Abrí http://127.0.0.1:8000 y navegá a Inventario. Para reiniciar usá solamente el comando de Uvicorn. Ctrl+C detiene el servidor. Antes de migrar podés copiar .env.example a .env y ajustar SAFINAH_DATABASE, SAFINAH_UPLOADS y los límites en bytes, píxeles y lado máximo. Conservá las rutas privadas en data/. Las variables del proceso tienen prioridad.

La semilla se puede repetir por slug. El inventario empieza vacío. Solo para una base de demostración, ejecutá con el Python del entorno `python -m scripts.demo` tras la semilla. Agrega un sensor ficticio por ejecución.

Sin autenticación. Mantené el servidor en loopback. Nunca publiques la base, fotos, secretos ni datos de equipos. Consultá [privacidad](docs/PRIVACY.md).

## Versiones comprobadas

FastAPI 0.168.3, Uvicorn 0.58.0, SQLAlchemy 2.0.59, SQLite de Python, Alembic 1.20.1, Pydantic 2.14.4, pydantic-settings 2.16.4, Jinja2 3.1.6, Pillow 13.0.0 y python-multipart 0.0.37. Las pruebas usan pytest 9.2.0 y httpx2 2.18.1 para Starlette 1.11.2. Los rangos en pyproject.toml permiten actualizaciones compatibles.

HTML, CSS, JavaScript modular y Bootstrap 5.3.8 (MIT). Inter, Cormorant Garamond y JetBrains Mono en WOFF2 latino vía Fontsource (SIL OFL). Los avisos y licencias de los recursos distribuidos están en app/static/assets junto con la copia del SVG de Archivos.

## API

Documentación interactiva en [/docs](http://127.0.0.1:8000/docs) y esquema en /openapi.json. Todas las rutas siguientes llevan el prefijo /api.

|Ruta|Métodos|
|---|---|
|/health|GET|
|/items|GET, POST|
|/items/{id}|GET, PATCH, DELETE|
|/categories y /locations|GET, POST|
|/categories/{id} y /locations/{id}|PATCH, DELETE|
|/items/{id}/attachments|GET, POST multipart con file y description opcional|
|/attachments/{id}/content|GET|
|/attachments/{id}|DELETE|

Los tres listados principales aceptan limit (1–200, inicial 50) y offset (inicial 0). Items acepta name, category_id, location_id, condition, operational_status y available. Para crear enviá JSON con name y category_id. POST devuelve 201 y X-Possible-Matches para ítems. PATCH conserva campos omitidos y reemplaza los objetos JSON enviados. DELETE devuelve 204. Errores frecuentes incluyen 404 por ausencia, 409 por conflicto, 413 por tamaño, 415 por formato y 422 por validación.

Para las nuevas rutas de existencias, coincidencias, plantillas, software y relaciones consultá el [motor de inventario](docs/INVENTORY_ENGINE.md). El grupo test añade pytest y httpx2. El grupo desktop añade pywebview y build incorpora PyInstaller. ui es opcional para las comprobaciones gráficas con Playwright. La modalidad web puede instalarse solo con `pip install -e .`.

El archivo constraints-win-py313.txt fija versiones directas y transitivas del entorno comprobado en Windows x64 con Python 3.13. Para reproducirlo usá `python -m pip install -c constraints-win-py313.txt -e ".[desktop,build,test,ui]"` en un entorno nuevo. Regeneralo con `python -m scripts.lock_windows` tras verificar los cuatro grupos y `python -m pip check`. No fija hashes, el intérprete, el runtime del sistema ni herramientas aisladas de construcción de pip. No lo apliques en Linux. Las instrucciones de Linux son orientativas. Linux y Raspberry Pi siguen sin pruebas reales.

La IA sigue desconectada. Ver [arquitectura](docs/ARCHITECTURE.md), [modelo](docs/DATA_MODEL.md) y [etapas](docs/ROADMAP.md).
