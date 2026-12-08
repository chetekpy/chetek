# Categoría "Audio" (08/12/2026)

## Por qué
Stefan: su señora buscaba un parlante de regalo para su sobrina y Chetek no tenía con qué compararlo. Los parlantes,
minicomponentes, barras de sonido y home theater son una categoría natural para regalo y para compra en cuotas.
Fecha objetivo: que entre en la recolección del **jueves 10/12/2026, 00:01**.

## Objetivos
- Una categoría nueva `audio` que entra en la recolección, el reporte, la web (página de categoría) y las redes.
- Comparar el mismo equipo entre tiendas (por marca + código de modelo).
- Que aparezcan también los parlantes baratos de regalo (desde ~Gs. 100.000).
- Auriculares **de marca** como un tipo más (Stefan, 08/12): JBL Tune, Sony WH/WF, Samsung Buds, AirPods, etc.

## Fuera de alcance (por ahora)
- Filtros por tipo dentro de la página de Audio (se ve después de la primera recolección).
- Auriculares genéricos sin marca conocida, micrófonos (se ven después de la primera recolección), parlantes y estéreos de auto, cables, soportes, audio profesional (consolas, amplificadores
  de banda).

## Anti-objetivos
- Que se cuelen accesorios o auriculares como si fueran parlantes (igual que pasó con las hidrolavadoras).
- Agrupar como "mismo producto" dos modelos distintos (Flip 6 con Flip 5, PartyBox 110 con 310).
- Romper la carga de WorkIN: el formato de `historial/*.csv` no cambia (solo aparecen filas de otra categoría).

## Enfoques considerados
1. **Una sola categoría "Audio", con el tipo en el nombre** (elegido). Mismo trabajo en las tiendas, una sola página
   nueva, llega para el jueves. Contra: mezcla precios muy distintos; se resuelve luego con filtros.
2. Dos o tres categorías separadas: páginas más ordenadas, pero triplica web y redes y no llega al jueves.
3. Solo parlantes primero: lo más rápido, pero no cubre lo pedido y obliga a volver a tocar las tiendas.

## Diseño
- **Detección** (`chetek/normalize.py`, `detectar_categoria`): `audio` si el título dice parlante, altavoz, speaker,
  torre de sonido, minicomponente / mini componente / microsistema, barra de sonido / soundbar, home theater;
  también modelos conocidos sin palabra clave (JBL Flip/Charge/Go/Clip/Boombox/PartyBox, Sony SRS/XB/MHC/HT, LG XBOOM).
  Auriculares (auricular, audífono, headset, earbuds, buds, AirPods) entran solo si son de una marca conocida.
  Excluye: auriculares sin marca, micrófono, "para auto"/"automotriz"/estéreo de auto, cable, soporte, funda.
  Debe ir **antes** de la regla de televisores (una barra "para TV" no es un televisor).
- **Tipo** (nuevo atributo, para el nombre del producto): Parlante, Minicomponente, Barra de sonido, Home theater, Auricular.
- **Agrupar** (`chetek/match.py`): bloque `("audio", marca)`; mismo producto si coincide el código de modelo
  (como `_mismo_tv`) o, sin código, el mismo tipo y los mismos tokens de modelo. Nombre: "Parlante JBL Flip 6".
- **Reporte** (`chetek/report.py`): `audio` en `CATEGORIAS` y en `PRECIO_MINIMO_UNICA` con Gs. 100.000; para auriculares, Gs. 150.000 (para que no entre lo genérico).
- **Tiendas**: agregar `audio` al mapa de categorías de cada recolector (Bigcenter, Electrojet, Electromax, Nissei,
  Olier/Porta, Rubén Darío, Tupi + `tupi_pc.py` + botón de Tupi, Wilmar/WooCommerce, Shopify, Chacomer, Fenicio,
  Universo, Gonzalito, etc.), con el id o la página de audio de cada tienda, respetando su robots.txt.
  Las tiendas que no venden audio quedan sin entrada.
- **CLI**: `audio` en la lista de categorías por defecto de `recolectar`.
- **Web y redes**: `herramientas/paginas_categoria.py` ("Audio", "audio", "todo el" / texto a definir), emoji 🔊 y
  hashtag `#audio` en `herramientas/redes_auto.py`, y lo que use `web/` para listar categorías.
- **Tests**: detección (sí/no, auricular de marca sí y genérico no), agrupado (Flip 6 ≠ Flip 5) y precio mínimo.
- **Prueba antes del jueves**: recolectar solo `audio` en 2 o 3 tiendas a paso lento y revisar el agrupado; luego
  `no-reconocidos.csv` del jueves.
- **LEEME**: sumar Audio a "Qué productos compara".

## Queda a criterio del que lo construye
- Los ids/páginas exactos de audio de cada tienda (se buscan en su sitio).
- La lista final de modelos conocidos sin palabra clave y de marcas de auriculares aceptadas.
- El texto de la página de categoría.
