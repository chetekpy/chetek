# Redes que atraen y registran — plan de trabajo

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que el agente de redes publique cada día 4 piezas atractivas (con foto del producto y precio de gancho) que lleven a una página propia de cada producto en Chetek, donde la persona se registra para ver la tienda y las cuotas.

**Architecture:** Se amplía lo que existe. El reporte suma foto y stock; un script de Python genera una página estática por producto en la rama `datos` (con `og:image`). `web/redes.js` dibuja las piezas nuevas en canvas (imagen 1200×630, tarjeta de carrusel 1080×1350, cuadros del Reel 1080×1920 a un tiempo `t`). `herramientas/redes_auto.py` elige los productos (Python, con tests), baja las fotos para servirlas desde el mismo origen (evita el bloqueo del canvas), pide los cuadros al navegador, arma el Reel con ffmpeg, y publica por franja horaria: enlaces y Reel en Facebook, Reel y carrusel en Instagram.

**Tech Stack:** Python 3.12 (stdlib + pytest), Playwright con Chrome, ffmpeg, JavaScript sin frameworks (canvas 2D), GitHub Actions, Graph API v21.0, Telegram Bot API.

**Spec:** `docs/2026-12-03-redes-atractivas-design.md` (aprobado el 03/12/2026).

## Global Constraints

- Precio de gancho = precio al contado más bajo **con stock** del producto. Nunca se muestra en qué tienda está sin registro (ni en piezas ni en la web).
- No se toca el formato de `historial/*.csv` (lo lee otro proceso interno). Las columnas nuevas van **al final** de `reporte/comparacion.csv` y `reporte/exclusivas.csv`.
- Textos en voseo. Frases guía: "Comprá inteligente", "Encontralo más barato", "Mirá dónde te conviene, al contado y en cuotas". Prohibido "ahorrás hasta".
- Aviso al pie de cada texto: `Precios de las webs de cada tienda al <fecha>; pueden cambiar, confirmá antes de comprar.`
- Instagram: "👆 Link en la bio" al principio y al final de la descripción; 2 o 3 hashtags. Facebook: enlace del producto en la primera línea y al final; sin hashtags.
- Horarios (hora de Paraguay, UTC−3): piezas a Telegram 10:00; Facebook 12:00, 15:00, 21:00 (enlace) y 19:00 (Reel); Instagram 19:00 (Reel) y, lunes y jueves, 12:00 (carrusel). Cron 30 min antes de cada hora.
- 4 productos por día, al menos 2 de `celulares` o `televisores`, sin dos de la misma categoría seguidos, en 2 o más tiendas, sin repetir producto en 14 días.
- Todo gratis en GitHub Actions. Fotos de las tiendas solo bajadas para armar la pieza (no se republican sueltas).
- Marca: verde `#0b7a4b`, verde oscuro `#075c38`, amarillo `#ffd23f`, tinta `#14201a`; logo "Chetek" + punto amarillo (`logo()` de `web/redes.js`).

## Review Focus

1. **Producto sin foto** en todas sus tiendas: la pieza sale igual, con un ícono grande de la categoría en lugar de la foto (test en Task 5 y comprobación visual en Task 4).
2. **Foto que no baja** (404, timeout, no es imagen): se usa la de otra tienda o el ícono; nunca frena la pieza del día (test en Task 5).
3. **Página de un producto que ya no está en el reporte** (publicación vieja): muestra "Este precio era del <fecha>" y la búsqueda, no un error (test en Task 2).
4. **Nombre de producto con caracteres raros** (`"`, `<`, `/`, acentos, ñ): página válida, dirección estable y HTML escapado (test en Task 2).
5. **GitHub arranca la franja con mucha demora** (por ejemplo la de 12:00 corre a las 15:10): se publica lo atrasado una sola vez y nunca dos piezas de la misma franja dos veces (test en Task 6).

## Archivos

