"""Recolector para Tupi (tupi.com.py), sitio propio en PHP.

El sitio no tiene sitemap útil. Las páginas /categoria/ID/slug cargan los productos desde
/buscar_paginacion_v4.php?tipo=categoria&categorias=ID, que devuelve JSON con el HTML de 12 tarjetas
por página y la URL de la página siguiente (`next_data_url`, `hay_mas`).

Cada tarjeta trae todo lo que hace falta, sin abrir la ficha:
- precio contado (y el precio anterior tachado, si hay oferta),
- todos los planes de cuotas del crédito propio de Tupi (2x a 15x),
- código del artículo y "En Stock".
Los artículos con código MKP... son del marketplace de Tupi (los vende otra empresa a través de Tupi).

robots.txt (29/11/2026) solo tiene reglas para los robots de Google y no prohíbe nada.

PERO (29/11/2026): Cloudflare le muestra el desafío "Just a moment..." (403, cf-mitigated: challenge) a todo pedido
que llega desde servidores como GitHub Actions, incluso a robots.txt. No se intenta pasarlo.
Desde la PC del proyecto (03/12/2026) Tupi sí responde, así que una tarea de Windows corre herramientas/tupi_pc.py
martes y viernes a la mañana, después de cada recolección: lee las categorías con este mismo recolector y sube los precios a la rama
`datos` (tupi/precios.csv). De reserva queda el botón del navegador (web/tupi-boton.html), que pega en la planilla
"Chetek - precios Tupi". Si el sitio no responde, el recolector lee las dos cosas (solo filas de los últimos días).
"""
from __future__ import annotations

import csv
import html as htmlmod
import io
import os
import re
import subprocess
import urllib.request
from datetime import date, timedelta
from typing import Iterator
from urllib.parse import quote_plus, urlsplit

from ..models import Oferta, PlanCuotas
from ..normalize import detectar_categoria
from .base import a_entero

# Categorías del sitio (ID de /categoria/ID/slug) por categoría de Chetek. Revisadas el 29/11/2026.
# No se usa "colchones" (391): son casi todos colchones inflables.
CATEGORIAS_TUPI = {
    "celulares": [443],
    "televisores": [461],
    "heladeras": [209],
    "congeladores": [206],  # Congeladores y freezers (16/12/2026)
    "cocinas": [36, 202, 194],  # Cocinas y hornos (madre), microondas, lavavajillas (18/12/2026)
    # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
    "pequenos": [186, 190] + [39],  # Pequeños electrodomésticos de cocina (18/12/2026)
    "lavarropas": [191, 192, 193],  # automáticos, semiautomáticos, lavasecarropas
    "motos": [434],  # motos a combustión
    "sommiers": [393],
    "aires": [182] + [178],  # Aires acondicionados (la 100 "acondicionador" no es de aires)
    "audio": [439, 440, 441, 459],  # Auriculares, Equipos de sonido, Parlantes, Barras de sonido (08/12/2026)
    "muebles": [9, 464],  # Muebles (living, comedor, dormitorio, oficina, jardín) y muebles gamer, 30/11/2026
}

# Además se usa el buscador de la tienda: Tupi carga algunos productos nuevos en secciones viejas ("Celulares y Tablets" 155,
# "Lavarropas Automáticas" 159) que no están en las de arriba. Medido el 2/1/2027: faltaban 26 celulares, 11 parlantes, unos 6
# lavarropas, 4 heladeras, 2 hornos, un congelador y hasta 18 planchas. En televisores, licuadoras, freidoras, microondas y anafes no faltaba ninguno.
BUSQUEDAS = {
    "celulares": ["celular"], "heladeras": ["heladera"], "congeladores": ["congelador"], "lavarropas": ["lavarropa"],
    "aires": ["aire acondicionado", "ventilador"], "cocinas": ["horno"], "pequenos": ["plancha"],
    "audio": ["parlante", "auricular", "barra de sonido"],
}

