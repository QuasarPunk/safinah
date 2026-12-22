# Modelo PostgreSQL

El esquema privado safinah usa UUID. accounts.id coincide con el UUID de Auth. Se conservan username, alias técnico, estado y obligación de cambio inicial. workspaces y memberships asignan un único rol admin o member por cuenta y espacio, con revocación lógica. sessions guarda digest, cuenta, espacio elegido y caducidad. attempts limita intentos. operations rechaza identificadores repetidos por actor y espacio.

Cada categoría, ubicación, ítem, instalación, relación y adjunto pertenece a un espacio. Las FK compuestas incluyen workspace_id y se restringen los borrados. Los nombres de hermanos son únicos sin distinguir mayúsculas, también en la raíz. El slug de categoría es único por espacio. El servicio rechaza ciclos. Los índices cubren jerarquías, referencias, stock y fecha. JSONB guarda plantillas, atributos y etiquetas. Las búsquedas normalizan espacios y minúsculas con ICU.

NUMERIC(15,6) admite nueve enteros y seis decimales. Decimal evita redondear conversiones no representables. Individuales valen uno. Las asignaciones se calculan desde relaciones no descriptivas en millonésimas. El saldo libre es la cantidad física menos las reservas. El motor impide saldos negativos y verifica unidades discretas.

Los triggers escriben inventory_movements por fila afectada con UUID del recurso, etiqueta breve, actor, username, instante UTC, operación, campos técnicos seleccionados y correlación. Una división o fusión agrupa varias filas bajo el mismo identificador. No sumar ambas como consumo. La etiqueta persiste sin FK al recurso. No se copian fichas ni notas. Una corrección produce un nuevo evento. El registro muestra hora argentina.

## Sprint 04

Préstamos por espacio, recurso, cantidad, cuenta responsable, registrador y fechas de salida, vencimiento opcional y devolución. Evitar doble descuento con asignaciones. Observaciones separadas y editables sin domicilios. Eliminar exigirá resolver asignaciones y préstamos, excluir de activos, registrar actor y fecha y crear notificaciones internas privadas persistentes para administradores. Solo estos podrán restaurar antes de 30 días. Purga idempotente administrada independiente de Render con reintentos de Storage y evidencia mínima duradera.