| Archivo | Qué hace |
|---|---|
| `chetek/report.py` | +columnas `imagen` y `en_stock` en el CSV |
| `herramientas/paginas_producto.py` (nuevo) | Genera `p/<slug>/index.html` en la rama `datos` |
| `web/producto.html` (nuevo) | Plantilla de la página de producto |
| `web/app.js` | Muestra el precio de gancho; abre el producto de la página |
| `web/datos.js` | Lee `imagen`, `en_stock`; calcula `desde` |
| `web/redes.js` | Dibujos nuevos y funciones para el agente |
| `herramientas/redes_eleccion.py` (nuevo) | Elige los 4 productos del día y asigna franjas |
| `herramientas/redes_auto.py` | Fotos, Reel, Telegram por día, publicación por franja |
| `herramientas/musica/` (nuevo) | Música libre de derechos para el Reel |
| `.github/workflows/recoleccion-semanal.yml`, `redes-agente.yml` | Páginas de producto y horarios nuevos |
| `tests/test_report.py`, `tests/test_paginas.py`, `tests/test_redes.py` (nuevos) | Tests |

---

### Task 0: Preparar el lugar de trabajo

- [ ] **Step 1:** Clonar `https://github.com/chetekpy/chetek` en la carpeta `repo` del proyecto (el responsable inicia sesión en la ventana de Git si la pide). Rama nueva `redes-atractivas` desde `main`.
- [ ] **Step 2:** Instalar Python 3.12, ffmpeg y Playwright localmente (con OK del responsable): `winget install Python.Python.3.12 Gyan.FFmpeg`, luego `pip install -r requirements.txt playwright`.
- [ ] **Step 3:** Verificar: `python -m pytest -q` → los 46 tests actuales pasan.
- [ ] **Step 4:** Copiar el diseño y este plan a `docs/superpowers/specs/` y `docs/superpowers/plans/` del repo. Commit: `docs: diseño y plan de redes atractivas`.

### Task 1: Foto y stock en el reporte

**Files:** Modify `chetek/report.py:61-73`; Test `tests/test_report.py`

**Interfaces:**
- Produces: `comparacion.csv` y `exclusivas.csv` con dos columnas finales `imagen` (URL o vacío) y `en_stock` (`1`, `0` o vacío si la tienda no informa).

- [ ] **Step 1: Test que falla**

```python
def test_csv_tiene_imagen_y_stock(tmp_path):
    o = Oferta(tienda="olier", sku_tienda="1", titulo="Celular X", url="https://a/1", precio_contado=1000,
               imagen="https://a/1.jpg", en_stock=True)
    g = Grupo(clave="g1", categoria="celulares", nombre="Celular X", ofertas=[o])
    escribir_csv([g], tmp_path / "c.csv")
    filas = list(csv.DictReader(open(tmp_path / "c.csv", encoding="utf-8")))
    assert list(filas[0])[-2:] == ["imagen", "en_stock"]
    assert filas[0]["imagen"] == "https://a/1.jpg" and filas[0]["en_stock"] == "1"

def test_csv_stock_desconocido_queda_vacio(tmp_path): ...  # en_stock=None → ""
```

- [ ] **Step 2:** `python -m pytest tests/test_report.py -v` → FAIL (columnas faltan).
- [ ] **Step 3:** Agregar las dos columnas al final de la cabecera y de cada fila en `escribir_csv`.
- [ ] **Step 4:** `python -m pytest -q` → todo PASS.
- [ ] **Step 5:** Commit `feat(reporte): foto y stock en comparacion.csv`.

### Task 2: Página propia de cada producto

**Files:** Create `herramientas/paginas_producto.py`, `web/producto.html`; Modify `web/datos.js`, `web/app.js`, `.github/workflows/recoleccion-semanal.yml`; Test `tests/test_paginas.py`

**Interfaces:**
- Produces: `slug(nombre: str) -> str`; `generar_paginas(datos: Path) -> dict[str, str]` (nombre → slug), que lee `datos/reporte/comparacion.csv`, escribe `datos/p/<slug>/index.html` y `datos/p/indice.json` (`{slug: {"nombre", "fecha"}}`, acumulativo: nunca borra slugs viejos). CLI: `python herramientas/paginas_producto.py <carpeta_datos>`.
- Produces (JS): `ChetekDatos` agrega a cada producto `desde` (contado más bajo con `en_stock !== "0"`), `imagen` (primera no vacía) y `conStock`. La página fija `window.CHETEK_PRODUCTO = {nombre, fecha}` antes de cargar `app.js`.
- Produces: la imagen de la pieza va en `datos/p/<slug>/og-<pid>.jpg` (la escribe Task 5); la página apunta a `og.jpg`, que Task 5 copia también como `og.jpg`.

