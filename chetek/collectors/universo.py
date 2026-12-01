"""Recolector para Universo (sitio Laravel propio, hecho por Porta pero con otra plantilla).

Fuente: sitemap.xml (solo para ubicar las secciones) -> listados /<categoria>/<subcategoria>?page=N
-> /<categoria>/<subcategoria>/<slug>-<sku>. Cada página de producto trae:
- `let ecommerceItem = {...}` (JSON de GA4): nombre, SKU, precio contado, stock, marca y categoría.
- Bloque "Comprá al contado": <span class="prev-price"> (precio antes del descuento) y <span class="price">.
- <select class="cuota-select"> con <option data-cuota="N" data-valor="X">: cuotas propias de la tienda.
El sitemap incluye productos dados de baja (página con "Gs. 0" y sin ecommerceItem): se descartan.
"""
from __future__ import annotations

import json
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import a_entero, filtrar_por_categoria, locs

_ITEM_RE = re.compile(r"let ecommerceItem = (\{.*?\});")
_CONTADO_RE = re.compile(r"Comprá al contado</h4>(.*?)</div>\s*</div>", re.S)
_PREV_RE = re.compile(r'class="prev-price">\s*Gs\.\s*([\d.]+)')
_PRECIO_RE = re.compile(r'class="price">\s*Gs\.\s*([\d.]+)')
_SELECT_RE = re.compile(r'<select name="cuota"[^>]*cuota-select[^>]*>(.*?)</select>', re.S)
_OPT_RE = re.compile(r'data-cuota="(\d+)"\s+data-valor="([\d.]+)"')
_IMG_RE = re.compile(r'id="pic-1">.*?<img src="([^"]+)"', re.S)


def parsear_producto(html: str, tienda: str, url: str) -> Oferta | None:
    m = _ITEM_RE.search(html)
    if not m:
        return None
    item = json.loads(m.group(1))
    contado = a_entero(item.get("price"))
    bloque = _CONTADO_RE.search(html)
    if bloque:  # el precio visible manda
        p = _PRECIO_RE.search(bloque.group(1))
        contado = a_entero(p.group(1)) if p else contado
    if not contado:
        return None
    prev = _PREV_RE.search(bloque.group(1)) if bloque else None
    lista = a_entero(prev.group(1)) if prev else None
    planes = {}
    s = _SELECT_RE.search(html)
    if s:
        for n, v in _OPT_RE.findall(s.group(1)):
            planes[int(n)] = PlanCuotas(int(n), a_entero(v), "propia")
    img = _IMG_RE.search(html)
    stock = item.get("quantity")
    return Oferta(
        tienda=tienda,
        sku_tienda=str(item.get("item_id")),
        titulo=re.sub(r"\s+", " ", item.get("item_name", "")).strip(),
        url=url,
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        marca=item.get("item_brand") or None,
        categoria_tienda=item.get("item_category") or None,
        en_stock=None if stock is None else a_entero(stock) > 0,
        imagen=img.group(1) if img else None,
        planes=sorted(planes.values(), key=lambda p: p.n_cuotas),
    )


def _slug(u: str) -> str:
    """Solo URLs de producto (categoria/subcategoria/slug); las de categoría tienen 1 o 2 tramos."""
    partes = urlsplit(u).path.strip("/").split("/")
    return partes[2] if len(partes) == 3 and partes[0] != "storage" else ""


def _links_listado(html: str, base: str, seccion: str) -> list[str]:
    pat = re.compile(r'href="(?:' + re.escape(base) + r')?(/' + re.escape(seccion) + r'/[a-z0-9-]+)"')
    return [base + p for p in dict.fromkeys(pat.findall(html))]


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    # El sitemap trae productos dados de baja (404), así que solo se usa para saber qué secciones
    # (categoria/subcategoria) tienen productos de las categorías de Chetek; los productos vigentes
    # salen de los listados de esas secciones (?page=N).
    sm = filtrar_por_categoria(locs(cliente.get(base + "/sitemap.xml")), categorias, _slug)
    secciones = dict.fromkeys("/".join(urlsplit(u).path.strip("/").split("/")[:2]) for u in sm)
    urls: list[str] = []
    for sec in secciones:
        page = 1
        while page <= 50:
            try:
                nuevos = [u for u in _links_listado(cliente.get(f"{base}/{sec}?page={page}"), base, sec) if u not in urls]
            except Exception as e:
                print(f"  [{tienda}] error en listado {sec} p{page}: {e}")
                if page == 1:  # sección sin listado: probar las URLs del sitemap (algunas darán 404)
                    urls += [base + urlsplit(u).path for u in sm if urlsplit(u).path.startswith(f"/{sec}/")]
                break
            if not nuevos:
                break
            urls += nuevos
            page += 1
    urls = filtrar_por_categoria(urls, categorias, _slug)
    for u in urls[:limite]:
        try:
            o = parsear_producto(cliente.get(u), tienda, u)
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o
