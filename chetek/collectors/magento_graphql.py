"""Recolector para tiendas Magento 2 con GraphQL público (Nissei).

Nissei no tiene financiación propia: las cuotas son con tarjetas de bancos
(hasta 12 o 18 cuotas según el banco), así que se guarda solo el contado y una nota.
"""
from __future__ import annotations

from typing import Iterator

from ..models import Oferta
from .base import a_entero

QUERY = """
query($cat: String!, $page: Int!) {
  products(filter: {category_id: {eq: $cat}}, pageSize: 100, currentPage: $page) {
    total_count
    page_info { total_pages }
    items {
      sku name url_key stock_status
      small_image { url }
      price_range { minimum_price { regular_price { value } final_price { value } } }
    }
  }
}"""

# category_id de Nissei por categoría de Chetek
CATEGORIAS_NISSEI = {"celulares": "287", "televisores": "258", "heladeras": "1064", "lavarropas": "1173"}


def item_a_oferta(it: dict, tienda: str, base: str, cat: str) -> Oferta | None:
    pr = it["price_range"]["minimum_price"]
    final, regular = a_entero(pr["final_price"]["value"]), a_entero(pr["regular_price"]["value"])
    if not final:
        return None
    return Oferta(
        tienda=tienda,
        sku_tienda=str(it["sku"]),
        titulo=it["name"].strip(),
        url=f"{base}/{it['url_key']}",
        precio_contado=final,
        precio_lista=regular if regular and regular > final else None,
        categoria_tienda=cat,
        en_stock=it.get("stock_status") == "IN_STOCK",
        imagen=(it.get("small_image") or {}).get("url"),
        nota_cuotas="Cuotas con tarjeta bancaria (no financiación propia)",
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    n = 0
    for cat in categorias:
        if cat not in CATEGORIAS_NISSEI:
            continue
        cid, page, total = CATEGORIAS_NISSEI[cat], 1, 1
        while page <= total:
            d = cliente.post_json(base + "/graphql", {"query": QUERY, "variables": {"cat": cid, "page": page}})
            prods = d["data"]["products"]
            total = prods["page_info"]["total_pages"]
            for it in prods["items"]:
                o = item_a_oferta(it, tienda, base, cat)
                if o:
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
            page += 1