- [ ] **Step 1: Tests que fallan**

```python
def test_slug_estable():
    assert slug("Samsung Galaxy A17 128GB") == "samsung-galaxy-a17-128gb"
    assert slug('TV LG 50" 4K Ñandutí / Smart') == "tv-lg-50-4k-nanduti-smart"

def test_genera_pagina_con_og_y_nombre_escapado(tmp_path): ...
    # producto 'Heladera <X> "408L"': index.html existe, <meta property="og:image" content="https://chetek.pages.dev/p/<slug>/og.jpg">,
    # <meta property="og:title"> con "desde Gs. 1.290.000", el nombre escapado (&lt;X&gt;, &quot;), y CHETEK_PRODUCTO con el nombre en JSON

def test_slug_repetido_suma_numero(tmp_path): ...  # dos nombres que dan el mismo slug → "x" y "x-2"; el índice recuerda cuál es cuál en corridas siguientes

def test_producto_que_ya_no_esta_conserva_su_pagina(tmp_path): ...
    # corrida 1 con A y B, corrida 2 solo con A → p/<slug-B>/index.html sigue existiendo con su fecha vieja
```

- [ ] **Step 2:** `python -m pytest tests/test_paginas.py -v` → FAIL.
- [ ] **Step 3:** Implementar `slug` (NFD sin acentos, minúsculas, todo lo que no sea `a-z0-9` → `-`, sin guiones repetidos ni en los bordes, máximo 80) y `generar_paginas` llenando `web/producto.html` con `string.Template` y `html.escape`. Los slugs ya asignados en `indice.json` se respetan.
- [ ] **Step 4:** `web/producto.html`: mismo encabezado, buscador y modal de registro que `index.html`; rutas relativas `../../`; `og:title` = "<nombre> desde Gs. X — ¿en qué tienda? Miralo gratis"; `og:description` = "Comparamos 20 tiendas de Paraguay. Mirá dónde te conviene, al contado y en cuotas."
- [ ] **Step 5:** `web/datos.js` lee `imagen`, `en_stock` y calcula `desde`, `imagen`, `conStock`. `web/app.js`:
  - Sin registro, la caja "Más barato al contado" muestra `D.gs(p.desde)` y "en 🔒 ●●●●●●". Las cuotas siguen tapadas.
  - Con `window.CHETEK_PRODUCTO`: muestra ese producto primero, abierto, con foto; si no está en el reporte actual, el aviso "Este precio era del <fecha>. Buscá el precio de hoy:" y el buscador con el nombre cargado.
  - El origen del registro toma `ref` de la URL, como hoy.
- [ ] **Step 6:** En `recoleccion-semanal.yml`, después de copiar `reporte/`: `python herramientas/paginas_producto.py ../datos` y `git add historial reporte p`.
- [ ] **Step 7:** Verificación: `python -m pytest -q` PASS; servir una carpeta con `datos` + `web` (`python -m http.server`), abrir `/p/<slug>/` en el navegador de la app: foto, "desde", tienda tapada, registro funciona; un slug viejo muestra el aviso.
- [ ] **Step 8:** Commit `feat(web): página propia de cada producto con precio de gancho`.

### Task 3: Elegir los productos del día

**Files:** Create `herramientas/redes_eleccion.py`; Test `tests/test_redes.py`

**Interfaces:**
- Consumes: lista de productos como la entrega `window.__CHETEK_PRODUCTOS()` (Task 4): `{"nombre", "categoria", "desde", "tiendas", "conStock", "imagenes": [url...], "slug"}`.
- Produces: `elegir_del_dia(productos: list[dict], usados: dict[str, str], hoy: date, n: int = 4) -> list[dict]` y `franjas_del_dia(elegidos: list[dict], hoy: date) -> list[dict]` → cada pieza `{"producto", "franja": "12"|"15"|"19"|"21", "formato": "enlace"|"reel"}` + si es lunes o jueves `{"productos": [8], "franja": "12", "formato": "carrusel"}`. `usados` = nombre → fecha ISO de su última publicación (vive en `redes/estado.json`).

