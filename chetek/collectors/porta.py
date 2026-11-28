"""Recolector para tiendas hechas por Porta Agencia Web
(Alex, Electroban, Olier, Sueñolar, Koala).

Fuente: sitemap.xml (o recorrido de /categoria/) -> página /producto/ID/slug,
que incluye el componente <ficha-producto :skus="[...]"> con un JSON que trae
precio, precio de lista, stock, código de barras y la lista completa de cuotas.
"""
from __future__ import annotations

import html as htmlmod
import json
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import filtrar_por_categoria, locs

_FICHA_RE = re.compile(r"<ficha-producto\s(.*?)>", re.S)
_ATTR_RE = re.compile(r'([:\w-]+)="([^"]*)"')


def parsear_producto(html: str, tienda: str, url: str) -> Oferta | None:
    m = _FICHA_RE.search(html)
    if not m:
        return None
    attrs = {k.lstrip(":"): htmlmod.unescape(v) for k, v in _ATTR_RE.findall(m.group(1))}
    if "skus" not in attrs:
        return None
    skus = json.loads(attrs["skus"])
    s = skus[0] if isinstance(skus, list) else skus
    contado = s.get("getPrecio") or s.get("precio_oferta") or s.get("precio_retail")
    if not contado:
        return None
    lista = s.get("precio_lista") or s.get("getPrecioAnterior") or None
    planes = [PlanCuotas(int(c["cuota"]), int(c["monto_cuota"]), "propia")
              for c in s.get("cuotas") or [] if c.get("monto_cuota")]
    cat = s.get("categoria") or {}
    return Oferta(
        tienda=tienda,
        sku_tienda=str(s.get("codigo_articulo") or s.get("id")),
        titulo=s.get("nombre", "").strip(),
        url=url,
        precio_contado=int(contado),
        precio_lista=int(lista) if lista and int(lista) > int(contado) else None,
        marca=attrs.get("marca-nombre"),
        categoria_tienda=attrs.get("categoria-nombre") or cat.get("nombre"),
        ean=s.get("codigo_barras") or None,
        en_stock=(s.get("existencia") or 0) > 0,
        imagen=(s.get("imagenes_secundarias") or [None])[0],
        planes=sorted(planes, key=lambda p: p.n_cuotas),
    )


def _slug(u: str) -> str:
    m = re.search(r"/producto/\d+/(.+)$", urlsplit(u).path)
    return m.group(1) if m else ""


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