# Freno por si la paginación no termina nunca. Hasta el 22/12/2026 era 100 y cortaba muebles (12 por página).
MAX_PAGINAS = 600

_UNIDAD_RE = re.compile(r'<div class="product_unit\b[^>]*data-articulo="([^"]+)"')
_URL_RE = re.compile(r'<a href="(https?://[^"]+/producto/[^"]+)" rel="tag">\s*(.*?)<span class="prod_verdetalleslink"', re.S)
_CONTADO_RE = re.compile(r'add_to_cart_button_contado[^>]*>(.*?)</a>', re.S)
_TACHADO_RE = re.compile(r'''<span class=['"]precio_tachado['"]>\s*(.*?)</span>''', re.S)
_SELECT_RE = re.compile(r'<ul class="select_ul">(.*?)</ul>', re.S)
_CUOTA_RE = re.compile(r'<p>\s*(\d+)x\s*Gs\.?\s*([\d.]+)\s*</p>')
_IMG_RE = re.compile(r'<img[^>]+class="img-responsive media-object[^"]*"[^>]*src="([^"]+)"')
_TAGS_RE = re.compile(r"<[^>]+>")


def _texto(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(_TAGS_RE.sub(" ", s))).strip()


def parsear_tarjeta(bloque: str, tienda: str, categoria: str | None = None) -> Oferta | None:
    """Convierte el HTML de una tarjeta (div.product_unit) en una Oferta."""
    sku = _UNIDAD_RE.search(bloque)
    link = _URL_RE.search(bloque)
    contado = _CONTADO_RE.search(bloque)
    if not (sku and link and contado):
        return None
    precio_html = contado.group(1)
    tachado = _TACHADO_RE.search(precio_html)
    lista = a_entero(tachado.group(1)) if tachado else None
    precio = a_entero(_TACHADO_RE.sub("", precio_html))
    if not precio:
        return None
    planes = {}
    sel = _SELECT_RE.search(bloque)
    if sel:
        for n, monto in _CUOTA_RE.findall(sel.group(1)):
            # el <p> es la cuota vigente; la tachada (si hay) está en un <span> aparte
            planes[int(n)] = PlanCuotas(int(n), a_entero(monto), "propia")
    img = _IMG_RE.search(bloque)
    codigo = sku.group(1).strip()
    return Oferta(
        tienda=tienda,
        sku_tienda=codigo,
        titulo=_texto(link.group(2)),
        url=link.group(1).strip(),
        precio_contado=precio,
        precio_lista=lista if lista and lista > precio else None,
        categoria_tienda=categoria,
        en_stock=True if "En Stock" in bloque else None,
        imagen=htmlmod.unescape(img.group(1)) if img else None,
        planes=sorted(planes.values(), key=lambda p: p.n_cuotas),
    )


def parsear_listado(html: str, tienda: str, categoria: str | None = None) -> list[Oferta]:
    """Separa el HTML del listado en tarjetas y las convierte."""
    inicios = [m.start() for m in _UNIDAD_RE.finditer(html)]
    out = []
    for i, ini in enumerate(inicios):
        fin = inicios[i + 1] if i + 1 < len(inicios) else len(html)
        o = parsear_tarjeta(html[ini:fin], tienda, categoria)
        if o:
            out.append(o)
    return out


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    """Primero el sitio; si no entrega nada (bloqueo de Cloudflare), la planilla que llena el responsable."""
    n = 0
    for o in recolectar_sitio(cliente, tienda, base, categorias, limite):
        n += 1
        yield o
    if n == 0:
        # lo que subió la PC primero y la planilla después: si un producto está en los dos el mismo día, gana la planilla
        pc = leer_archivo_datos()
        # filas de la planilla más viejas que lo de la PC sobran: productos que Tupi ya no tiene o precios viejos
        fechas = [f for f in (_fecha(l.split(",", 1)[0].strip()) for l in pc.splitlines()) if f]
        filas = desde_planilla(pc + "\n" + leer_planilla(), tienda, categorias, desde=max(fechas, default=None))
        print(f"  [{tienda}] el sitio no respondió; {len(filas)} productos de la PC y de la planilla manual")
        yield from filas[:limite]


