# Chetek: redes que atraen y registran (diseño)

Fecha: 03/12/2026. Estado: borrador para aprobar.

## Para qué

Las redes de Chetek existen para **juntar una base de datos de gente interesada en comprar** (nombre y celular). Hoy publican, pero no atraen: página con 0 seguidores, 2 publicaciones con 8 y 13 vistas, imagen fija llena de texto, enlace escondido en el texto, y al hacer clic la persona cae en el inicio de la web, que muestra otro producto.

Lo que se busca: piezas **atractivas** (no las más fáciles de armar), con un gancho de precio, que lleven a un clic y de ahí al registro.

## Metas

- Cada pieza muestra **un precio de gancho**: el precio más bajo al contado del producto ("Samsung A17 desde Gs. 1.290.000"), **sin decir en qué tienda**. Dónde está, las cuotas y la comparación completa se ven **solo registrándose**.
- **Facebook**: 3 a 4 publicaciones por día, en horarios fuertes. Publicadas como **enlace**, de modo que toda la imagen sea tocable y lleve a **la página de ese producto** en Chetek, con el registro ahí mismo.
- **Instagram**: mayormente **Reels**. El enlace se marca en tres lugares, de forma llamativa: dentro del video ("link en la bio 👆"), en la descripción y en la bio.
- **Ganchos fuertes primero**: celulares, televisores y tecnología (consolas, computadoras, auriculares). Heladeras, lavarropas y motos, de vez en cuando.
- **Foto del producto** en cada pieza.
- **Tono**: "Comprá inteligente", "Encontralo más barato", "Mirá dónde te conviene". Nada de "ahorrás hasta Gs. X millones".
- **Página de Facebook**: solo comparador, ubicación "Asunción", botón de acción que lleve a la web, publicación fijada que explique Chetek y enlaces a la web por todos lados.
- **Aprobación**: un solo mensaje de Telegram por la mañana con todas las piezas del día; se aprueba o rechaza cada una.

## Lo que no se hace

- No se muestra en qué tienda está el precio de gancho, ni en la pieza ni en la web, sin registro.
- No se paga publicidad (sigue siendo presupuesto cero).
- No se publica cada hora: desde una página nueva parece spam y Facebook baja el alcance.
- TikTok y YouTube siguen a mano (hasta que aprueben sus revisiones); este diseño solo deja el video listo para subirlo. El análisis de TikTok se hace después, aparte.

## Sería un fracaso si…

- La persona toca la imagen y no encuentra el producto que vio.
- El precio de gancho no coincide con lo que dice la web, o es de un producto sin stock.
- Las piezas se ven automáticas y repetidas (mismo producto, misma categoría seguidas).
- Se rompe otra carga interna de precios (lee `historial/*.csv` de la rama `datos`: ese formato no se toca).

## Restricciones

- Todo corre gratis en GitHub Actions (`chetekpy/chetek`), como hoy. La web la sirve Cloudflare Pages desde la rama `datos` (chetek.pages.dev).
- Instagram no permite enlaces tocables en publicaciones sin pago: el camino es la bio. Las historias con sticker de enlace no se pueden publicar por la API, así que no entran en lo automático.
- En Facebook, una publicación de enlace toma la imagen de la etiqueta `og:image` de la página enlazada: por eso cada producto necesita su propia página con su propia imagen.
- GitHub suele arrancar las tareas programadas con 10 a 120 minutos de demora. La recolección de los lunes y jueves puede terminar recién a media mañana.
- Respetar las reglas de cada tienda (las fotos de producto se usan tal como las publica la tienda, enlazadas desde su sitio o copiadas solo para armar la pieza).

## Caminos considerados

| Camino | Ventaja | Contra |
|---|---|---|
| **A. Ampliar lo que ya existe** (elegido) | Las piezas ya se diseñan como página web (`web/redes.js`) y se fotografían con un navegador automático; se suma animación y se graba el video desde ahí. Gratis, automático, mismo lugar. | Calidad buena pero no de editor profesional. |
| B. Video programado (Remotion) | Animaciones más pulidas. | Otra tecnología en el proyecto, más lento de armar. Queda como paso siguiente si A se queda corto. |
| C. Plantillas de Canva | Diseño lindo y editable a mano. | Poco automatizable, cuenta paga. Descartado. |

El responsable eligió **A** (03/12/2026).

## Cómo funciona (lo decidido)

### 1. Datos: foto del producto en el reporte
- El recolector ya guarda la foto de cada producto (`imagen` en la base). Se agrega una columna `imagen` al final de `reporte/comparacion.csv` (no a `historial/*.csv`, que lee otro proceso interno).
- Para cada producto se usa la primera foto disponible entre sus tiendas.
- También se agrega una columna `en_stock` (ya está en la base). *Decisión de Claude: hace falta para no usar de gancho un precio sin stock.*

