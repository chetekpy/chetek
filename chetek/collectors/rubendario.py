"""Recolector para Rubén Darío Comercial (rubendariocomercial.com.py).

El sitio está hecho con la misma plataforma que Olier, Sueñolar y Koala (Porta Agencia Web): el
catálogo se carga desde /get-productos?page=N, que devuelve 20 productos por página con precio
contado, stock y todos los planes de cuotas propios (2 a 18 cuotas). Se reutiliza el conversor de porta.py.

Diferencia con las otras tiendas Porta: el filtro `categoria=ID` de este sitio mezcla categorías
vecinas (la página "Heladera" muestra estufas y ventiladores). El filtro exacto es `categorias=ID`.
Algunos productos están cargados en la categoría madre (por ejemplo un lavarropas en "Hogar"), así
que también se recorren esas, quedándose solo con lo que por el nombre es de la categoría.

robots.txt (29/11/2026): "User-agent: * / Disallow:" (no prohíbe nada). No tiene sitemap.
No muestra promociones con tarjeta de banco en la web (solo cuotas propias).
No vende motos (29/11/2026).
"""
from __future__ import annotations

import re
from typing import Iterator

from ..models import Oferta
from urllib.parse import urlsplit

from .base import SLUG_CATEGORIAS
from .porta import sku_a_oferta

# Categorías propias del sitio (ID de /categoria/ID/slug), revisadas el 29/11/2026.
CATEGORIAS_RD = {
    "celulares": [129],     # Teléfonos/Smartphone
    "televisores": [61],    # Televisor
    "heladeras": [53],      # Heladera
    "congeladores": [123],  # Refrigeración: están sueltos en la categoría madre (16/12/2026)
    "cocinas": [41],        # Cocina (18/12/2026)
    "pequenos": [82, 83],   # Pequeños, Batidora (18/12/2026)
    # sin ID propio a la vista: están sueltos en Hogar y Pequeños, se eligen por nombre (18/12/2026)
    "ventiladores": [40, 82, 124],
    "limpieza": [40, 82],
    "lavarropas": [52],     # Lavarropas y Secarropas
    "aires": [124],         # Aire acondicionado
    "sommiers": [114],      # Somier
    "muebles": [106, 107],  # Muebles, Juego de livings (30/11/2026)
    "audio": [29, 30],      # Sonido, Minicomponente y parlantes (08/12/2026)
}
# Categorías madre u "Outlet", donde a veces quedan productos sueltos.
MADRES = {
    "celulares": [128],     # Tecnología
    "televisores": [60],    # Imagen
    "heladeras": [123, 40],  # Refrigeración, Hogar
    "cocinas": [40],
    "lavarropas": [40],     # Hogar
    "sommiers": [106],      # Muebles
}
OUTLET = 162

# Acá los celulares se llaman "TELEFONO ..." (el patrón general solo conoce "celular", "smartphone", "iphone")
_EXTRA = {"celulares": re.compile(r"^telefono-(?!inalambrico|fijo)", re.I)}


def _slug(u: str) -> str:
    m = re.search(r"/producto/\d+/(.+)$", urlsplit(u or "").path)
    return m.group(1) if m else ""


def categoria_por_nombre(url: str, categorias) -> str | None:
    s = _slug(url)
    for c in categorias:
        if SLUG_CATEGORIAS[c].match(s) or (c in _EXTRA and _EXTRA[c].match(s)):
            return c
    return None


def parsear_pagina(d: dict, tienda: str, categorias) -> list:
    out = []
    for s in (d.get("paginacion") or {}).get("data") or []:
        url = s.get("url_ver") or ""
        cat = categoria_por_nombre(url, categorias)
        if not cat:
            continue
        o = sku_a_oferta(s, tienda, url, None, cat)
        if o:
            out.append(o)
    return out


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    categorias = [c for c in categorias if c in CATEGORIAS_RD]
    ids: list[int] = []
    for c in categorias:
        ids += CATEGORIAS_RD[c]
    for c in categorias:
        ids += [i for i in MADRES.get(c, []) if i not in ids]
    if categorias:
        ids.append(OUTLET)
    vistos, n = set(), 0
    for cid in ids:
        pagina, ultima = 1, 1
        while pagina <= ultima and pagina <= 100:
            url = f"{base}/get-productos?page={pagina}&categorias={cid}"
            try:
                d = cliente.get_json(url)
            except Exception as e:
                print(f"  [{tienda}] error en {url}: {e}")
                break
            ultima = (d.get("paginacion") or {}).get("last_page") or 1
            for o in parsear_pagina(d, tienda, categorias):
                if o.sku_tienda in vistos:
                    continue
                vistos.add(o.sku_tienda)
                yield o
                n += 1
                if limite and n >= limite:
                    return
            pagina += 1