# --- Planilla "Chetek - precios Tupi" (la llena el responsable con el botón de web/tupi-boton.html) ---
# ID de la planilla (está en su dirección: docs.google.com/spreadsheets/d/<ID>/edit).
PLANILLA_ID = "12mFZkQs_wDByqBVLF-FK1M2Pipfapa8QCBmI1tIYq5M"
COLUMNAS = ["fecha", "codigo", "titulo", "enlace", "contado", "antes", "cuotas", "stock", "categoria"]
# Una fila sirve hasta 4 días: la lectura del viernes a la mañana alcanza justo para el martes 00:01. Si no hubo otra, Tupi queda
# afuera de esa recolección en vez de mostrar un precio viejo como si fuera de hoy.
DIAS_VIGENCIA = 4
_PLAN_RE = re.compile(r"(\d+)\s*x\s*([\d.]+)")


def planilla_url() -> str | None:
    pid = os.environ.get("CHETEK_PLANILLA_TUPI") or PLANILLA_ID
    return f"https://docs.google.com/spreadsheets/d/{pid}/export?format=csv" if pid else None


def leer_planilla() -> str:
    url = planilla_url()
    if not url:
        print("  [tupi] todavía no hay planilla de precios de Tupi")
        return ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ChetekBot/0.1"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        print(f"  [tupi] no se pudo leer la planilla de precios ({type(e).__name__})")
        return ""


# --- Precios que sube la PC del proyecto (herramientas/tupi_pc.py) a la rama `datos` ---
ARCHIVO_DATOS = "tupi/precios.csv"


