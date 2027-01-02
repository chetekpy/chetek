# Chetek

Comparador de precios de grandes minoristas de Paraguay, **al contado y en cuotas**.
Esta es la parte técnica (recolección, normalización y matching). La app para el usuario final viene después.

## Estado del prototipo

Categorías: celulares, televisores, heladeras, lavarropas, motos, sommiers y muebles (desde el 30/11/2026).

| Tienda | Plataforma | Fuente | Cuotas |
|---|---|---|---|
| Bristol | Fenicio | sitemap + JSON en la página | propias |
| Tienda Gonzalito | Fenicio | sitemap + JSON en la página | propias |
| Alex | Porta Agencia Web | sitemap + `<ficha-producto :skus>` | propias |
| Electroban | Porta Agencia Web | sitemap + `<add-to-cart-with-input>` | propias |
| González Giménez | Porta Agencia Web | sitemap + `<ficha-producto>` | propias (usa la cuota promocional) |
| Olier | Porta Agencia Web | API de listado `/get-productos` por categoría (no tiene sitemap) | propias |
| Sueñolar, Koala | Porta Agencia Web | catálogo entero de `/get-productos` sin categoría (las categorías del menú vienen vacías); se clasifica por el nombre y la marca es la de la fábrica. Koala no publica el stock | propias |
| Nissei | Magento 2 | GraphQL público + una ficha por corrida (promo de cuotas) | sin intereses con tarjetas bancarias (18 o 12 según el banco; no propias) |
| Inverfin | Shopify | `products.json` + HTML de colecciones | propias |
| Electrojet | Next.js propio | sitemap + HTML | propias |
| Chacomer | Magento | primera página de motos y electrodomésticos (robots.txt bloquea `/media/` y la paginación) + fichas de fotos anteriores + enlaces que el responsable pega en la planilla "Chetek - enlaces de Chacomer" con el botón de `web/chacomer-boton.html` | propias |
| Tupi | sitio propio (PHP) | listado JSON `/buscar_paginacion_v4.php` por categoría (trae contado y cuotas en cada tarjeta) | propias (2 a 15 cuotas). Desde GitHub, Cloudflare bloquea al robot. Una tarea de Windows en la PC del proyecto (`herramientas/instalar_tarea_tupi.ps1`) corre `herramientas/tupi_pc.py` martes y viernes a la mañana, sube `tupi/precios.csv` a la rama `datos` y pide rehacer la página; de reserva, el botón de `web/tupi-boton.html` y la planilla "Chetek - precios Tupi". Los precios valen 4 días |
| Electromax | sitio propio (Laravel) | primera página de cada familia + búsquedas (robots.txt prohíbe `page=`), luego cada ficha | propias (7 a 18 cuotas) |
| Wilmar Center | WordPress + WooCommerce | API pública de la tienda `/wp-json/wc/store/v1/products` por categoría (no vende motos ni sommiers; celulares ocultos) | no publica cuotas (pedido por WhatsApp) |
| Rubén Darío Comercial | Porta (como Olier) | listado JSON `/get-productos?categorias=ID` (no vende motos) | propias (2 a 18 cuotas) |
| Go Home | Shopify | catálogo entero de `/products.json` (mueblería, ~180 productos), se clasifica por el nombre | no publica cuotas (paga con tarjeta o al recibir) |
| Big Center | WordPress + WooCommerce | páginas de categoría `/categoria-producto/.../page/N/` (la API de WooCommerce da 403; robots.txt prohíbe `perpage=` y `/tienda/page/`) | propias (3 a 12 cuotas) |
| Mecal | Porta Agencia Web | catálogo entero de `/get-productos` (~590 productos); marca desde el menú `/marca/ID/slug` | propias (2 a 12 cuotas) |
| Universo | Laravel propio | sitemap (solo para ubicar las secciones; trae productos dados de baja) + listados `?page=N` + ficha (`ecommerceItem` y `<select class="cuota-select">`). No vende motos | propias (6 a 24 cuotas) |
| Pits | Next.js propio | API de la grilla `/api/tienda/grilla?tipo=categoria&slug=…&desde=N` (tandas de 48; `productos` + `total`). "Pedido" (entrega en 7 días) cuenta como en stock. No vende motos | propias (2 a 16 cuotas; la grilla trae solo la más larga, `cuotaDesde`) |
| Central Shop | propio | sitemap + ficha (JSON-LD y lista de planes; ~240 fichas, unos 12 min). robots.txt prohíbe `/api/` y `?q=` | propias (hasta 18 cuotas) |
| Hogar Feliz | propio | listados `/catalogo/<nombre>-c<id>` y `.2`, `.3`... (20 por página), sin abrir fichas. Sin robots.txt ni dato de stock | propias (hasta 18 cuotas, todas en el listado) |
| Alemania Cell | Fenicio | sitemap + ficha (como Bristol). Sus celulares no dicen "celular" en la dirección: se abren los de marca (Samsung Galaxy, Xiaomi, Honor...) y se guardan los de la categoría "Celulares" | propias (selector "Comprá en cuotas", 1 a 18) |
| Reimpex | Porta Agencia Web | catálogo entero de `/get-productos` (256 artículos); quedan las categorías de motos (10 a 14), nombradas por `modelo` para juntar los colores. Existencia siempre 0 = sin dato de stock | propias (30 o 37 cuotas); con "entrega mínima" va solo el contado |
| Visuar | PrestaShop | listados de categoría `?page=N` (24 por página), sin abrir fichas. Solo lo que está en stock | con tarjeta, sin intereses (la promo del listado) |
| Shopping China | Rails propio | listados `/electronicos/celulares?page=N`. No vende heladeras, lavarropas ni motos | no publica (solo un banner) |
| Mega Electrónicos | propio (PHP) | listados `/celular` y `/electroportatiles` con `?page=N` (14 páginas) + la ficha de cada uno (~517) + fichas del sitemap elegidas por el nombre (~355); la ficha trae ld+json y las cuotas por banco. La lee `herramientas/tupi_pc.py` en la PC a la par de Tupi (~45 min): desde GitHub da 403. Sube `megaelectronicos/precios.csv` a la rama `datos`; los precios valen 4 días | con tarjeta de banco, sin intereses (12, 18 y 24; el monto que publica la ficha) |
| ElectroStock | propio (PHP) | sitemap + ficha de cada producto de nuestras categorías (~800 fichas, unos 50 min; el listado de categoría sigue por `/ajax_categoria_scroll.php`, que robots.txt prohíbe). No informa stock | propias (2 a 18 cuotas) |
| TecnoStore | WordPress + WooCommerce | API pública de la tienda `/v2/wp-json/wc/store/v1/products` por categoría (celulares, teles, audio; ~250 productos). Los seminuevos no se guardan. robots.txt permite buscadores y prohíbe robots que entrenan inteligencia artificial | no publica el monto ("hasta 24 cuotas" con solicitud) |
| Matalon | PrestaShop | listados de categoría `?page=N`, sin abrir fichas (~3.000 productos). robots.txt prohíbe ordenar, filtrar y buscar | propias (3 a 16 cuotas) |
| XMarket | Shopify | `/products.json`, se clasifica por el nombre; se saca lo usado y lo que es solo 110 V | solo en la ficha (3, 6, 12 y 18), no se leen |
| Artaza Hermanos | Shopify | igual que XMarket; solo lo que está en stock | no publica el monto |
| Essenziale | propio | listados de categoría, sin abrir fichas (~300 productos). Sin robots.txt | propias (hasta 18 cuotas) |
| Unicentro | VTEX | API pública del catálogo por categoría, de a 50 (~670 productos) | solo con su tarjeta, no se guardan |
| Pirámide | WordPress + WooCommerce | catálogo entero de la API pública de la tienda, se clasifica por el nombre (~110 productos) | no publica el monto |
| Sada, Lemirson, A Cuotitas, Mercado Digital, Zulia, Comercial San Rafael | propios | ver `chetek/collectors/chicas.py` (Sada abre ~610 fichas, unos 35 min) | A Cuotitas y Zulia, propias; Mercado Digital, con tarjeta; las demás no publican el monto |
| Pérez Ramírez | Fenicio | sitemap + ficha, como Bristol | no publica el monto |
| GrandShop | WordPress + WooCommerce | catálogo entero de la API pública, como Pirámide | no publican el monto |
| Personal | VTEX | API pública de catálogo, sin "Teléfono + Plan" | no se guarda |
| Claro | propio | listados + ficha de cada celular (memoria) | no publica |
| Misionera, Home Tienda, JK, La Hora de las Compras, America Shop, Computex | propios | sitemap + datos para buscadores (JSON-LD) de cada ficha: `chetek/collectors/fichas.py`. Misionera (~1.040 fichas) y JK son las más largas; Home Tienda pide 10 s entre páginas | las tres primeras, propias (Misionera muestra solo la de 12); las demás, solo contado |
| Creditop | propio | listados de sección `&offset=N`, sin abrir fichas (~100 páginas, unos 5 min). No dice si hay stock | da crédito, no publica el monto |
| Comfort House | Fenicio | sitemap + ficha, como Bristol | propias |
| Casa Daniela, Syopar | Shopify | `/products.json`, se clasifica por el nombre. Casa Daniela: la ficha para las cuotas | Casa Daniela, propias (6 y 12); Syopar no publica el monto |
| Sauce, Innovagame | PrestaShop | listados de sección `?page=N`. Sauce: la ficha para las cuotas | Sauce, propias; Innovagame no publica el monto |
| Tío Iphonero, Ibitec, Rincón, Full Hogar, Electromuebles, Fazzil | WordPress + WooCommerce | catálogo entero de la API pública, como Pirámide; las cuatro primeras, además la ficha para las cuotas. Los seminuevos de Tío Iphonero no se guardan | las cuatro primeras, propias; Electromuebles las calcula al pedirlas, no se leen; Fazzil no publica |
| Megared | Porta | `/get-productos`, como Mecal | propias |
| Tigo | a mano | `chetek/a_mano/tigo.json` (bloquea lectores) | propias |
| ~~Aumento~~ | Wix | no se suma: responde 429 (protección contra lectores) a GitHub (2/1/2027) | |
| ~~Tienda Móvil~~ | PrestaShop | no se suma: mismos productos y precios que Visuar (10/12/2026) | |
| ~~Credismart~~ | WordPress | financiera, sin productos ni precios (10/12/2026) | |
| ~~Casa Arce~~ | | sitio "en construcción" (29/11/2026), sin precios | |
| ~~Electrofácil~~ | | descartada (el sitio no responde) | |

