"""Recolector para Central Shop (centralshop.com.py, sitio propio). Agregada el 10/12/2026.

Vende con crédito propio ("Crédito CS", hasta 18 cuotas con cédula). El sitemap lista los productos
(`/products/<código>-<nombre>`) y cada ficha trae los datos en JSON-LD (nombre, marca, precio, stock) y la lista
completa de planes ("18 cuotas de Gs. 210.000"). robots.txt no permite /api/ ni las búsquedas (?q=): no se usan.
"""
from __future__ import annotations

import html
import json
import re
from typing import Iterator

from ..http import BloqueadoError, TopePedidosError
from ..models import Oferta, PlanCuotas
from .base import SLUG_CATEGORIAS, a_entero, locs

# "moto-ninja-a-bateria" es un juguete: Central Shop no vende motos.
SIN_CATEGORIA = {"motos"}


# Cartel al lado de la marca, justo antes del nombre del producto
_ULTIMAS_RE = re.compile(r">\s*Últimas unidades\s*(</span>\s*)+<h1\b", re.I)


def _producto_ld(pagina: str) -> dict | None:
    for bloque in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", pagina, re.S):
        try:
            d = json.loads(bloque)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("@type") == "Product":
            return d
    return None


def parsear_producto(pagina: str, tienda: str, url: str, categoria: str | None = None) -> Oferta | None:
    d = _producto_ld(pagina)
    of = (d or {}).get("offers") or {}
    contado = a_entero(of.get("price"))
    if not d or not contado or of.get("priceCurrency") != "PYG":
        return None
    sin_codigo = re.sub(r"<(script|style)\b.*?</\1>", " ", pagina, flags=re.S)
    texto = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<!--.*?-->", "", sin_codigo))))
    planes = {int(n): PlanCuotas(int(n), a_entero(m), "propia")
              for n, m in re.findall(r"\b(\d{1,2}) cuotas de Gs\. ?([\d.]+)", texto) if int(n) > 1}
    antes = re.search(r"\bAntes Gs\. ?([\d.]+)", texto)
    lista = a_entero(antes.group(1)) if antes else None
    ean = re.search(r"Código de barra (\d{12,14})\b", texto)
    marca, img = d.get("brand"), d.get("image")
    return Oferta(
        tienda=tienda,
        sku_tienda=str(d.get("sku") or url),
        titulo=re.sub(r"\s+", " ", html.unescape(d.get("name") or "")).strip(),
        url=url,
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        marca=(marca.get("name") if isinstance(marca, dict) else marca) or None,
        categoria_tienda=categoria,
        ean=ean.group(1) if ean else None,
        en_stock=str(of.get("availability", "")).endswith("InStock") if of.get("availability") else None,
        imagen=(img[0] if isinstance(img, list) and img else img) or None,
        planes=sorted(planes.values(), key=lambda p: p.n_cuotas),
        aviso="ultimas" if _ULTIMAS_RE.search(pagina) else None,
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    urls = [(m.group(1), u) for u in locs(cliente.get(f"{base}/sitemap.xml")) if (m := re.search(r"/products/\d+-([^/?]+)$", u))]
    if not urls:
        print(f"  [{tienda}] el sitemap no trae productos")
    vistos, n = set(), 0
    for cat in categorias:
        if cat in SIN_CATEGORIA:
            continue
        for slug, url in urls:
            if url in vistos or not SLUG_CATEGORIAS[cat].search(slug):
                continue
            vistos.add(url)
            try:
                o = parsear_producto(cliente.get(url), tienda, url, cat)
            except (BloqueadoError, TopePedidosError):
                raise
            except Exception as e:
                print(f"  [{tienda}] error en {url}: {e}")
                continue
            if o and o.en_stock is not False:  # un agotado no tiene que salir como el más barato
                yield o
                n += 1
                if limite and n >= limite:
                    return
