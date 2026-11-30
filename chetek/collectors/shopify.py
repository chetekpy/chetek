"""Recolector para tiendas Shopify (Inverfin).

- Productos y contado: /collections/<handle>/products.json (JSON público).
- Cuotas: el HTML de la colección trae, por variante, un <select id="card__installments-<product_id>">
  con opciones value="18x19900000" (18 cuotas de Gs. 199.000,00).

Nota: a veces Cloudflare responde con un desafío anti-bot. No se intenta evadirlo:
se reporta como bloqueado y se reintenta en la próxima corrida (o desde otra conexión).
"""
from __future__ import annotations

import re
from typing import Iterator

from ..models import Oferta, PlanCuotas
from .base import a_entero

COLECCIONES = {"celulares": ["smartphones-1"], "televisores": ["televisores"], "heladeras": ["heladeras"],
               "lavarropas": ["lavarropas"], "motos": ["motos"], "sommiers": ["sommier"],
               "muebles": ["muebles"]}

_SELECT_RE = re.compile(r'id="card__installments-(\d+)"[^>]*>(.*?)</select>', re.S)
_OPT_RE = re.compile(r'value="(\d+)x(\d+)"')


def cuotas_desde_html(html: str) -> dict[str, list[PlanCuotas]]:
    out: dict[str, list[PlanCuotas]] = {}
    for vid, cuerpo in _SELECT_RE.findall(html):
        planes = {int(n): PlanCuotas(int(n), int(m) // 100, "propia") for n, m in _OPT_RE.findall(cuerpo)}
        if planes:
            out[vid] = sorted(planes.values(), key=lambda p: p.n_cuotas)
    return out


def producto_a_oferta(p: dict, tienda: str, base: str, categoria: str | None = None) -> Oferta | None:
    v = (p.get("variants") or [{}])[0]
    precio = a_entero(float(v["price"])) if v.get("price") else None
    if not precio:
        return None
    lista = a_entero(float(v["compare_at_price"])) if v.get("compare_at_price") else None
    tags = p.get("tags") or []
    return Oferta(
        tienda=tienda,
        sku_tienda=str(v.get("sku") or v.get("id") or p.get("id")),
        titulo=p.get("title", "").strip(),
        url=f"{base}/products/{p.get('handle')}",
        precio_contado=precio,
        precio_lista=lista if lista and lista > precio else None,
        marca=p.get("vendor"),
        categoria_tienda=categoria or p.get("product_type") or (tags[2] if len(tags) > 2 else None),
        en_stock=v.get("available"),
        imagen=((p.get("images") or [{}])[0]).get("src"),
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    n = 0
    for cat in categorias:
        for handle in COLECCIONES.get(cat, []):
            # 1) cuotas por variante, desde el HTML paginado de la colección
            cuotas: dict[str, list[PlanCuotas]] = {}
            page = 1
            while True:
                nuevas = cuotas_desde_html(cliente.get(f"{base}/collections/{handle}?page={page}"))
                if not nuevas or all(k in cuotas for k in nuevas):
                    break
                cuotas.update(nuevas)
                page += 1
                if limite and len(cuotas) >= limite:
                    break
            # 2) productos y contado, desde el JSON de la colección
            page = 1
            while True:
                prods = cliente.get_json(f"{base}/collections/{handle}/products.json?limit=250&page={page}")["products"]
                if not prods:
                    break
                for p in prods:
                    o = producto_a_oferta(p, tienda, base, cat)
                    if not o:
                        continue
                    v0 = (p.get("variants") or [{}])[0]
                    o.planes = cuotas.get(str(p.get("id"))) or cuotas.get(str(v0.get("id"))) or []
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
                page += 1
