"""Recolector para tiendas en plataforma Fenicio (Bristol, Tienda Gonzalito, Alemania Cell).

Fuente: sitemap/catalogo-articulos.xml -> página de cada artículo, que incluye
un JSON con código, marca, categoría y precio, y un <select> con los planes de
cuotas (data-cuotas / data-precio).
"""
from __future__ import annotations

import json
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import a_entero, filtrar_por_categoria, locs

_PLAN_RE = re.compile(r'(?:data-(?:cuotas|numero)="|value="Cuota_)(\d+)"\s+data-precio="([\d.]+)"')
_VENTA_RE = re.compile(r'class="precio venta">\s*<span class="sim">PYG</span>\s*<span class="monto">([\d.]+)')
_LISTA_RE = re.compile(r'class="precio lista">\s*<span class="sim">PYG</span>\s*<span class="monto">([\d.]+)')


def parsear_articulo(html: str, tienda: str, url: str) -> Oferta | None:
    i = html.find('{"sku":{"fen"')
    if i < 0:
        return None
    d, _ = json.JSONDecoder().raw_decode(html, i)
    prod, var = d.get("producto", {}), d.get("variante", {})
    contado = a_entero(d.get("precioMonto"))
    # Solo el bloque de compra del artículo principal (excluye "relacionados")
    i = html.find('id="frmComprarArticulo"')
    bloque = html[i:] if i >= 0 else html
    fin = bloque.find("</select>", bloque.find("selectorPlazos")) if "selectorPlazos" in bloque else bloque.find("</form>")
    bloque = bloque[: fin if fin > 0 else len(bloque)]
    v = _VENTA_RE.search(bloque)
    if v:  # el precio visible manda (puede incluir promos)
        contado = a_entero(v.group(1))
    if not contado:
        return None
    lista = _LISTA_RE.search(bloque)
    planes = {}
    for n, monto in _PLAN_RE.findall(bloque):
        planes[int(n)] = PlanCuotas(int(n), a_entero(monto), "propia")
    img = (var.get("img") or {}).get("u")
    return Oferta(
        tienda=tienda,
        sku_tienda=prod.get("codigo") or var.get("codigo"),
        titulo=d.get("nombreCompleto") or d.get("nombre"),
        url=url,
        precio_contado=contado,
        precio_lista=(a_entero(lista.group(1)) if lista and a_entero(lista.group(1)) > contado else None),
        marca=prod.get("marca"),
        categoria_tienda=prod.get("categoria"),
        en_stock=var.get("tieneStock"),
        imagen=("https:" + img) if img and img.startswith("//") else img,
        planes=sorted(planes.values(), key=lambda p: p.n_cuotas),
        aviso="outlet" if d.get("outlet") is True else None,  # solo el del producto: los "relacionados" traen el suyo
    )


def _slug(u: str) -> str:
    path = urlsplit(u).path
    return path.split("/catalogo/", 1)[1] if "/catalogo/" in path else ""


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    urls = filtrar_por_categoria(locs(cliente.get(base + "/sitemap/catalogo-articulos.xml")), categorias, _slug)
    for u in urls[:limite]:
        try:
            o = parsear_articulo(cliente.get(u), tienda, u)
        except Exception as e:  # una página rota no frena el resto
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o


# Alemania Cell nombra sus celulares por marca ("samsung-galaxy-s26-...", "xiaomi-poco-...", "honor-x7e-..."),
# sin "celular" en la dirección. Se abren esos artículos y se guardan solo los que la tienda pone en "Celulares".
_CELULAR_POR_MARCA = re.compile(r"^(samsung-galaxy-|xiaomi-|redmi-|poco-|honor-|motorola-|oppo-|google-pixel|nokia-|tecno-|infinix-|realme-)", re.I)


def recolectar_alemaniacell(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    todas = locs(cliente.get(base + "/sitemap/catalogo-articulos.xml"))
    urls = filtrar_por_categoria(todas, categorias, _slug)
    extra = []
    if "celulares" in categorias:
        ya = set(urls)
        extra = [u for u in todas if u not in ya and _CELULAR_POR_MARCA.search(_slug(u))]
    revisar = set(extra)
    for u in (urls + extra)[:limite]:
        try:
            o = parsear_articulo(cliente.get(u), tienda, u)
        except Exception as e:  # una página rota no frena el resto
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o and (u not in revisar or (o.categoria_tienda or "").startswith("Celulares")):
            yield o