## Uso

```bash
pip install -r requirements.txt
python -m chetek recolectar                       # todas las tiendas y categorías (una base)
# o en paralelo, una base por tienda:
for t in bristol alex nissei inverfin; do python -m chetek --db data/$t.db recolectar --tiendas $t & done; wait
python -m chetek --db "data/*.db" comparar
python -m chetek recolectar --tiendas alex --limite 20
python -m chetek comparar                         # genera reporte/comparacion.html y .csv
python -m chetek --db "data/*.db" exportar         # foto de precios: historial/AAAA-MM-DD.csv
python -m pytest -q
```

## Recolección semanal automática

`.github/workflows/recoleccion-semanal.yml` corre **los martes y viernes a las 00:01 (hora de Paraguay)**, una tienda por job
en paralelo. Al terminar guarda en la rama `datos`:

- `historial/AAAA-MM-DD.csv`: foto de todos los precios de esa semana (contado, lista y planes de cuotas).
  Las fotos se acumulan y forman el historial de precios.
- `reporte/comparacion.html` y `.csv`: la comparación de esa semana.

Se puede lanzar a mano desde *Actions → Recolección semanal → Run workflow*. Para pasar a diario,
cambiar el `cron` a `"0 6 * * *"`.

## Cómo funciona

1. **Recolectores** (`chetek/collectors/`): uno por plataforma. Se identifican como `ChetekBot`,
   respetan `robots.txt`, esperan ~3 s (±30 %) entre pedidos a la misma tienda, o el `Crawl-delay` del robots.txt si es mayor;
   si una tienda responde 429/503 esperan y bajan el ritmo, y si insiste se detienen. Tope de 2.500 pedidos
   por tienda y corrida. **No evaden** protecciones anti-bot ni se disfrazan.
