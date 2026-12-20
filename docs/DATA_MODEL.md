# Modelo de datos

Las seis entidades usan UUID. Cada conexión activa claves foráneas. Category incluye slug único y esquema JSON opcional. Location y Category admiten un padre de su misma tabla. El servicio recorre ancestros para rechazar ciclos. Las referencias a padres, categorías y ubicaciones bloquean borrados en uso.

Item requiere nombre y categoría. La ubicación puede quedar nula. Marca, modelo, serie, descripción y notas son opcionales. Las especificaciones son un objeto JSON y las etiquetas una lista. Condición física y estado operativo tienen dominios independientes. La disponibilidad requiere cantidad libre positiva. Numeric(15,6) admite hasta seis decimales en la API y SQLite puede representar fracciones en coma flotante. Un individual vale uno. Stock y consumibles admiten cero. Unidad, unidades, ud, uds, pieza y piezas exigen enteros.

Las coincidencias consideran también unidad, seguimiento, estado operativo, campos descriptivos, especificaciones, categoría y ubicación. Nunca se fusionan automáticamente.

Attachment conserva referencia, nombre original, MIME, tamaño y descripción. SoftwareInstallation asocia nombre, proveedor, versión y notas al equipo. Nunca introducir licencias ni credenciales. ItemRelation enlaza dos ítems distintos con tipo, cantidad positiva opcional y notas. Se impiden triples repetidos, conexiones simétricas repetidas y pares contains/component_of inversos redundantes. El borrado de un ítem elimina por cascada dependencias en ambas direcciones y conserva los demás ítems.

## Semántica de 0.2.0

Se conserva la revisión guard_relations. No hay nuevas columnas ni tablas. assigned es una proyección SQL calculada de las asignaciones, sin persistencia adicional. Las composiciones con cantidad reservan saldo del componente. Las conexiones y los vínculos sin cantidad solo describen. Los servicios impiden composición cíclica, redundancia inversa y sobreasignación.

Category.attribute_schema usa un objeto por clave de atributo. Cada definición incluye label, type, unit, description, values y required. Los valores se almacenan en Item.specifications. La configuración de plantillas no actualiza datos existentes. [Reglas y ejemplos](INVENTORY_ENGINE.md).
