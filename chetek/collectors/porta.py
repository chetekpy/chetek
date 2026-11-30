"""Recolector para tiendas hechas por Porta Agencia Web
(Alex, Electroban, González Giménez por página de producto; Olier, Sueñolar y Koala por su API de listado).

Dos fuentes posibles, con los mismos datos (precio, lista, stock, código de barras, cuotas):
- Página /producto/ID/slug -> componente <ficha-producto :skus="[...]"> (Alex, Electroban, González Giménez).
- Endpoint JSON /get-productos?page=N&categoria=ID que usa el propio catálogo del sitio (Olier, Sueñolar, Koala,
  que no publican sitemap). Los ID de categoría salen de los enlaces /categoria/ID/slug de la portada.
"""
from __future__ import annotations

import html as htmlmod
import json
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import SLUG_CATEGORIAS, a_entero, filtrar_por_categoria, locs

_FICHA_RE = re.compile(r"<ficha-producto\s(.*?)>", re.S)
_ATTR_RE = re.compile(r'([:\w-]+)="([^"]*)"')
_BRAND_RE = re.compile(r'<meta property="product:brand" content="([^"]+)"')
_CAT_LINK_RE = re.compile(r'/categoria/(\d+)/([a-z0-9-]+)')

# Slugs de categoría (no de producto) por categoría de Chetek
CAT_SLUGS = {
    "celulares": re.compile(r"^(celulares?|smartphones?)$"),
    "televisores": re.compile(r"^(televisores?|tv|smart-tv|tvs)$"),
    "heladeras": re.compile(r"^(heladeras?|refrigeracion)$"),
    "lavarropas": re.compile(r"^(lavarropas|lavado|lavado-y-secado)$"),
    "motos": re.compile(r"^(motos|motocicletas|motonetas)$"),
    "sommiers": re.compile(r"^(sommiers?|juegos?-de-sommier|sommier-juego-completo|colchones|camas-y-colchones)$"),
}


def _planes(cuotas) -> list[PlanCuotas]:
    planes = {}
    for c in cuotas or []:
        n = c.get("cuota") or c.get("cantidad")
        monto = c.get("monto_cuota")
        oferta = c.get("monto_oferta")
        if oferta and monto and 0 < oferta < monto:  # González Giménez: cuota promocional
            monto = oferta
        if n and monto:
            planes[int(n)] = PlanCuotas(int(n), int(monto), "propia")
    return sorted(planes.values(), key=lambda p: p.n_cuotas)


def sku_a_oferta(s: dict, tienda: str, url: str, marca=None, categoria=None) -> Oferta | None:
    contado = a_entero(s.get("getPrecio")) or a_entero(s.get("precio_oferta")) or a_entero(s.get("precio_retail"))
    if not contado:
        return None
    lista = max(a_entero(s.get("precio_lista")) or 0, a_entero(s.get("precio_retail")) or 0,
                a_entero(s.get("getPrecioAnterior")) or 0)
    cat = s.get("categoria") or {}
    prod = s.get("producto") or {}
    img = (s.get("imagenes_secundarias") or [None])[0] or s.get("primera_imagen")
    return Oferta(
        tienda=tienda,
        sku_tienda=str(s.get("codigo_articulo") or s.get("id")),
        titulo=re.sub(r"\s+", " ", s.get("nombre", "")).strip(),
        url=url or s.get("url_ver") or s.get("enlace") or "",
        precio_contado=contado,
        precio_lista=lista if lista > contado else None,
        marca=marca or ((prod.get("marca") or {}).get("nombre") if isinstance(prod.get("marca"), dict) else None),
        categoria_tienda=categoria or cat.get("nombre"),
        ean=s.get("codigo_barras") or s.get("ean") or None,
        en_stock=(a_entero(s.get("existencia")) or 0) > 0,
        imagen=img if isinstance(img, str) else None,
        planes=_planes(s.get("cuotas")),
    )


_ADD_RE = re.compile(r"<add-to-cart-with-input\s(.*?)>", re.S)
_OG_TITLE_RE = re.compile(r'<meta property="og:title" content="([^"]*)"')


def _parsear_add_to_cart(html: str, tienda: str, url: str) -> Oferta | None:
    """Variante de Electroban: <add-to-cart-with-input precio=... v-bind:cuotas=...>."""
    m = _ADD_RE.search(html)
    t = _OG_TITLE_RE.search(html)
    if not m or not t:
        return None
    a = {k.split(":")[-1]: htmlmod.unescape(v) for k, v in _ATTR_RE.findall(m.group(1))}
    s = {"nombre": htmlmod.unescape(t.group(1)), "codigo_articulo": a.get("codigo_articulo"),
         "getPrecio": a.get("precio"), "getPrecioAnterior": a.get("precio-anterior"),
         "existencia": a.get("existencia"), "cuotas": json.loads(a.get("cuotas") or "[]")}
    b = _BRAND_RE.search(html)
    return sku_a_oferta(s, tienda, url, htmlmod.unescape(b.group(1)) if b else None)


