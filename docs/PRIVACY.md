# Privacidad local

El código y los recursos de marca son públicos. data/safinah.db, data/uploads/, .env y respaldos son privados. Si cambiás las rutas, mantenelas fuera de Git y del directorio estático. Restringí el acceso con permisos del sistema. Cualquier proceso local con acceso a la API puede modificar datos.

No hay historial funcional ni papelera. El asistente no transmite ni persiste instrucciones. Las pantallas usan recursos locales. La documentación Swagger de FastAPI puede solicitar recursos externos al abrir /docs.

Pillow verifica y recodifica JPEG, PNG y WebP sin conservar EXIF. Se conserva el nombre original de la foto en SQLite. Los nombres de disco son aleatorios. El límite inicial de entrada es 10 MiB, 20 millones de píxeles y 8192 por lado. El control de bytes ocurre después del procesamiento multipart.

Al borrar se trasladan temporalmente los archivos dentro del mismo volumen para restaurar archivos si falla la operación antes del commit. Un corte abrupto o un segundo fallo durante la recuperación puede dejar archivos residuales o referencias rotas. SQLite y el sistema de archivos no comparten una transacción atómica. La eliminación no garantiza borrado forense ni afecta copias externas.

Un futuro proveedor externo podría recibir imágenes, texto y datos técnicos. Antes de conectarlo habrá que definir consentimiento, minimización, retención y manejo de secretos.

La aplicación valida cliente local, Host y Origin, rechaza solicitudes de sitios cruzados y no habilita CORS. Para modificaciones sin Origin usá application/json o la cabecera X-Safinah con valor 1. No habilites proxies ni acceso LAN. No hay autenticación multiusuario. En escritorio se excluyen Swagger y ReDoc y se usa navegación restringida con perfil privado. El navegador o el sistema operativo pueden dejar archivos temporales, especialmente tras interrupciones.

No ingreses licencias ni credenciales en las notas de instalaciones. El diagnóstico de fotos escribe incidencias en la terminal local sin mantener registros. No hay limpieza automática. Los archivos de recuperación residuales y las entradas huérfanas requieren revisión y autorización explícita antes de eliminarlos.
