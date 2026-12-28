# Categoría Audio — plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Agregar la categoría `audio` (parlantes, minicomponentes, barras de sonido, home theater y auriculares de marca) a la recolección, el reporte, la web y las redes, para la recolección del jueves 10/12/2026.

**Architecture:** Igual que las 8 categorías actuales: detección por título en `normalize.py`, bloque de agrupado en `match.py`, filtros en `report.py`, una entrada `audio` en el mapa de categorías de cada recolector, y la categoría en la web/redes. Un atributo nuevo `tipo` en `Atributos` da el nombre ("Parlante", "Auricular"...).

**Tech Stack:** Python 3 (`.venv`), pytest, rapidfuzz; JS plano en `web/`.

**Spec:** `docs/superpowers/specs/2026-12-08-categoria-audio-design.md`

## Global Constraints
- Nombre interno de la categoría: `audio`. Título en la web: "Audio".
- Tipos (texto exacto): `Parlante`, `Minicomponente`, `Barra de sonido`, `Home theater`, `Auricular`.
- `PRECIO_MINIMO_UNICA["audio"] = 100_000`; auriculares solos en 1 tienda: mínimo `150_000`.
- Auriculares solo de marca conocida: JBL, Sony, Samsung, Apple, Xiaomi, Huawei, Motorola, Philips, Panasonic, LG, Skullcandy, Beats, Bose, Sennheiser, Edifier, Soundcore/Anker, HyperX, Logitech, Redragon, Havit, Lenovo, Honor, Realme, Oppo.
- Fuera: micrófonos, audio de auto ("para auto", "automotriz", "estéreo", "autoradio"), cables, soportes, fundas, consolas/amplificadores profesionales.
- Respetar robots.txt de cada tienda y la pausa de 3 s. No cambiar el formato de `historial/*.csv` (lo lee otro proceso interno).
- Tests con `.venv/Scripts/python.exe -m pytest -q`.