def a_texto(ofertas, fecha: date) -> str:
    """Ofertas -> CSV con las mismas columnas de la planilla (así las lee desde_planilla)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNAS)
    for o in ofertas:
        w.writerow([fecha.isoformat(), o.sku_tienda, o.titulo, o.url, o.precio_contado, o.precio_lista or "",
                    " ".join(f"{p.n_cuotas}x{p.monto_cuota}" for p in o.planes),
                    "si" if o.en_stock else "", o.categoria_tienda or ""])
    return buf.getvalue()


def leer_archivo_datos(archivo: str = ARCHIVO_DATOS, tienda: str = "tupi") -> str:
    """tupi/precios.csv (o `archivo`) de la rama `datos` del propio repo (vía git). Si no está o no se puede, nada."""
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8",
                              timeout=120, check=True).stdout
    try:
        git("fetch", "--quiet", "--depth=1", "origin", "datos")
        return git("show", f"FETCH_HEAD:{archivo}")
    except Exception as e:
        print(f"  [{tienda}] sin precios subidos desde la PC ({type(e).__name__})")
        return ""


def _fecha(t: str) -> date | None:
    """'2026-11-29' o, si Google Sheets la convirtió a fecha local, '29/11/2026'."""
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", t) or re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if not m:
        return None
    a, b, c = (int(x) for x in m.groups())
    try:
        return date(a, b, c) if a > 31 else date(c, b, a)
    except ValueError:
        return None


def foto(url: str) -> str | None:
    """La foto de un artículo sale de su dirección: /producto/<código>/<NOMBRE> -> /imagen_articulo/<código>__320__320__<NOMBRE>.
    La planilla no la trae. Comprobado el 1/1/2027 con cinco productos."""
    m = re.fullmatch(r"(https://www\.tupi\.com\.py)/producto/([^/]+)/([^/?#]+)", url)
    return f"{m[1]}/imagen_articulo/{m[2]}__320__320__{m[3]}" if m else None


def desde_planilla(texto_csv: str, tienda: str, categorias, hoy: date | None = None,
                   desde: date | None = None) -> list[Oferta]:
    """Filas pegadas por el responsable -> Ofertas. Ignora encabezados repetidos, filas viejas (o anteriores a `desde`)
    o rotas; si un producto aparece varias veces, gana la fila más nueva."""
    hoy = hoy or date.today()
    limite = max(hoy - timedelta(days=DIAS_VIGENCIA), desde or date.min)
    mejores: dict[str, tuple[date, Oferta]] = {}
    for f in csv.reader(io.StringIO(texto_csv or "")):
        if len(f) < 7 or f[0].strip().lower() == "fecha":
            continue
        d = dict(zip(COLUMNAS, (c.strip() for c in f)))
        fecha = _fecha(d["fecha"])
        if not fecha:
            continue
        # sin categoría (el responsable copió desde una búsqueda o un filtro): se deduce del nombre del producto
        cat = d.get("categoria") or detectar_categoria(d.get("titulo", ""), None)
        if fecha < limite or fecha > hoy + timedelta(days=1) or cat not in categorias:
            continue
        url = d["enlace"]
        if not url.startswith("https://www.tupi.com.py/producto/"):
            continue
        precio, antes = a_entero(d["contado"]), a_entero(d["antes"])
        if not (d["codigo"] and d["titulo"] and precio):
            continue
        planes = {int(n): PlanCuotas(int(n), a_entero(m), "propia") for n, m in _PLAN_RE.findall(d["cuotas"])}
        o = Oferta(tienda=tienda, sku_tienda=d["codigo"], titulo=d["titulo"], url=url, precio_contado=precio,
                   precio_lista=antes if antes and antes > precio else None, categoria_tienda=cat,
                   en_stock=True if d.get("stock", "").lower() in ("si", "sí") else None,
                   imagen=foto(url),
                   planes=sorted(planes.values(), key=lambda p: p.n_cuotas))
        previo = mejores.get(o.sku_tienda)
        if not previo or fecha >= previo[0]:
            mejores[o.sku_tienda] = (fecha, o)
    return [o for _, o in mejores.values()]


def recolectar_sitio(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    host = urlsplit(base).netloc
    vistos, n = set(), 0
    for cat in categorias:
        pedidos = [(f"tipo=categoria&categorias={c}", None) for c in CATEGORIAS_TUPI.get(cat, [])]
        pedidos += [(f"tipo=busqueda&query={quote_plus(b)}", b) for b in BUSQUEDAS.get(cat, [])]
        for pedido, busqueda in pedidos:
            url = f"{base}/buscar_paginacion_v4.php?{pedido}"
            paginas = 0
            while url and paginas < MAX_PAGINAS:
                paginas += 1
                try:
                    d = cliente.get_json(url)
                except Exception as e:
                    print(f"  [{tienda}] error en {url}: {e}")
                    break
                ofertas = parsear_listado(d.get("response") or "", tienda, cat)
                if busqueda:  # trae primero lo que empieza con esa palabra y después repuestos, organizadores, etc.
                    ofertas = [o for o in ofertas if o.titulo.lower().startswith(busqueda)]
                    if not ofertas:
                        break
                for o in ofertas:
                    # del buscador, solo lo de esta categoría y sin agregados ("AIRE ... + INSTALACION" no es el mismo producto)
                    if busqueda and ("+" in o.titulo or detectar_categoria(o.titulo, None) != cat):
                        continue
                    if o.sku_tienda in vistos:
                        continue
                    vistos.add(o.sku_tienda)
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
                sig = d.get("next_data_url") if d.get("hay_mas") else None
                # solo seguir enlaces del mismo sitio
                url = sig if sig and urlsplit(sig).netloc == host else None
            if url and paginas >= MAX_PAGINAS:
                print(f"  [{tienda}] AVISO: {pedido} tiene más de {MAX_PAGINAS} páginas; quedaron productos sin leer")
