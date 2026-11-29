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
"""
from __future__ import annotations

import html as htmlmod
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import a_entero

# Categorías del sitio (ID de /categoria/ID/slug) por categoría de Chetek. Revisadas el 29/11/2026.
# No se usa "colchones" (391): son casi todos colchones inflables.
CATEGORIAS_TUPI = {
    "celulares": [443],
    "televisores": [461],
    "heladeras": [209],
    "lavarropas": [191, 192, 193],  # automáticos, semiautomáticos, lavasecarropas
    "motos": [434],  # motos a combustión
    "sommiers": [393],
}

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
    host = urlsplit(base).netloc
    vistos, n = set(), 0
    for cat in categorias:
        for cid in CATEGORIAS_TUPI.get(cat, []):
            url = f"{base}/buscar_paginacion_v4.php?tipo=categoria&categorias={cid}"
            paginas = 0
            while url and paginas < 100:
                paginas += 1
                try:
                    d = cliente.get_json(url)
                except Exception as e:
                    print(f"  [{tienda}] error en {url}: {e}")
                    break
                for o in parsear_listado(d.get("response") or "", tienda, cat):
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
