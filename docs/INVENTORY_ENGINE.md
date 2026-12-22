# Motor de inventario 0.3.0

Todas las rutas se indican bajo /api. Requieren sesión, membresía activa y para mutaciones Origin, X-Safinah e Idempotency-Key según AUTH_AND_SECURITY.md. OpenAPI se inspecciona en pruebas. Los importes decimales se pueden enviar como cadenas.

## Existencias y ubicaciones

En la ficha guardada, elegí Añadir, Retirar, Ajustar total, Trasladar todo o Trasladar parte. Revisá el resultado y confirmá. Al dividir, la ficha nueva conserva las características técnicas. Las fotos, vínculos y programas permanecen asociados a la ficha original. Los individuales tienen cantidad uno. Un grupo o consumible agotado permanece con cero.

- POST /items/{id}/stock/increase y /decrease reciben quantity positiva. Usá /items/{id}/stock/set para el total absoluto, incluido cero.
- Enviá por ejemplo `{"quantity":"250","unit":"g","expected":"1.25"}` a increase sobre un registro en kg para obtener 1,50 kg si el total anterior era 1,25. Sin unit se usa la unidad de la ficha. expected es opcional y siempre está expresado en la unidad de la ficha. La interfaz lo envía para rechazar confirmaciones desactualizadas.
- POST /items/{id}/move requiere location_id (UUID o null). Omití quantity para el traslado completo. Una cantidad inferior divide el grupo salvo que tenga serie. La operación devuelve source y destination. Si son la misma ficha, contala una sola vez.
- Ante coincidencias de destino, una solicitud sin decisión devuelve 409. Enviá independent en true o merge_id con el UUID de un grupo compatible. destination_expected permite validar el saldo de destino. Al combinar todo queda una ficha de origen a cero.
- POST /matches recibe el cuerpo de creación y acepta destination=true para limitar por ubicación. Compara hasta 50 candidatos por nombre, modelo o serie normalizados, priorizando ubicación y categoría. Muestra diferencias de identidad, atributos, estado, unidad, etiquetas y notas. No es una prueba de identidad. POST /items crea por separado. POST /items/{id}/combine recibe la ficha propuesta y vuelve a verificar compatibilidad bajo bloqueo. No combina individuales ni registros con serie.

| Unidades | Dimensión | Regla |
|---|---|---|
| unit | Conteo | Enteros, también unidad, ud y pieza |
| g, kg | Masa | 1000 g por kg |
| mm, cm, m | Longitud | 10 mm por cm y 1000 mm por m |
| ml, l | Volumen | 1000 ml por l |

Hasta nueve enteros y seis decimales. Se rechazan conversiones que excedan la precisión. Las unidades nuevas se consideran discretas sin conversión. Un rollo no implica una masa conocida. Registrá GB y TB como atributos. El backend bloquea la fila del espacio con FOR UPDATE antes de resolver saldos y relaciones. Cada escritura genera movimientos en la misma transacción. Usan Decimal y suman las asignaciones en millonésimas exactas. La base conserva Numeric(15,6). Las consultas de escritura independientes pueden recibir un error de bloqueo bajo contención prolongada.

## Software, componentes y conexiones

Cada equipo individual admite GET y POST /items/{id}/software. PATCH y DELETE /software/{id} actualizan o eliminan la instalación. name es obligatorio. vendor, version y notes son opcionales. Las versiones diferentes explícitas pueden coexistir. No escribas claves ni credenciales. El sistema no inspecciona el equipo.

GET /items/{id}/relations consulta ambos sentidos. POST /relations crea con source_item_id, target_item_id, relation_type y, opcionalmente, quantity y notes. PATCH y DELETE /relations/{id} editan y eliminan. En la ficha, elegí el recurso y la dirección. La búsqueda de destinos muestra hasta 50 resultados, refiná el nombre si hace falta.

- contains representa padre a componente. installed_in, accessory_of y component_of representan componente a padre. La comprobación orienta cada par de componente a padre para evitar duplicados, relaciones inversas y ciclos.
- connected_to es simétrica, permite redes y no reserva unidades.
- Sin cantidad, la relación es descriptiva. Con cantidad positiva, se asignan unidades del componente. free_quantity equivale a cantidad física menos asignaciones. La disponibilidad requiere saldo libre positivo. Para reducir por debajo de lo asignado, primero editá o eliminá las asignaciones. Quitar el vínculo no elimina los recursos.

## Plantillas y búsqueda

GET /templates ofrece 14 bases. Las categorías con slug coincidente y attribute_schema nulo usan la base correspondiente. En Categorías, desplegá Plantilla de atributos y seleccioná una base o configurá claves, etiquetas, tipo, unidad, descripción, opciones separadas por | y obligatoriedad. Un objeto vacío desactiva las sugerencias. Los tipos son text, integer, decimal, boolean, select y list. En listas separá los valores con coma. Todos los campos predefinidos son opcionales. Los personalizados se mantienen al cambiar de categoría. Cambiar la plantilla no reescribe ítems. PATCH de specifications reemplaza el objeto enviado, por lo que los clientes deben conservar las claves ajenas.

GET /items mantiene limit y offset. Agrega brand, model, tag, attribute, software, version y descendants=true para categorías y ubicaciones anidadas. attribute busca texto en claves y valores JSON de primer nivel. Ejemplo de consulta conjunta de software y versión en la misma instalación:

```text
/api/items?software=Adobe%20Premiere%20Pro&version=2024
```

## Fotografías y bajas

La API entrega WebP por un endpoint autenticado. Verificá referencias con el comando de CLOUD_DEPLOYMENT.md. Se permite quitar fotos, instalaciones, relaciones y nodos sin dependencias. DELETE de ítems está bloqueado hasta el Sprint 04, incluso para administradores. Una cantidad cero conserva la ficha y se marca como agotamiento. El cálculo de saldo incorporará préstamos activos sin descontar dos veces unidades asignadas.
