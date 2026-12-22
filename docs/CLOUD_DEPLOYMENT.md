# Instalación aislada y preparación de Render

Estado parcial. PostgreSQL real local en Windows y pruebas de navegador con dobles HTTP y de servicio. No se han creado proyectos externos. Los pasos remotos requieren autorización y validación independiente. Usar solo datos ficticios.

## 1. Entorno

Desde la raíz en PowerShell con Python 3.13 x64. Crear el entorno solo si no existe.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -c constraints-win-py313.txt -e ".[test,ui]"
npm.cmd install --prefix .venv/pg --ignore-scripts @embedded-postgres/windows-x64@17.12.0-beta.19 --no-audit --no-fund
python -m pytest -q
python -m ruff check app scripts tests alembic/cloud alembic/env.py
python -m pip check
git diff --check
```

El paquete npm solo proporciona binarios temporales de PostgreSQL. No se ejecutan scripts npm. Alternativamente definir PG_BIN con el directorio que contiene initdb y pg_ctl de PostgreSQL 17 con ICU. Pytest inicia un clúster nuevo en loopback con puerto aleatorio, autenticación SCRAM y credenciales efímeras, una base por prueba y apagado al terminar. No usa .env ni servicios remotos. Edge instalado es necesario para el recorrido Playwright. Cuatro pruebas de desktop permanecen archivadas. La suite valida el esquema con upgrade repetido y check, y genera OpenAPI en memoria.

El archivo de restricciones fija versiones probadas en Windows. En Linux, instalar solo el proyecto, sin extras de escritorio. Las restricciones no instalan extras por sí mismas. Comprobar disponibilidad de wheels de Pillow y psycopg-binary, compatibilidad de la versión de Python y dependencias en el build de Render. Linux pendiente de ensayo. Para regenerar restricciones en un entorno Windows 3.13 que contenga todos los extras históricos, ejecutar `python -m scripts.lock_windows`.

## 2. Proyecto Supabase Free de pruebas

1. Con autorización, crear un proyecto vacío independiente y elegir región y contraseña administrativa únicas. No activar pagos. Guardar URL, clave publishable y clave secret en un gestor privado. También se admite el formato JWT heredado anon/service_role. Nunca usar service_role como conexión SQL.
2. En Authentication habilitar proveedor email/password, deshabilitar altas públicas y acceso anónimo, proveedores adicionales y enlaces públicos de registro. No configurar recuperación personal. Verificar que signup anónimo falla. Las altas administrativas usan email_confirm. Antes de admitir usuarios verificar el ciclo de alias, login y restablecimiento de [seguridad](AUTH_AND_SECURITY.md).
3. En Storage crear el bucket safinah-private con Public desmarcado, MIME image/webp, máximo 5 MiB y sin políticas de cliente de lectura, listado o escritura. Confirmar que una descarga sin credenciales falla. El adaptador usa el servidor como proxy. Consultar [buckets privados](https://supabase.com/docs/guides/storage/buckets/fundamentals).
4. Desactivar Data API si no se usa, o excluir safinah de los esquemas expuestos. Usar PostgreSQL 15 o superior con ICU y collation und-x-icu. Preferir conexión directa al migrar. Para redes IPv4 elegir el [pooler en modo sesión](https://supabase.com/docs/guides/database/connecting-to-postgres) por 5432, respetando usuario con sufijo de proyecto indicado por Connect. No usar el modo transacción. Exigir sslmode=verify-full y CA confiable, con sslrootcert apuntando al certificado de la consola o a system si la cadena lo admite. No desactivar la verificación.
5. Desde un equipo administrativo con psql, configurar PGHOST, PGUSER, PGDATABASE, PGPORT, PGSSLMODE y PGSSLROOTCERT mediante los valores de Connect. Usar solicitud oculta de contraseña. Ejecutar una vez `psql -W -f scripts/runtime.sql`. Elegir otra contraseña aleatoria para safinah_runtime. Si el rol existe, detenerse y revisar privilegios. No reutilizar roles compartidos.

## 3. Migraciones y cuentas

Si no existe .env, copiar .env.example a .env de manera privada. Usar SAFINAH_MODE=development para la consola de pruebas o demo para el seed. Completar URL y claves Supabase, bucket, origen exacto sin barra final y ambas URL PostgreSQL. El formato remoto es `postgresql+psycopg://USUARIO:CONTRASEÑA@HOST:5432/postgres?sslmode=verify-full&sslrootcert=RUTA_CA` con valores codificados para URL. DATABASE_URL usa safinah_runtime y MIGRATION_URL el propietario de migraciones. Verificar manualmente que ambas apuntan al mismo proyecto autorizado y que no hay esquemas previos. La opción --project coteja la URL de Auth configurada, no certifica la correspondencia de los hosts SQL.

```powershell
python -m alembic heads
python -m alembic upgrade head
python -m alembic current
python -m alembic check
$project = 'https://PROJECT.supabase.co'
python -m scripts.admin bootstrap --project $project --space Taller --user operador
```

La revisión esperada es cloud03. El bootstrap requiere instalación vacía y solicita la contraseña sin eco. Como alternativa al bootstrap en otra instalación vacía, configurar SAFINAH_MODE=demo y ejecutar `python -m scripts.admin demo --project $project`. Se solicitan claves para demo_admin_a, demo_member_a, demo_admin_b y demo_member_b. El seed crea dos espacios y se omite si ambos ya existen. No corrige datos alterados. Para recuperación comprobada por el operador usar `python -m scripts.admin reset --project $project --user operador`.

Antes de servir retirar SAFINAH_MIGRATION_URL del entorno web. No copiar .env a Render. Para desarrollo local con la configuración de pruebas y datos ficticios:

```powershell
python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

Abrir http://127.0.0.1:8000/ingreso y elegir espacio. Comprobar en Registro el actor y la hora. Para revisar fotos desde consola privada usar `python -m scripts.check_photos --project $project --workspace UUID --title Taller --actor operador` en modo development o demo. Compara metadatos y contenidos del espacio sin borrar objetos. Ver también [migración local](MIGRATION_FROM_LOCAL.md).

## 4. Render Free, pendiente de autorización

Revisar render.yaml como Blueprint de un Web Service. El [pre-deploy command](https://render.com/docs/deploys) requiere un servicio pago. Ejecutar Alembic una sola vez por versión desde el entorno administrativo tras verificar backup y ventana de cambio. No ejecutar migraciones desde cada arranque. No se automatiza la publicación.

Configurar solo las variables externas de render.yaml, con SAFINAH_ORIGIN igual al origen HTTPS final exacto y la CA accesible mediante archivo secreto si corresponde. Establecer una versión de Python 3.13 soportada en el entorno. Verificar el host que envía el healthcheck. Uvicorn escucha en 0.0.0.0 y $PORT, ignora forwarded headers y no genera access log. Depende de la terminación TLS de Render. Confirmar redirección HTTP a HTTPS, inaccesibilidad directa del puerto, cookies Secure, healthcheck /api/health, rechazo de hosts ajenos y ausencia de secretos en logs. No publicar hasta validar estos controles.

Los [servicios gratuitos](https://render.com/docs/free) pueden dormirse y presentar arranques en frío. Supabase puede pausar proyectos. Revisar cuotas, límites, certificados, copias y retención antes de cada etapa. Sin pings de mantenimiento, datos persistentes en disco de Render ni garantía de disponibilidad continua.
