"""Recolector de la tienda de Claro (tienda.claro.com.py). Agregada el 29/12/2026.

Cuatro listados cortos (celulares, parlantes, auriculares). En los celulares la memoria está solo en la ficha, así que se abre
cada una (~27). robots.txt permite listados y fichas. Es el precio del equipo; no publica cuotas.
"""
from __future__ import annotations

import html
import re
from typing import Iterator

from ..models import Oferta
from .base import a_entero
from .shopify import titulo_shopify

LISTADOS = {"celulares": "celulares", "parlantes": "audio", "auriculares": "audio"}


def listado(h: str) -> list[dict]:
    r = []
    for c in h.split('data-test="card-container"')[1:]:
        d = {k: html.unescape(v) for k, v in re.findall(r'data-product-([\w-]+)="([^"]*)"', c[:900])}
        ruta, img = re.search(r'href="(/pdp/[^"?]+)', c), re.search(r'<img[^>]*_imagen"[^>]*src="([^"]+)"', c)
        if ruta and d.get("name") and d.get("price"):
            r.append({**d, "ruta": ruta.group(1), "imagen": img.group(1) if img else None})
    return r


def memoria(ficha: str) -> str | None:
    """La memoria de la ficha, solo si es una (con dos no se sabe de cuál es el precio)."""
    t = re.sub(r"\s+", " ", re.sub(r"<style.*?</style>|<[^>]+>", " ", ficha, flags=re.S))
    m = re.search(r"Memoria\s*:(.{0,60}?)C[oó]digo", t)
    hay = {x.replace(" ", "").upper() for x in re.findall(r"\d+ ?[GT]B", m.group(1), re.I)} if m else set()
    return hay.pop() if len(hay) == 1 else None


def precios_contradictorios(ficha: str) -> bool:
    """El mismo celular con precios muy distintos según el color (G06 verde 525.600, negro 1.332.000, 29/12/2026)."""
    hay = [float(x) for x in re.findall(r'"offer_price":\{"amount":([\d.]+)', ficha)]
    return bool(hay) and max(hay) > 1.3 * min(hay)


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    vistos, n = set(), 0
    for lista, cat in LISTADOS.items():
        if cat not in categorias:
            continue
        try:
            prods = listado(cliente.get(f"{base}/plp/{lista}"))
        except Exception as e:
            print(f"  [{tienda}] error en {lista}: {e}")
            continue
        for p in prods:
            if p["id"] in vistos:
                continue
            vistos.add(p["id"])
            titulo, aviso = p["name"], None
            if cat == "celulares":
                try:
                    ficha = cliente.get(base + p["ruta"])
                    gb, aviso = memoria(ficha), "confirmar" if precios_contradictorios(ficha) else None
                except Exception as e:
                    print(f"  [{tienda}] error en {p['ruta']}: {e}")
                    continue
                if not gb:  # sin memoria no se puede comparar
                    continue
                titulo = titulo_shopify(re.sub(r"\s+\d+ ?GB$", "", titulo) + " " + gb, "celulares")
            elif lista == "auriculares" and not re.match(r"auricular", titulo, re.I):
                titulo = "Auricular " + re.sub(r"\bAur[io]?( In| On)?\b", "", titulo)
            elif lista == "parlantes":
                titulo = "Parlante " + re.sub(r"\b(Par|Parlante|Bt)\b", "", titulo)
            yield Oferta(tienda=tienda, sku_tienda=p["id"], titulo=re.sub(r"\s+", " ", titulo).strip(), url=base + p["ruta"],
                         precio_contado=a_entero(round(float(p["price"]))), marca=p.get("brand"), imagen=p["imagen"], categoria_tienda=cat, aviso=aviso)
            n += 1
            if limite and n >= limite:
                return
