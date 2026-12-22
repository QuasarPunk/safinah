# Transición opcional v0.2.0

La cadena histórica alembic/versions termina en guard_relations. Usa tipos y triggers de SQLite y queda intacta. La instalación PostgreSQL usa exclusivamente alembic/cloud y su baseline cloud03, con DDL congelado y permisos explícitos. Partir de un esquema vacío y verificar con Alembic. No usar stamp ni apuntar el servidor al archivo anterior.

## Ensayo

Trabajar únicamente con una copia ficticia consistente, cerrada y sin WAL pendiente. No abrir la base local real para probar. En una instalación de desarrollo separada, crear un espacio vacío con bootstrap. Consultar su identificador con GET /api/spaces en una sesión autenticada. Usar el nombre exacto y el administrador activo. El modo production queda bloqueado.

Ejemplo PowerShell con el entorno virtual activado. Reemplazar los identificadores de ejemplo por los de la instalación aislada.

```powershell
$project = 'https://PROJECT.supabase.co'
$space = '00000000-0000-0000-0000-000000000001'
python -m scripts.migrate_local private/ensayo.db --project $project --workspace $space --title Taller --actor operador
```

La previsualización abre SQLite con mode=ro y query_only, y PostgreSQL con una transacción de solo lectura. Verifica revisión, UUID, FK, árboles, categorías, especificaciones, cantidades, vínculos y reservas. Rechaza cualquier fila de adjuntos, incluso si falta su archivo. No intenta copiar fotos antiguas ni modificar la fuente. La comprobación de rutas y migración de esos archivos están pendientes.

Solo después de revisar el destino ficticio y el conteo, ejecutar el mismo comando con `--apply`. Se verifica la contraseña sin eco. Los servicios revalidan los datos, incluidos duplicados y restricciones de base que pueden fallar aunque la previsualización pase. Las categorías base se reutilizan por slug si coinciden. Se generan nuevos UUID y se remapean referencias. Las altas figuran como import del responsable actual. No se reconstruye historial.

El destino con ubicaciones o ítems se rechaza para no mezclar ni duplicar recursos. Cualquier error antes de confirmar revierte el lote PostgreSQL. Si se pierde la respuesta comprobar el registro y las cantidades antes de reintentar. Los contadores de autenticación son independientes. No hay importación automática ni autorización para datos reales.

La prueba tests/test_transition.py usa una base sintética mínima, comprueba el archivo byte por byte, realiza ambas fases y rechaza repetición sobre PostgreSQL temporal.
