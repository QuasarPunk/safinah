# Modelo de datos

Las seis entidades usan UUID. Cada conexión activa claves foráneas. Category incluye slug único y esquema JSON opcional. Location y Category admiten un padre de su misma tabla. El servicio recorre ancestros para rechazar ciclos. Las referencias a padres, categorías y ubicaciones bloquean borrados en uso.

Item requiere nombre y categoría. La ubicación puede quedar nula. Marca, modelo, serie, descripción y notas son opcionales. Las especificaciones son un objeto JSON y las etiquetas una lista. Condición física y estado operativo tienen dominios independientes. La disponibilidad equivale a cantidad positiva. Numeric(15,6) admite hasta seis decimales en la API y SQLite puede representar fracciones en coma flotante. Un individual vale uno. Stock y consumibles admiten cero. Unidad, unidades, ud, uds, pieza y piezas exigen enteros.

Las coincidencias comparan nombre, categoría, ubicación, modelo, marca, serie, condición y especificaciones. Nunca se fusionan automáticamente.

Attachment conserva referencia, nombre original, MIME, tamaño y descripción. SoftwareInstallation asocia nombre, proveedor, versión y notas al equipo. Nunca introducir licencias ni credenciales. ItemRelation enlaza dos ítems distintos con tipo, cantidad positiva opcional y notas. Se impiden triples repetidos, conexiones simétricas repetidas y pares contains/component_of inversos redundantes. El borrado de un ítem elimina por cascada dependencias en ambas direcciones y conserva los demás ítems.