## Review Focus
1. Barra de sonido "para TV" / "compatible con Smart TV" debe ser `audio`, no `televisores` (Task 1).
2. Combos TV + barra ("TV 55" + Barra de sonido de regalo"): debe quedar `televisores` si empieza con TV (Task 1).
3. "Parlante para auto" / "Estéreo para auto con bluetooth": `otros` (Task 1).
4. Auricular genérico "Auricular Bluetooth TWS Inalámbrico" sin marca: no `audio` (Task 1).
5. JBL Flip 6 y JBL Flip 5 en dos tiendas: grupos distintos; "Flip 6" escrito "FLIP6" debe juntarse con "Flip 6" (Task 2).

---

### Task 1: Detección y tipo de audio

**Files:**
- Modify: `chetek/normalize.py` (`Atributos`, `detectar_categoria`, `atributos`, lista de marcas)
- Test: `tests/test_audio.py` (nuevo)

**Interfaces:**
- Produces: `detectar_categoria(titulo, categoria_tienda) -> "audio"`; `Atributos.tipo: Optional[str] = None` (uno de los 5 tipos); `tipo_audio(t: str) -> Optional[str]` en `normalize.py`.

- [ ] **Step 1: Test que falla** — `tests/test_audio.py`:
```python
from chetek.normalize import atributos, detectar_categoria

SI = [("Parlante JBL Flip 6 Bluetooth Negro", "Parlante"), ("PARLANTE PORTATIL SONY SRS-XB100", "Parlante"),
      ("Torre de sonido LG XBOOM XL7S", "Parlante"), ("JBL PartyBox 110", "Parlante"),
      ("Minicomponente Sony MHC-V13", "Minicomponente"), ("MINI COMPONENTE LG CL65", "Minicomponente"),
      ("Barra de sonido Samsung HW-B450 para TV", "Barra de sonido"), ("Soundbar LG S40T", "Barra de sonido"),
      ("Home Theater Sony HT-S20R 5.1", "Home theater"),
      ("Auricular JBL Tune 520BT Bluetooth", "Auricular"), ("Samsung Galaxy Buds FE", "Auricular"),
      ("Apple AirPods Pro 2", "Auricular")]
NO = ["Auricular Bluetooth TWS Inalámbrico", "Micrófono Karaoke inalámbrico", "Parlante para auto 6x9 Pioneer",
      "Estéreo para auto con Bluetooth", "Soporte para barra de sonido", "Cable auxiliar 3.5mm",
      "TV Samsung 55\" Crystal UHD + Barra de sonido de regalo"]

def test_detecta_audio_y_tipo():
    for t, tipo in SI:
        assert detectar_categoria(t, None) == "audio", t
        assert atributos(t).tipo == tipo, t

def test_no_es_audio():
    for t in NO:
        assert detectar_categoria(t, None) != "audio", t
    assert detectar_categoria(NO[-1], None) == "televisores"
```
- [ ] **Step 2:** Correr `pytest tests/test_audio.py -q` → FAIL.
- [ ] **Step 3:** Implementar. La regla de audio va **antes** de televisores y después de accesorios/otros; agregar a la regla de accesorios "micrófono/microfono" y "para auto/automotriz/autoradio/estéreo" solo cuando hay palabra de audio. Ojo: la regla de accesorios actual ya captura "auricular" y "soporte": el auricular de marca debe salir como `audio` antes de esa regla. Combos que empiezan con TV/Smart TV siguen en televisores. Agregar a las marcas conocidas las de Global Constraints que falten (JBL, Bose, Edifier...). `tipo` se llena en `atributos()` solo si `categoria == "audio"`.
- [ ] **Step 4:** `pytest -q` → todo pasa (los 137 previos + nuevos).
- [ ] **Step 5:** Commit `Audio: detección y tipo`.

### Task 2: Agrupar y nombre

**Files:**
- Modify: `chetek/match.py` (`agrupar`, `COMPARADORES`, nombre del grupo)
- Test: `tests/test_audio.py`

**Interfaces:**
- Consumes: `Atributos.tipo`, `Atributos.codigo_modelo`, `modelo_tokens`.
- Produces: bloque `("audio", marca, tipo)`; comparador `_mismo_audio(a, b) -> bool`; nombre `f"{tipo} {Marca} {modelo}"`.

- [ ] **Step 1: Test que falla:**
```python
from chetek.match import agrupar
from chetek.models import Oferta

def _o(tienda, titulo, precio):
    return Oferta(tienda=tienda, sku_tienda=titulo, titulo=titulo, url="https://x/" + tienda, precio_contado=precio)

def test_agrupa_mismo_parlante():
    g = agrupar([_o("alex", "Parlante JBL Flip 6 Negro", 900_000), _o("tupi", "PARLANTE JBL FLIP6 BLUETOOTH", 950_000),
                 _o("olier", "Parlante JBL Flip 5 Azul", 700_000)])
    audio = sorted((sorted(x.tiendas) for x in g if x.categoria == "audio"))
    assert audio == [["alex", "tupi"], ["olier"]]
    assert any(x.nombre.startswith("Parlante JBL Flip 6") for x in g)
```
- [ ] **Step 2:** FAIL. **Step 3:** Implementar: normalizar "flip6"→"flip 6" (letras+dígito pegados en modelo), `_mismo_audio` = mismo código base (como `_mismo_tv`) o mismos tokens de modelo sin colores. `falta_para_comparar` no cambia (pide marca).
- [ ] **Step 4:** `pytest -q` pasa. **Step 5:** Commit `Audio: agrupar`.

### Task 3: Reporte y CLI

**Files:**
- Modify: `chetek/report.py` (`CATEGORIAS`, `PRECIO_MINIMO_UNICA`, `exclusivas`), `chetek/__main__.py` (default de `--categorias`), `chetek/collectors/base.py` (`SLUG_CATEGORIAS["audio"]`)
- Test: `tests/test_audio.py`

**Interfaces:**
- Produces: `"audio"` al final de `CATEGORIAS`; `SLUG_CATEGORIAS["audio"]` = regex de slug `^(parlante|altavoz|speaker|torre-de-sonido|minicomponente|mini-componente|microsistema|barra-de-sonido|soundbar|home-theater|auricular|audifono|headset|airpods|jbl|galaxy-buds)(-|$)`.

- [ ] **Step 1: Test que falla:** un grupo de 1 tienda "Auricular" de Gs. 120.000 no entra en `exclusivas`, uno de 160.000 sí; un "Parlante" de 110.000 sí, de 90.000 no.
- [ ] **Step 2:** FAIL. **Step 3:** Implementar (el mínimo de auricular se decide con `g.nombre.startswith("Auricular")`).
- [ ] **Step 4:** `pytest -q` pasa. **Step 5:** Commit `Audio: reporte`.

### Task 4: Tiendas

**Files:**
- Modify: `chetek/collectors/{bigcenter,electrojet,electromax,magento_graphql,porta,rubendario,shopify,tupi,woocommerce,chacomer}.py` (mapa de categorías). `fenicio` y `universo` usan `SLUG_CATEGORIAS` (Task 3); verificar.
- Modify: `herramientas/tupi_pc.py` (`CATEGORIAS`), `herramientas/tupi-boton.js` (id de categoría → `"audio"`).

**Interfaces:**
- Consumes: `SLUG_CATEGORIAS["audio"]`.

- [ ] **Step 1:** Para cada tienda, buscar en su sitio la(s) categoría(s) de audio (parlantes, audio, sonido, auriculares) con el mismo tipo de dato que ya usa su mapa (id numérico, ruta, colección, regex). Revisar robots.txt. Anotar con comentario `# audio, 08/12/2026`. Tiendas sin audio: sin entrada.
- [ ] **Step 2:** Prueba en vivo por tienda, a paso lento: `.venv/Scripts/python.exe -m chetek --db <scratch>/a.db recolectar --tiendas <t> --categorias audio --limite 30` → más de 0 ofertas y títulos de audio.
- [ ] **Step 3:** `pytest -q` pasa. **Step 4:** Commit `Audio: categorías de cada tienda`.

### Task 5: Web y redes

**Files:**
- Modify: `web/datos.js` (nombre "Audio"), `web/redes.js` (`EMOJI` 🔊, hashtag `#audio`, frase "un equipo de audio nuevo"), `web/index.html` (si lista categorías a mano), `herramientas/paginas_categoria.py` (`"audio": ("Audio", "audio", "todo el")`), `herramientas/redes_auto.py` (emoji 🔊, `#audio`).
- Test: `tests/test_paginas.py` / `tests/test_seo.py` existentes.

- [ ] **Step 1:** Agregar `audio` en cada archivo, igual que `muebles`.
- [ ] **Step 2:** Generar con los datos de la prueba de Task 4 y abrir `cuotas/audio/` localmente: título, lista y precios se ven.
- [ ] **Step 3:** `pytest -q` pasa. **Step 4:** Commit `Audio: web y redes`.

### Task 6: LEEME, prueba conjunta y PR

- [ ] **Step 1:** `LEEME.md`: Audio en "Qué productos compara" (tipos, auriculares solo de marca, mínimos).
- [ ] **Step 2:** `comparar` con las bases de la Task 4 → revisar `comparacion.csv` (grupos de audio) y `no-reconocidos.csv` (audio).
- [ ] **Step 3:** Commit, push de la rama `categoria-audio` y PR con el resumen de la prueba. Merge antes del jueves 10/12 00:01.