def parsear_producto(html: str, tienda: str, url: str) -> Oferta | None:
    m = _FICHA_RE.search(html)
    if not m:
        return _parsear_add_to_cart(html, tienda, url)
    attrs = {k.lstrip(":"): htmlmod.unescape(v) for k, v in _ATTR_RE.findall(m.group(1))}
    if "skus" not in attrs:
        return None
    skus = json.loads(attrs["skus"])
    s = skus[0] if isinstance(skus, list) else skus
    b = _BRAND_RE.search(html)
    return sku_a_oferta(s, tienda, url, attrs.get("marca-nombre") or (htmlmod.unescape(b.group(1)) if b else None),
                        attrs.get("categoria-nombre"))


def _slug(u: str) -> str:
    m = re.search(r"/producto/\d+/(.+)$", urlsplit(u).path)
    return m.group(1) if m else ""


# Alex vende motos Star en una sección propia (/motos/ID). Las fichas se llaman solo "XRM 150" (sin "moto" ni marca),
# así que el filtro por nombre del sitemap no las encuentra: se leen del listado que usa esa sección. (30/11/2026)
MOTOS_CATEGORIA = {"alex": 97}


def oferta_moto(s: dict, tienda: str) -> Oferta | None:
    """Una moto del listado de motos: el nombre corto ("XRM 150") se completa con "Moto" + marca + cilindrada."""
    p = s.get("producto") or {}
    marca = re.sub(r"^moto\s*", "", ((p.get("marca") or {}).get("nombre") or ""), flags=re.I).strip().title() or None
    nombre = re.sub(r"\s+", " ", s.get("nombre", "")).strip()
    titulo = f"Moto {marca + ' ' if marca and marca.lower() not in nombre.lower() else ''}{nombre}"
    cc = re.search(r"(\d{2,4})\s*cc", p.get("titulo_pagina") or "", re.I)
    if cc and cc.group(1) not in nombre:
        titulo += f" {cc.group(1)}cc"
    return sku_a_oferta({**s, "nombre": titulo}, tienda, s.get("url_ver") or "", marca, "motos")


def recolectar_motos(cliente, tienda: str, base: str) -> Iterator[Oferta]:
    page, ultima = 1, 1
    while page <= ultima:
        d = cliente.get_json(f"{base}/catalogo/get-productos?page={page}&categoria={MOTOS_CATEGORIA[tienda]}",
                             headers={"X-Requested-With": "XMLHttpRequest"})
        pag = d["paginacion"]
        ultima = pag.get("last_page") or 1
        for s in pag.get("data") or []:
            o = oferta_moto(s, tienda)
            if o:
                yield o
        page += 1


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    """Modo sitemap + página de producto."""
    vistas: set[str] = set()
    if "motos" in categorias and tienda in MOTOS_CATEGORIA:
        try:
            for o in recolectar_motos(cliente, tienda, base):
                vistas.add(o.url)
                yield o
        except Exception as e:
            print(f"  [{tienda}] error en el listado de motos: {e}")
    urls = [u for u in filtrar_por_categoria(locs(cliente.get(base + "/sitemap.xml")), categorias, _slug) if u not in vistas]
    for u in urls[:limite]:
        try:
            o = parsear_producto(cliente.get(u), tienda, u)
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o


def recolectar_api(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    """Modo API de listado (sitios sin sitemap)."""
    portada = cliente.get(base + "/")
    cats = {}
    for cid, slug in _CAT_LINK_RE.findall(portada):
        for c in categorias:
            if CAT_SLUGS[c].match(slug):
                cats[cid] = c
    vistos, n = set(), 0
    for cid, cat in cats.items():
        page, ultima = 1, 1
        while page <= ultima:
            d = cliente.get_json(f"{base}/get-productos?page={page}&categoria={cid}")
            pag = d["paginacion"]
            ultima = pag.get("last_page") or 1
            for s in pag.get("data") or []:
                if s.get("id") in vistos:
                    continue
                vistos.add(s.get("id"))
                o = sku_a_oferta(s, tienda, s.get("url_ver") or s.get("enlace") or "", None, cat)
                # en el listado, solo productos de la categoría pedida (las categorías mezclan accesorios)
                if o and SLUG_CATEGORIAS[cat].match(_slug(o.url) or ""):
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
            page += 1
