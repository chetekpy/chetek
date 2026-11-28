"""Recolector para Electrojet (sitio Next.js propio).

Fuente: sitemap.xml -> /producto/<slug>. El HTML renderizado trae "Precio contado",
el precio tachado (lista) y un <select aria-label="Cantidad de cuotas"> con "N× Gs. X".
"""
from __future__ import annotations

import html as htmlmod
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import a_entero, filtrar_por_categoria, locs

_TITLE_RE = re.compile(r'<meta property="og:title" content="([^"]*)"')
_IMG_RE = re.compile(r'<meta property="og:image" content="([^"]*)"')
_CONTADO_RE = re.compile(r'Precio contado</p>.*?Gs\.\s*(?:<!-- -->)?([\d.]+)</span>(?:<span[^>]*line-through[^>]*>Gs\.\s*(?:<!-- -->)?([\d.]+))?', re.S)
_SELECT_RE = re.compile(r'aria-label="Cantidad de cuotas"[^>]*>(.*?)</select>', re.S)
_OPT_RE = re.compile(r'<option value="(\d+)">\d+(?:<!-- -->)?×\s*Gs\.\s*(?:<!-- -->)?([\d.]+)</option>')


def parsear_producto(html: str, tienda: str, url: str) -> Oferta | None:
    m = _CONTADO_RE.search(html)
    t = _TITLE_RE.search(html)
    if not m or not t:
        return None
    contado = a_entero(m.group(1))
    lista = a_entero(m.group(2)) if m.group(2) else None
    planes = []
    s = _SELECT_RE.search(html)
    if s:
        planes = sorted({int(n): PlanCuotas(int(n), a_entero(v), "propia") for n, v in _OPT_RE.findall(s.group(1))}.values(),
                        key=lambda p: p.n_cuotas)
    img = _IMG_RE.search(html)
    return Oferta(
        tienda=tienda,
        sku_tienda=urlsplit(url).path.rsplit("/", 1)[-1],
        titulo=htmlmod.unescape(t.group(1)).strip(),
        url=url,
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        en_stock="NO DISPONIBLE" not in html[: m.start() + 4000],
        imagen=img.group(1) if img else None,
        planes=planes,
    )


def _slug(u: str) -> str:
    path = urlsplit(u).path
    return path.split("/producto/", 1)[1] if "/producto/" in path else ""


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    urls = filtrar_por_categoria(locs(cliente.get(base + "/sitemap.xml")), categorias, _slug)
    for u in urls[:limite]:
        try:
            o = parsear_producto(cliente.get(u), tienda, u)
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o