- [ ] **Step 1: Tests que fallan**

```python
def test_elige_4_con_al_menos_2_ganchos(): ...       # categorías del resultado: ≥2 en {"celulares","televisores"}
def test_no_repite_categoria_seguida(): ...           # cat[i] != cat[i+1]
def test_no_repite_producto_en_14_dias(): ...         # usado hace 13 días → fuera; hace 14 → puede
def test_solo_con_stock_y_2_tiendas(): ...
def test_pocos_candidatos_devuelve_los_que_hay(): ... # 2 candidatos → 2 piezas, sin error
def test_franjas(): ...  # 4 elegidos un miércoles → franjas 12,15,19,21; la de 19 es "reel", el resto "enlace"; lunes → además carrusel de 8 a las 12
```

- [ ] **Step 2:** `python -m pytest tests/test_redes.py -v` → FAIL.
- [ ] **Step 3:** Implementar. Hoy no existe una categoría "tecnología" (consolas, computadoras): los ganchos son `celulares` y `televisores`; la constante `GANCHOS` queda lista para sumar categorías cuando el recolector las tenga. Orden de preferencia: ganchos primero por más tiendas y luego mayor diferencia entre tiendas; el Reel (19:00) lleva el mejor gancho. El carrusel toma 8 productos (también sin repetir categoría seguida).
- [ ] **Step 4:** PASS. Commit `feat(redes): elección diaria de productos y franjas`.

### Task 4: Piezas nuevas en el navegador

**Files:** Modify `web/redes.js`, `web/redes.html`

**Interfaces:**
- Produces (en `window`, para el agente):
  - `__CHETEK_PRODUCTOS() -> [{nombre, categoria, desde, tiendas, conStock, imagenes, slug, precios: [contado...]}]` (precios ordenados de mayor a menor, sin tiendas). `slug` con la misma regla que Task 2 (el agente usa el de `p/indice.json` si existe).
  - `async __CHETEK_PIEZA(nombre, formato, foto) -> dataURL JPEG`; `formato`: `"enlace"` (1200×630), `"tarjeta"` (1080×1350, una del carrusel), `"portada"`, `"cierre"` (1080×1350). `foto`: URL del mismo origen o `null`.
  - `async __CHETEK_REEL(nombre, foto, t) -> dataURL JPEG` (1080×1920) del cuadro en el segundo `t` (0 ≤ t < 15).
- La página de piezas a mano (`redes.html`) sigue funcionando con los dibujos nuevos.

- [ ] **Step 1:** Imagen de enlace 1200×630: foto a la izquierda (o ícono de categoría si `null`), a la derecha categoría, nombre (máx. 3 líneas), "desde" + precio grande, botón amarillo "¿En qué tienda? Tocá y miralo gratis". Logo arriba.
- [ ] **Step 2:** Tarjeta de carrusel 1080×1350 con foto grande arriba y "desde Gs. X" abajo. La portada pasa a decir "Los precios de esta semana"; el cierre, "👆 Link en la bio · Miralo gratis en chetek.pages.dev". Se elimina "OPORTUNIDAD n/10" y todo "ahorrás hasta".
- [ ] **Step 3:** Reel 1080×1920, 15 s, por tiempo `t`:
  - 0–2 s: foto entrando con zoom suave + "¿Dónde está más barato el <nombre>?".
  - 2–9 s: los precios de 3 a 5 tiendas aparecen de a uno (de mayor a menor), nombre de tienda como "Tienda 🔒"; el último, el más bajo, se agranda en verde.
  - 9–15 s: "Desde Gs. X", "¿En qué tienda? Miralo gratis en chetek.pages.dev", flecha "👆 Link en la bio" latiendo.
  - Sin foto: ícono grande de la categoría.
- [ ] **Step 4:** Verificación: servir `datos` + `web` con fotos de prueba; en el navegador de la app abrir `redes.html` y, por consola, sacar la imagen de enlace, una tarjeta y los cuadros t = 1, 5, 12 de un producto con foto y de uno sin foto. Mostrarlos al responsable y ajustar con lo que diga.
- [ ] **Step 5:** Commit `feat(redes): imagen de enlace, tarjetas con foto y Reel animado`.

