"""Recolector para tiendas Magento 2 con GraphQL público (Nissei).

Nissei no tiene financiación propia: las cuotas son con tarjetas de bancos y sin
intereses ("Hasta 18 cuotas sin intereses" con unos bancos, "Hasta 12" con otros).
Ese bloque es igual en todas las fichas y la cuota la calcula la página con
precio / cantidad de cuotas, redondeado (solo si hay stock). Por eso se lee el bloque
una sola vez por corrida (una ficha) y se aplica a todos los productos en stock.
"""
from __future__ import annotations

import html
import re
from typing import Iterator

from ..models import Oferta, PlanCuotas
from .base import a_entero

QUERY = """
query($cat: [String], $page: Int!) {
  products(filter: {category_id: {in: $cat}}, pageSize: 100, currentPage: $page) {
    total_count
    page_info { total_pages }
    items {
      __typename sku name url_key stock_status
      small_image { url }
      price_range { minimum_price { regular_price { value } final_price { value } } }
      ... on ConfigurableProduct {
        variants { product { sku name url_key stock_status small_image { url }
          price_range { minimum_price { regular_price { value } final_price { value } } } } }
      }
    }
  }
}"""

# category_id de Nissei por categoría de Chetek
CATEGORIAS_NISSEI = {"celulares": "287", "televisores": "258", "heladeras": "1064", "congeladores": "1070", "lavarropas": "1173", "aires": ["1504", "920"],
                    # cocinas, hornos, microondas, anafes, campanas, lavavajillas (18/12/2026)
                    "cocinas": ["722", "720", "708", "719", "938", "921"],
                    # cafeteras, licuadoras y mixers, batidoras, sandwicheras, jarras, otros procesadores, air fryer (18/12/2026)
                    # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
                    "pequenos": ["926", "1176"] + ["707", "602", "709", "922", "711", "1511", "966"]
                    + ["606"],  # aspiradoras robot (25/12/2026: Nissei las sacó de las otras categorías)
                    "muebles": "182",  # sillas gamer (Nissei no vende otros muebles)
                    "audio": ["146", "155", "150",  # auriculares, speakers, micro/minisystems (08/12/2026)
                              "247", "1552"]}  # auriculares gamer y parlantes Alexa (25/12/2026)


def promo_bancaria(pagina: str) -> list[tuple[int, list[str]]]:
    """Lee de una ficha de Nissei las promos de cuotas con tarjeta: [(18, ["Basa", ...]), (12, [...])]."""
    i = pagina.find('class="info-bancos"')
    if i < 0:
        return []
    fin = pagina.find('class="envios"', i)
    bloque = pagina[i:fin if fin > 0 else i + 20000]
    promos: dict[int, list[str]] = {}
    # Cada grupo: <h3>Hasta <span>N</span> cuotas</h3> (o data-installments="N") y los logos de los bancos.
    partes = re.split(r'(?=<div[^>]*class="bancos-adheridos)', bloque)
    for parte in partes:
        m = re.search(r'data-installments="(\d+)"', parte) or re.search(r"Hasta\s*<span[^>]*>\s*(\d+)\s*</span>\s*cuotas", parte)
        if not m:
            continue
        n = int(m.group(1))
        if not 2 <= n <= 60:
            continue
        bancos = []
        for alt in re.findall(r'<img[^>]*\balt="([^"]*)"', parte):
            b = re.sub(r"^\s*banco\s+|\s*\d+\s*cuotas\s*$", "", html.unescape(alt), flags=re.I).strip()
            if b and b not in bancos:
                bancos.append(b)
        promos.setdefault(n, [])
        promos[n] += [b for b in bancos if b not in promos[n]]
    return sorted(promos.items(), reverse=True)


def planes_tarjeta(precio: int, promos: list[tuple[int, list[str]]]) -> list[PlanCuotas]:
    # Igual que la página de Nissei: Math.round(precio / cuotas).
    return [PlanCuotas(n, int(precio / n + 0.5), "tarjeta") for n, _ in promos]