2. **Base de datos** (`chetek/db.py`): SQLite en el prototipo (`ofertas` + `historial_precios`), mismo esquema para PostgreSQL.
3. **Normalización** (`chetek/normalize.py`): marca, modelo, almacenamiento, RAM, pulgadas, código de modelo.
4. **Matching** (`chetek/match.py`): EAN si existe; si no, marca + capacidad + modelo (celulares) o
   marca + código de modelo / pulgadas (TV). Conservador: prefiere no unir antes que unir mal.
5. **Comparación** (`chetek/report.py`): contado más barato, cuota mensual más baja, total financiado y recargo
   (total en cuotas / contado − 1).

## Página web gratuita (`web/`)

Página estática, sin servidor: lee `reporte/comparacion.csv` y `reporte/info.json` de la rama `datos`
y se publica gratis en **Cloudflare Pages** (rama de producción: `datos`, sin comando de build, carpeta `/`).

- `index.html` + `app.js`: buscador y "las mejores ofertas de la semana". Sin registro se ve el producto, en cuántas
  tiendas está y la diferencia de precio; la tienda más barata, los precios y la tabla con todas las
  tiendas se ven recién después de dejar nombre y celular (con consentimiento; la CI no se pide).
- `redes.html` (nunca muestra la tienda más barata ni su precio): arma solo, con los últimos precios, 12 imágenes 1080×1350 para Instagram/Facebook,
  un video vertical para TikTok/Reels y el texto de la publicación.
