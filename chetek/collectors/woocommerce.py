"""Recolector para tiendas WordPress + WooCommerce (Wilmar Center).

Usa la API pública de la propia tienda (Store API): /wp-json/wc/store/v1/products?category=ID
(hasta 100 productos por página; total de páginas en la cabecera X-WP-TotalPages, acá se sigue
pidiendo mientras la página venga llena).

Wilmar Center (29/11/2026):
- robots.txt solo prohíbe /wp-admin/, carpetas internas de WooCommerce y los enlaces "?add-to-cart=".
- Precio: se usa `prices.price`, que es el que muestra la ficha. `sale_price` a veces trae un valor
  más bajo que la ficha NO muestra (oferta programada), por eso no se usa.
- No publica cuotas en la web (la compra es por pedido de WhatsApp): solo precio contado.
- No vende motos ni sommiers, y los celulares están ocultos en la tienda online.
"""
from __future__ import annotations

import html as htmlmod
import re
from typing import Iterator

from ..models import Oferta
from .base import SLUG_CATEGORIAS, a_entero

# Categorías de WooCommerce por categoría de Chetek, por tienda. Revisadas el 29/11/2026.
CATEGORIAS_WOO = {
    "wilmar": {
        "celulares": [18, 566],
        "televisores": [24, 572],
        "heladeras": [57],
        "congeladores": [64],  # 16/12/2026
        "cocinas": [62, 360, 361, 56, 371],  # cocinas, anafes, campanas, hornos y microondas, lavavajillas (18/12/2026)
        # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
        "pequenos": [369, 372, 413] + [51, 53, 77, 298, 354, 355, 356, 646],  # 18/12/2026
        "lavarropas": [54],
        "aires": [204] + [205],
        "audio": [52, 653, 344, 570],  # parlantes y minicomponentes, auriculares, barras, portátiles (08/12/2026)
        "muebles": [22],  # Muebles (living, comedor, dormitorio, cocina), 30/11/2026
    },
}

POR_PAGINA = 100


def _texto(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def producto_a_oferta(p: dict, tienda: str, categoria: str | None = None) -> Oferta | None:
    pr = p.get("prices") or {}
    precio = a_entero(pr.get("price"))
    if not precio:
        return None
    decimales = int(pr.get("currency_minor_unit") or 0)
    if decimales:  # guaraníes no usan decimales, pero por las dudas
        precio //= 10 ** decimales
    regular = a_entero(pr.get("regular_price")) or 0
    if decimales:
        regular //= 10 ** decimales
    marcas = p.get("brands") or []
    imgs = p.get("images") or []
    cats = p.get("categories") or []
    return Oferta(
        tienda=tienda,
        sku_tienda=str(p.get("sku") or p.get("id")),
        titulo=_texto(p.get("name", "")),
        url=p.get("permalink") or "",
        precio_contado=precio,
        precio_lista=regular if regular > precio else None,
        marca=marcas[0].get("name") if marcas else None,
        categoria_tienda=categoria or (cats[0].get("name") if cats else None),
        en_stock=bool(p.get("is_in_stock")),
        imagen=imgs[0].get("src") if imgs else None,
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    ids = CATEGORIAS_WOO.get(tienda, {})
    vistos, n = set(), 0
    for cat in categorias:
        for cid in ids.get(cat, []):
            pagina = 1
            while pagina <= 50:
                url = f"{base}/wp-json/wc/store/v1/products?category={cid}&per_page={POR_PAGINA}&page={pagina}"
                try:
                    lote = cliente.get_json(url)
                except Exception as e:
                    print(f"  [{tienda}] error en {url}: {e}")
                    break
                if not isinstance(lote, list):
                    break
                for p in lote:
                    if p.get("id") in vistos:
                        continue
                    vistos.add(p.get("id"))
                    # las categorías mezclan congeladores, soportes, etc.: filtrar por el nombre del producto
                    if not SLUG_CATEGORIAS[cat].match(p.get("slug") or ""):
                        continue
                    o = producto_a_oferta(p, tienda, cat)
                    if o:
                        yield o
                        n += 1
                        if limite and n >= limite:
                            return
                if len(lote) < POR_PAGINA:
                    break
                pagina += 1