### 2. Web: una página por producto
- Cada producto del reporte tiene su página en `chetek.pages.dev/p/<nombre-del-producto>` (nombre en minúsculas y con guiones, estable entre semanas, para que las publicaciones viejas sigan funcionando).
- La página muestra: foto, nombre, categoría, **"desde Gs. X al contado"**, en cuántas tiendas está, y la tienda y las cuotas tapadas con el botón de registro. Registrado, ve todo, como hoy.
- *Decisión de Claude:* el precio de gancho también se muestra en la web (hoy se tapa todo), para que coincida con la pieza. La tienda sigue tapada. El resto de la web (búsqueda e inicio) sigue la misma regla.
- Si dos productos dan el mismo nombre de página, se le suma un número al segundo. La imagen de cada pieza lleva la fecha en su nombre, para que Facebook no muestre una imagen vieja guardada.
- Tiene su `og:image` (la pieza de ese producto) y su título, para que la publicación de Facebook salga con imagen grande y tocable.
- Si el producto ya no está en el reporte más reciente, la página dice "Este precio era del <fecha>" y ofrece buscar productos parecidos (no da error).
- Se generan al publicar el reporte (lunes y jueves) y al armar las piezas.

### 3. Piezas
Tres formatos, todos con foto del producto, el precio de gancho y la marca Chetek (amarillo y verde):

- **Reel (vertical 1080×1920, 12 a 15 segundos)**, para Instagram, Facebook, TikTok y YouTube Shorts:
  1. Gancho (0 a 2 s): foto del producto grande y pregunta ("¿Dónde está más barato el Samsung A17?").
  2. Comparación (2 a 9 s): aparecen los precios de 3 a 5 tiendas, con el nombre de la tienda borroso, ordenados de mayor a menor; el más bajo se destaca.
  3. Cierre (9 a 15 s): "Desde Gs. 1.290.000. ¿En qué tienda? Miralo gratis en chetek.pages.dev 👆 link en la bio".
  Con música libre de derechos, suave y de fondo.
- **Imagen para Facebook (1200×630, la que se ve en la publicación de enlace)**: foto del producto, nombre, "desde Gs. X", "¿En qué tienda? Tocá y miralo gratis".
- **Carrusel semanal para Instagram** (lunes y jueves, cuando hay precios nuevos): portada "Los precios de esta semana", 8 productos (uno por tarjeta, con foto y precio de gancho) y cierre con "link en la bio".

### 4. Textos
- Frases cortas, voseo: "Comprá inteligente", "Encontralo más barato", "Mirá dónde te conviene, al contado y en cuotas".
- Facebook: el enlace del producto en la primera línea y al final.
- Instagram: "👆 Link en la bio" al principio y al final de la descripción.
- Aviso al pie: "Precios de las webs de cada tienda al <fecha>; pueden cambiar, confirmá antes de comprar."
- Pocos hashtags (2 o 3) solo en Instagram.

### 5. Calendario diario (hora de Paraguay)
- **10:00**: se arman las piezas del día y llegan a Telegram (antes era 08:30; se atrasa para que los lunes y jueves ya estén los precios nuevos).
- **Facebook**: 4 publicaciones por día: de enlace a las **12:00, 15:00 y 21:00**, y a las **19:00** el Reel del día (con el enlace del producto en la descripción). *Decisión de Claude: así el Reel también suma en Facebook sin pasar de 4 por día.*
- **Instagram**: 1 Reel por día a las **19:00**; los lunes y jueves, además, el carrusel a las **12:00**.
- Productos del día: 4 distintos, sin repetir categoría seguida, al menos 2 de celulares, televisores o tecnología. Un producto no se repite en 14 días.
- Solo productos en 2 o más tiendas y con stock en la más barata.

### 6. Aprobación por Telegram
- A las 10:00 llega un solo mensaje con las piezas del día (vista previa de cada una) y un botón Aprobar / Rechazar por pieza, más "Aprobar todas".
- Lo aprobado sale en su horario. Lo aprobado tarde sale en el siguiente horario libre del día. Lo no aprobado al final del día se descarta.

### 7. Página de Facebook e Instagram (una sola vez, a mano en el navegador, con tu OK)
- Facebook: presentación solo de comparador ("Comparamos precios de 20 tiendas de Paraguay. Encontrá dónde está más barato, al contado y en cuotas 👉 chetek.pages.dev"), ubicación "Asunción", sitio web completo, botón de acción "Más información" a la web, y una publicación fijada que explique Chetek.
- Instagram: bio llamativa con el enlace ("🔎 ¿Dónde está más barato? / Comparamos 20 tiendas de Paraguay 🇵🇾 / 👇 Miralo gratis").

### 8. Resumen semanal
El resumen de los lunes en Telegram suma: registros por red (`ref=facebook`, `ref=instagram`), vistas por pieza y qué categoría trajo más registros.

## Queda a criterio de quien construye
- Animaciones exactas, tipografía y tiempos dentro de lo descrito.
- Cómo se graba el video (cuadros con el navegador + ffmpeg, o grabación directa del navegador).
- Qué música libre de derechos se usa (guardada en el repositorio).
- Cómo se marca el stock (si una tienda no informa stock, se toma como disponible).
- Los horarios de GitHub se programan 30 minutos antes de la hora buscada, por la demora habitual.