def nota_promos(promos: list[tuple[int, list[str]]]) -> str:
    if not promos:
        return "Cuotas con tarjeta bancaria (no financiación propia)"
    return "Sin intereses con tarjeta: " + "; ".join(
        f"{n} cuotas" + (f" ({', '.join(b)})" if b else "") for n, b in promos)


def item_a_oferta(it: dict, tienda: str, base: str, cat: str,
                  promos: list[tuple[int, list[str]]] | None = None) -> Oferta | None:
    pr = it["price_range"]["minimum_price"]
    final, regular = a_entero(pr["final_price"]["value"]), a_entero(pr["regular_price"]["value"])
    if not final:
        return None
    en_stock = it.get("stock_status") == "IN_STOCK"
    promos = promos or []
    return Oferta(
        tienda=tienda,
        sku_tienda=str(it["sku"]),
        titulo=html.unescape(it["name"]).strip(),  # Nissei manda "32&quot;" en vez de 32"
        url=f"{base}/{it['url_key']}",
        precio_contado=final,
        precio_lista=regular if regular and regular > final else None,
        categoria_tienda=cat,
        en_stock=en_stock,
        imagen=(it.get("small_image") or {}).get("url"),
        # Sin stock la página de Nissei oculta las cuotas.
        planes=planes_tarjeta(final, promos) if en_stock else [],
        nota_cuotas=nota_promos(promos),
    )


def _leer_promos(cliente, base: str, it: dict) -> list[tuple[int, list[str]]]:
    try:
        promos = promo_bancaria(cliente.get(f"{base}/{it['url_key']}"))
    except Exception as e:  # sin la ficha seguimos solo con el contado
        print(f"  nissei: no se pudo leer la promo de cuotas ({e})")
        return []
    if not promos:
        print("  nissei: la ficha no tiene el bloque de cuotas con tarjeta; se guarda solo el contado")
    return promos


def versiones_sueltas(versiones: list[dict], vistos: set[str]) -> list[dict]:
    """Versiones de fichas madre que no vinieron sueltas en el listado (sin repetir)."""
    out = []
    for v in versiones:
        sku = str(v.get("sku"))
        if v.get("url_key") and sku not in vistos:
            vistos.add(sku)
            out.append(v)
    return out


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    n = 0
    promos: list[tuple[int, list[str]]] | None = None
    for cat in categorias:
        if cat not in CATEGORIAS_NISSEI:
            continue
        cid, page, total = CATEGORIAS_NISSEI[cat], 1, 1
        vistos: set[str] = set()
        versiones: list[dict] = []
        while page <= total:
            d = cliente.post_json(base + "/graphql", {"query": QUERY, "variables": {"cat": cid if isinstance(cid, list) else [cid], "page": page}})
            prods = d["data"]["products"]
            total = prods["page_info"]["total_pages"]
            for it in prods["items"]:
                if it.get("__typename") == "ConfigurableProduct":
                    # Ficha madre ("Xiaomi Poco C71 Dual"): sin memoria en el nombre y con el precio de la versión más
                    # barata. Casi todas sus versiones ("... 128 GB - Negro") ya vienen sueltas en el listado;
                    # las que no, se agregan al final de la categoría.
                    versiones += [v["product"] for v in it.get("variants") or [] if v.get("product")]
                    continue
                vistos.add(str(it["sku"]))
                if promos is None and it.get("stock_status") == "IN_STOCK" and it.get("url_key"):
                    promos = _leer_promos(cliente, base, it)
                o = item_a_oferta(it, tienda, base, cat, promos)
                if o:
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
            page += 1
        for v in versiones_sueltas(versiones, vistos):
            o = item_a_oferta(v, tienda, base, cat, promos)
            if o:
                yield o
                n += 1
                if limite and n >= limite:
                    return
