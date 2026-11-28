"""Recolector para Chacomer (Magento con GraphQL cerrado).

Fuente: 5 sitemaps en /media/sitemap-chacomer/ -> página .html del producto, con:
- precio final y "precio habitual" en data-price-amount,
- código de modelo en data-product-sku (ej. DC44) y marca en meta product:brand,
- planes de cuotas propios en <select class="installments">.
"""
from __future__ import annotations

import html as htmlmod
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import a_entero, filtrar_por_categoria, locs

_FINAL_RE = re.compile(r'data-price-amount="(\d+)"\s+data-price-type="finalPrice"')
_OLD_RE = re.compile(r'data-price-amount="(\d+)"\s+data-price-type="oldPrice"')
_SKU_RE = re.compile(r'data-product-sku="([^"]+)"')
_BRAND_RE = re.compile(r'<meta property="product:brand" content="([^"]*)"')
_TITLE_RE = re.compile(r'<meta property="og:title" content="([^"]*)"')
_NAME_RE = re.compile(r'"pageName":"([^"]+)"')
_CAT_RE = re.compile(r'"item_category":"([^"]*)"')
_STOCK_RE = re.compile(r'"item_stock_status":"([^"]*)"')
_IMG_RE = re.compile(r'<meta property="og:image" content="([^"]*)"')
_INST_RE = re.compile(r'<select class="installments">(.*?)</select>', re.S)
_OPT_RE = re.compile(r'>\s*(\d+)\s*x\s*PYG\s*([\d.]+)\s*<')
SITEMAPS = [f"/media/sitemap-chacomer/sitemap-1-{i}.xml" for i in range(1, 6)]


def parsear_producto(html: str, tienda: str, url: str) -> Oferta | None:
    f = _FINAL_RE.search(html)
    if not f:
        return None
    contado = int(f.group(1))
    old = _OLD_RE.search(html)
    lista = int(old.group(1)) if old else None
    planes = []
    inst = _INST_RE.search(html)
    if inst:
        planes = sorted({int(n): PlanCuotas(int(n), a_entero(m), "propia") for n, m in _OPT_RE.findall(inst.group(1))}.values(),
                        key=lambda p: p.n_cuotas)
    nombre = _NAME_RE.search(html) or _TITLE_RE.search(html)
    sku = _SKU_RE.search(html)
    marca = _BRAND_RE.search(html)
    titulo = htmlmod.unescape(nombre.group(1)).encode().decode("unicode_escape", "ignore") if nombre else ""
    try:
        titulo = titulo.encode("latin-1").decode("utf-8")
    except UnicodeError:
        pass
    modelo = htmlmod.unescape(sku.group(1)) if sku else None
    if modelo and modelo.lower() not in titulo.lower():
        titulo = f"{titulo} {modelo}"  # el código de modelo ayuda al matching
    stock = _STOCK_RE.search(html)
    img = _IMG_RE.search(html)
    cat = _CAT_RE.search(html)
    return Oferta(
        tienda=tienda,
        sku_tienda=modelo or urlsplit(url).path,
        titulo=titulo.strip(),
        url=url,
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        marca=htmlmod.unescape(marca.group(1)) if marca else None,
        categoria_tienda=cat.group(1) if cat else None,
        en_stock=(stock.group(1) == "In stock") if stock else None,
        imagen=img.group(1) if img else None,
        planes=planes,
    )


def _slug(u: str) -> str:
    path = urlsplit(u).path.strip("/")
    return path[:-5] if path.endswith(".html") and "/" not in path else ""


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    urls: list[str] = []
    for sm in SITEMAPS:
        try:
            urls += locs(cliente.get(base + sm))
        except Exception as e:
            print(f"  [{tienda}] sitemap {sm}: {e}")
    for u in filtrar_por_categoria(urls, categorias, _slug)[:limite]:
        try:
            o = parsear_producto(cliente.get(u), tienda, u)
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o