- `privacidad.html`: política de privacidad. `config.js`: dirección del registro, contacto y dirección pública.
- Registros: `registro/apps-script.gs` guarda cada registro en una planilla privada de Google
  (nunca en este repositorio).
- El workflow `publicar-web.yml` copia `web/` a la rama `datos` cada vez que cambia en `main`.

Probar en la compu: copiar `web/*` y un `reporte/comparacion.csv` a una carpeta y correr `python -m http.server`.

## Agente de redes (`herramientas/redes_auto.py`)

`.github/workflows/redes-agente.yml` publica la **pieza de marca cada hora de 04 a 23 PY** (`m/cuota/`) y **5 productos, cada uno 2 veces** (10 a 14 y 17 a 21 PY, enlace en Facebook y foto vertical en Instagram; las de la mañana, además, como historia en las dos redes), **sin aprobación** (desde el 04/12/2026): Telegram solo avisa qué
se va a publicar. Para frenar una pieza, se marca `"estado": "rechazada"` en `redes/<fecha>/dia.json` (rama `datos`)
antes de su horario.

- **08:30 (hora de Paraguay)**: arma la pieza del día con los últimos precios y la manda al bot de Telegram con
  el aviso (sin botones). Si hay precios nuevos (martes y jueves): carrusel de 10 imágenes + video
  vertical (Reel). Los otros días: una de las 10 mejores ofertas. El video llega también para subirlo a mano a
  TikTok y YouTube Shorts.
- **09:00, 12:00, 17:00 y 20:00**: publica lo que no esté rechazado (Facebook: fotos y video; Instagram:
  carrusel o foto y Reel). El resultado llega por Telegram.
- Las piezas quedan en `redes/<fecha>/` de la rama `datos` (las sirve chetekcompara.com para que Meta baje las
  imágenes) y se borran a los 10 días.
- Secretos del repositorio: `TELEGRAM_TOKEN` (bot), `META_TOKEN` (usuario del sistema chetek-n8n) y, opcional,
  `TELEGRAM_CHAT_ID`. Sin este último, el primer chat que le manda `/start` al bot queda como el de aprobaciones.
- Se puede lanzar a mano: *Actions → Agente de redes → Run workflow* (generar o aprobar).
