# Privacidad local

El código y los recursos de marca son públicos. data/safinah.db, data/uploads/, .env y respaldos son privados. Si cambiás las rutas, mantenelas fuera de Git y del directorio estático. Restringí el acceso con permisos del sistema. Cualquier proceso local con acceso a la API puede modificar datos.

No hay historial funcional ni papelera. El asistente no transmite ni persiste instrucciones. Las pantallas usan recursos locales. La documentación Swagger de FastAPI puede solicitar recursos externos al abrir /docs.

Pillow verifica y recodifica JPEG, PNG y WebP sin conservar EXIF. Se conserva el nombre original de la foto en SQLite. Los nombres de disco son aleatorios. El límite inicial de entrada es 10 MiB, 20 millones de píxeles y 8192 por lado. El control de bytes ocurre después del procesamiento multipart.

Al borrar se realiza una copia temporal local para restaurar archivos si falla la operación antes del commit. Un corte abrupto o un segundo fallo durante la recuperación puede dejar archivos residuales o referencias rotas. SQLite y el sistema de archivos no comparten una transacción atómica. La eliminación no garantiza borrado forense ni afecta copias externas.

Un futuro proveedor externo podría recibir imágenes, texto y datos técnicos. Antes de conectarlo habrá que definir consentimiento, minimización, retención y manejo de secretos.
