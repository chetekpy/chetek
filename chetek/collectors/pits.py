"""Recolector para Pits (pits.com.py, Lambaré; sitio Next.js propio). Agregada el 10/12/2026.

Vende con crédito propio (2 a 16 cuotas) y muestra la cuota en cada tarjeta. La grilla de cada categoría se
carga en tandas de 48 desde una API pública que usa la misma página (robots.txt permite todo a `*`):
  /api/tienda/grilla?tipo=categoria&slug=<categoria>&desde=<0, 48, 96...>  ->  {"productos": [...], "total": N}
Cada producto trae nombre, marca, foto, precioLista, precioFinal (contado), disponible y cuotaDesde (el plan
más largo, que es el de cuota más baja). La lista completa de planes (`opciones`) viene solo en la página.
"""
from __future__ import annotations

import re
from typing import Iterator
from urllib.parse import urlencode

from ..models import Oferta, PlanCuotas
from .base import a_entero

TANDA = 48
# Categorías de Chetek -> categorías de Pits (slugs de /categoria/<slug>).
CATEGORIAS = {
    "celulares": ["celulares"],
    "televisores": ["smart-tv", "televisores"],
    "heladeras": ["heladeras"],
    "congeladores": ["freezers-y-congeladores"],  # 16/12/2026
    "cocinas": ["cocinas", "anafes", "hornos-electricos", "microondas", "campanas-y-purificadores", "lavavajillas"],  # 18/12/2026
    # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
    "pequenos": ["hogar-y-aire-libre"] + ["pequenos-electrodomesticos"],  # 18/12/2026
    "lavarropas": ["lavarropas", "lavasecarropas"],
    "aires": ["climatizacion", "aires-acondicionados"],
    "sommiers": ["sommiers-bases-y-juegos"],
    "muebles": ["muebles"],
    "audio": ["parlantes", "barras-de-sonido", "auriculares", "audio"],
}


def _planes(p: dict) -> list[PlanCuotas]:
    planes = {}
    for c in (p.get("opciones") or []) + ([p["cuotaDesde"]] if p.get("cuotaDesde") else []):
        n, monto = a_entero(c.get("nroCuotas")), a_entero(c.get("montoCuota"))
        if n and monto and n > 1:
            planes[n] = PlanCuotas(n, monto, "propia")
    return sorted(planes.values(), key=lambda x: x.n_cuotas)


def producto_a_oferta(p: dict, tienda: str, base: str, categoria: str | None = None) -> Oferta | None:
    contado = a_entero(p.get("precioFinal")) or a_entero(p.get("precioLista"))
    if not contado or not p.get("slug"):
        return None
    lista = a_entero(p.get("precioLista")) or 0
    img = p.get("imagen")
    return Oferta(
        tienda=tienda,
        sku_tienda=str(p.get("id") or p["slug"]),
        titulo=re.sub(r"\s+", " ", p.get("nombre") or "").strip(),
        url=f"{base}/producto/{p['slug']}",
        precio_contado=contado,
        precio_lista=lista if lista > contado else None,
        marca=(p.get("marca") or None),
        categoria_tienda=categoria or p.get("categoria"),
        # Casi todo figura "disponible": false con estado "pedido" (entrega en 7 días, 10/12/2026): se puede
        # comprar igual, así que cuenta como en stock. Otro estado sin "disponible" = agotado.
        en_stock=None if "disponible" not in p else bool(p.get("disponible")) or p.get("estado") == "pedido",
        imagen=(base + img) if isinstance(img, str) and img.startswith("/") else img,
        planes=_planes(p),
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    vistos, n = set(), 0
    for cat in categorias:
        for slug in CATEGORIAS.get(cat, []):
            desde, total = 0, 1
            while desde < total:
                try:
                    d = cliente.get_json(f"{base}/api/tienda/grilla?" + urlencode({"tipo": "categoria", "slug": slug, "desde": desde}))
                except Exception as e:
                    print(f"  [{tienda}] error en {slug} desde {desde}: {e}")
                    break
                prods = d.get("productos") or []
                total = a_entero(d.get("total")) or 0
                if not prods:
                    break
                for p in prods:
                    if p.get("id") in vistos:
                        continue
                    vistos.add(p.get("id"))
                    o = producto_a_oferta(p, tienda, base, p.get("categoria"))
                    if o:
                        yield o
                        n += 1
                        if limite and n >= limite:
                            return
                desde += len(prods)
