"""Recolector para Essenziale (www.essenziale.com.py). Agregada el 29/12/2026.

No tiene robots.txt (404): todo permitido. Cada listado de /catalogo/ trae todos sus productos en una página, con contado y el
plan de cuotas más largo del crédito propio (18). Los demás planes están en la ficha: no se abren. Sin stock ni código.
"""
from __future__ import annotations

import html
import re
from typing import Iterator

from ..models import Oferta, PlanCuotas
from .base import a_entero

LISTADOS = ["celulares", "televisores", "smart-tv", "heladeras", "frigobares", "freezers", "lavarropas", "aires-acondicionados", "ventiladores",
            "climatizacion", "cocina", "anafes", "campanas", "hornos", "microondas", "aspiradoras", "cafeteras", "freidoras", "hervidoras",
            "licuadoras", "mixers", "planchas", "sandwicheras", "otros-peq-electro", "pequenos-electrodomesticos", "parlantes", "auriculares",
            "tv-audio", "muebles-dormitorio", "muebles-living", "muebles-sillas", "hogar-muebles", "motos-movilidad"]


def tarjeta_a_oferta(a: str, tienda: str, base: str) -> Oferta | None:
    d = {k: html.unescape(v).strip() for k, v in re.findall(r'data-(product-name|product-url|default-installments|default-amount|cash-price)="([^"]*)"', a)}
    contado = a_entero(d.get("cash-price"))
    if not contado or not d.get("product-name") or not d.get("product-url"):
        return None
    marca = re.search(r'product-card__brand">(.*?)<', a, re.S)
    img = re.search(r'<img src="([^"]+)"', a)
    img = html.unescape(img.group(1)) if img else None
    n, monto = a_entero(d.get("default-installments")), a_entero(d.get("default-amount"))
    return Oferta(
        tienda=tienda,
        sku_tienda=d["product-url"].rsplit("/", 1)[1],
        titulo=re.sub(r"\s+", " ", d["product-name"]),
        url=base + d["product-url"],
        precio_contado=contado,
        marca=html.unescape(marca.group(1)).strip() or None if marca else None,
        imagen=base + img if img and img.startswith("/") else img,
        planes=[PlanCuotas(n, monto, "propia")] if n and n > 1 and monto else [],
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    vistos, n = set(), 0
    for ruta in LISTADOS:
        try:
            h = cliente.get(f"{base}/catalogo/{ruta}")
        except Exception as e:
            print(f"  [{tienda}] error en {ruta}: {e}")
            continue
        for a in re.findall(r'<article class="product-card\b.*?</article>', h, re.S):
            o = tarjeta_a_oferta(a, tienda, base)
            if not o or o.sku_tienda in vistos:
                continue
            vistos.add(o.sku_tienda)
            o.categoria_tienda = detectar_categoria(o.titulo, None)
            if o.categoria_tienda not in categorias:
                continue
            yield o
            n += 1
            if limite and n >= limite:
                return