### Task 5: Armar las piezas del día y mandarlas a Telegram

**Files:** Modify `herramientas/redes_auto.py` (`generar`, `piezas_de_la_pagina`, `_video`); Create `herramientas/musica/LEEME.txt`; Test `tests/test_redes.py`

**Interfaces:**
- Consumes: `elegir_del_dia`, `franjas_del_dia` (Task 3); `__CHETEK_*` (Task 4); `p/indice.json` (Task 2).
- Produces: `bajar_foto(urls: list[str], destino: Path) -> Path | None` (prueba en orden, 10 s por intento, acepta solo `image/*` de hasta 5 MB); `redes/<AAAA-MM-DD>/dia.json` = `{"fecha", "piezas": [{"id", "franja", "formato", "producto"|"productos", "imagenes": [url], "video": url|None, "enlace": url, "textos": {"facebook", "instagram", "tiktok"}, "estado": "pendiente"}]}`. El enlace es `https://chetek.pages.dev/p/<slug>/?ref=facebook&v=<id>`.

- [ ] **Step 1: Tests que fallan** (con un servidor HTTP local de prueba)

```python
def test_bajar_foto_usa_la_siguiente_si_falla(tmp_path): ...   # 1ª da 404, 2ª ok → archivo de la 2ª
def test_bajar_foto_rechaza_lo_que_no_es_imagen(tmp_path): ... # text/html → None
def test_textos_sin_ahorras_hasta_y_con_link_en_bio(): ...
    # textos_pieza(producto, formato, enlace, fecha) → IG empieza y termina con "👆 Link en la bio"; FB tiene el enlace en la 1ª y la última línea; ninguno contiene "ahorrás hasta"; el aviso al pie está
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar `bajar_foto` y `textos_pieza(producto: dict, formato: str, enlace: str, fecha_linda: str) -> dict`.
- [ ] **Step 4:** `generar(base)`: elige, baja fotos a `base/redes/<fecha>/fotos/` (mismo origen para el canvas), pide imágenes, arma el Reel con cuadros a 30 fps (pedidos de a uno, guardados como JPG) + música al azar de `herramientas/musica/*.mp3` a volumen bajo (`-af volume=0.35`, corta a 15 s); sin música, sale con silencio. Copia la imagen de enlace a `p/<slug>/og.jpg` y `og-<id>.jpg`. Guarda `dia.json` y anota los productos en `usados`.
- [ ] **Step 5:** Telegram: un álbum con las vistas previas, el Reel como video y un mensaje por pieza con su hora y su texto, con botones `✅ Aprobar` / `❌ Rechazar` (`ok:<id>` / `no:<id>`), más un mensaje final con `✅ Aprobar todas` (`todas:<fecha>`).
- [ ] **Step 6:** `herramientas/musica/LEEME.txt`: de dónde sale cada tema y su licencia (el responsable elige 3 a 5 temas libres de derechos; hasta entonces, silencio).
- [ ] **Step 7:** Verificación: `python -m pytest -q` PASS; correr `python herramientas/redes_auto.py generar <copia de datos>` con un bot de Telegram real (chat del responsable) y revisar que llega todo.
- [ ] **Step 8:** Commit `feat(redes): piezas del día con fotos y Reel`.

### Task 6: Publicar por franja horaria

**Files:** Modify `herramientas/redes_auto.py` (`_pedir`, `aprobar`, `publicar`); Modify `.github/workflows/redes-agente.yml`; Test `tests/test_redes.py`

**Interfaces:**
- Produces: `franja_actual(ahora: datetime) -> str | None` (la última franja cuya hora menos 45 min ya pasó, o `None` antes de 11:15); `publicar_pieza(pieza: dict, cuentas) -> tuple[list[str], list[str]]`; `_pedir(..., cabeceras: dict | None = None)`.
- Facebook enlace: `POST {pagina}/feed` con `message` y `link`; antes, `POST /?id=<enlace>&scrape=true`. Facebook Reel: `POST {pagina}/video_reels` `upload_phase=start` → `POST https://rupload.facebook.com/video-upload/v21.0/{video_id}` con cabecera `file_url` → `upload_phase=finish`, `video_state=PUBLISHED`, `description`. Instagram Reel y carrusel: como hoy (`REELS`, `CAROUSEL`, con socios).

- [ ] **Step 1: Tests que fallan** (con `graph`, `tg` y `_pedir` reemplazados por dobles que anotan llamadas)

```python
def test_franja_actual(): ...  # 11:00 → None; 11:20 → "12"; 15:10 → "15"; 20:00 → "19"; 23:59 → "21"
def test_publica_solo_aprobadas_de_franjas_vencidas(): ...  # a las 15:10: aprobada "12" sin publicar → sale; "15" → sale; "19" → no
def test_no_publica_dos_veces(): ...  # dos corridas seguidas → una sola llamada a /feed por pieza
def test_aprobar_todas(): ...         # callback "todas:<fecha>" → todas las pendientes pasan a "aprobada"
def test_rechazo_tardio_no_borra_lo_publicado(): ...
def test_enlace_hace_scrape_y_feed(): ...   # orden de llamadas: scrape, luego feed con link
def test_reel_de_facebook_en_3_pasos(): ... # start → rupload con cabecera file_url → finish
def test_fin_del_dia_descarta_pendientes(): ...  # corrida de las 21 → pendientes de ese día quedan "vencida"
```

- [ ] **Step 2:** FAIL. **Step 3:** Implementar. `aprobar` ahora solo marca estados en `dia.json`; cada corrida de franja lee botones y publica lo aprobado de franjas vencidas, una vez. Al terminar, aviso a Telegram de lo publicado y los errores.
- [ ] **Step 4:** `redes-agente.yml`: cron `30 12 * * *` (generar, 10:00 PY) y `30 14`, `30 17`, `30 21`, `30 23 * * *` (franjas 12, 15, 19, 21). Instalar ffmpeg y Playwright en `generar`.
- [ ] **Step 5:** `python -m pytest -q` PASS. Commit `feat(redes): publicación por franjas, enlaces y Reels en Facebook`.

### Task 7: Resumen semanal y salida a producción

**Files:** Modify `herramientas/redes_auto.py` (`resumen`); `LEEME.md`, `resumen-redes.md` (carpeta local)

- [ ] **Step 1:** El resumen de los lunes suma registros por `ref` (facebook / instagram / grupos) y por categoría del producto visto, y vistas por pieza. Test: `test_resumen_cuenta_por_ref_y_categoria` con registros de ejemplo.
- [ ] **Step 2:** `python -m pytest -q` PASS. Revisión final de toda la rama.
- [ ] **Step 3:** Con OK del responsable: subir la rama, abrir PR, fusionar. Correr a mano "Publicar página web"; generar las páginas de producto una vez con el reporte actual (agregar `workflow_dispatch` con un paso que corra `paginas_producto.py` sobre la rama `datos`, sin recolectar); y correr "Agente de redes" con `generar`.
- [ ] **Step 4:** Revisar en Telegram las piezas del primer día con el responsable antes de aprobar.
- [ ] **Step 5:** Actualizar las copias locales `codigo` y `datos`, `LEEME.md` y `resumen-redes.md`.

### Task 8: Página de Facebook y bio de Instagram (a mano, con OK del responsable)

- [ ] **Step 1:** Facebook (navegador de la app, sesión del responsable): presentación "Comparamos precios de 20 tiendas de Paraguay. Encontrá dónde está más barato, al contado y en cuotas 👉 chetek.pages.dev"; ubicación "Asunción"; sitio web `https://chetek.pages.dev/?ref=facebook`; botón de acción "Más información" a la misma dirección; foto de portada con la dirección grande.
- [ ] **Step 2:** Publicación fijada: qué es Chetek, cómo usarlo, enlace (`?ref=facebook`).
- [ ] **Step 3:** Instagram: bio "🔎 ¿Dónde está más barato? / Comparamos 20 tiendas de Paraguay 🇵🇾 / Al contado y en cuotas / 👇 Miralo gratis", enlace `https://chetek.pages.dev/?ref=instagram`.
- [ ] **Step 4:** Mostrar cada cambio al responsable antes de guardarlo.
