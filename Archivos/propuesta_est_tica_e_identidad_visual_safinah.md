# Safinah — Propuesta Estética e Identidad Visual

**Concepto rector:** *El manuscrito misceláneo portátil* (del árabe *safīna*, «nave» o cuaderno cosido de saberes diversos).  
**Enfoque visual:** Calidez editorial y rigor de taller. Un equilibrio entre la tinta sobre papel antiguo, el latón de los instrumentos de medición y la sobriedad de una terminal técnica moderna.

---

## 1. Paleta de Colores

La paleta está pensada para funcionar en **dos modos**: una interfaz oscura (ideal para trabajo técnico prolongado, terminales y dashboards) y una versión clara/editorial (ideal para documentación, fichas técnicas y logotipo sobre fondo claro).

### Colores Principales (Núcleo de marca)

| Nombre | Hex | RGB | Rol sugerido |
| :--- | :--- | :--- | :--- |
| **Tinta de Hierro** | `#161A1D` | `22, 26, 29` | Fondo principal (Dark Mode), texto principal en versión clara, trazos de logo. |
| **Pergamino Técnico** | `#F2ECE1` | `242, 236, 225` | Fondo principal (Light Mode), texto principal en Dark Mode. |
| **Azul Índigo de Biblioteca** | `#1F3A52` | `31, 58, 82` | Color estructural de marca, cabeceras, barras laterales y acentos sobrios. |
| **Latón / Ocre de Instrumento** | `#C6923A` | `198, 146, 58` | Acento primario, detalles del logotipo, íconos activos y etiquetas destacadas. |

### Colores de Soporte y Estados (UI / Base de datos)

| Nombre | Hex | RGB | Rol sugerido |
| :--- | :--- | :--- | :--- |
| **Pizarra de Taller** | `#242B31` | `36, 43, 49` | Tarjetas, paneles elevados y modales en Dark Mode. |
| **Arena Suave** | `#E4DCCD` | `228, 220, 205` | Separadores, bordes sutiles y fondos de tabla en Light Mode. |
| **Verde Cardamomo** | `#3F6F58` | `63, 111, 88` | Estado *Operativo / Verificado / En línea*. |
| **Terracota de Sello** | `#A64B3C` | `166, 75, 60` | Alertas, fallos de hardware, piezas *Fuera de servicio* o deprecadas. |
| **Cobre Apagado** | `#9E7440` | `158, 116, 64` | Advertencias, *En mantenimiento* o prototipos sin validar. |

---

## 2. Tipografías Sugeridas

Se recomienda combinar **tres familias** con roles estrictamente separados (todas de acceso libre en Google Fonts o de uso abierto):

### A. Display y Logotipo (Identidad editorial)
* **Opción principal:** **Cormorant Garamond** (pesos *Medium* o *SemiBold*).
  * *Por qué funciona:* Aporta ese aire romántico de tratado encuadernado y manuscrito clásico sin caer en tipografías árabes de imitación (que suelen resultar artificiosas).
* **Alternativa más geométrica:** **Fraunces** (eje *opsz* alto, *Soft* moderado).
  * *Por qué funciona:* Tiene carácter artesanal y excelente presencia en tamaños grandes.

### B. Interfaz y Cuerpo de Texto (Legibilidad técnica)
* **Opción principal:** **Inter** o **Plus Jakarta Sans**.
  * *Por qué funciona:* Neutras, nítidas en pantalla y con gran variedad de pesos para tablas densas, formularios y navegación.

### C. Datos, Seriales, Versiones y Código (Rigor de inventario)
* **Opción principal:** **JetBrains Mono** o **IBM Plex Mono**.
  * *Por qué funciona:* Indispensable para diferenciar visualmente IDs de hardware, hashes, direcciones IP, versiones de firmware, códigos BOM y rutas de archivos.

---

## 3. Dirección para el Logotipo

Para evitar clichés literales (como pergaminos recargados o barcos demasiado detallados), se sugiere un **isotipo minimalista y geométrico** basado en tres conceptos posibles:

1. **La quilla / media luna estructural:** Una curva ascendente simple (que evoca el casco de una *safīna* o el lomo de un cuaderno cosido) combinada con un nodo o punto central en **Latón (`#C6923A`)**.
2. **El cuaderno abierto en vista isométrica:** Dos líneas geométricas en ángulo que recuerdan simultáneamente páginas abiertas, un folio técnico y una quilla.
3. **Monograma tipográfico:** La letra **S** en *Cormorant Garamond* con un trazo fino geométrico que la atraviese o encierre en un marco octogonal sutil (guiño a la geometría clásica).

**Reglas prácticas para el logo:**
* Debe funcionar en **una sola tinta** (para grabados, impresión 3D o favicons de `16x16` px).
* Mantener trazos limpios y buen espacio en blanco interno para evitar que se empaste en tamaños pequeños.

---

## 4. Textura y Lenguaje de Interfaz

* **Líneas finas (hairlines):** Usar bordes de `1px` en **Arena Suave** o **Pizarra de Taller** en lugar de sombras pesadas. Evoca planos técnicos y márgenes de cuaderno.
* **Esquinas poco redondeadas:** Radios de borde sutiles (`4px` a `6px`) para transmitir precisión y oficio.
* **Etiquetas y metadatos:** Combinar títulos en serif o sans con chips de estado en tipografía monoespaciada en mayúsculas sostenidas (`OPERATIVO`, `PROTOTIPO`, `ARCHIVADO`).