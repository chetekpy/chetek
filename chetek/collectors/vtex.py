"""Recolector para tiendas VTEX (Unicentro). Agregada el 29/12/2026.

API pública de catálogo de la propia tienda (de a 50 productos), por categoría. robots.txt no la prohíbe (sí /busca, /checkout,
/account...). Solo contado: las cuotas que trae la API son las genéricas de cada tarjeta, no una oferta de la tienda.
Los nombres pocas veces traen el modelo ("Heladera Midea 400l 2p"): se comparan solo los que sí.
"""
from __future__ import annotations

import re
from typing import Iterator

from ..models import Oferta
from .base import a_entero

CATEGORIAS = {"unicentro": ["90/147", "90/148", "90/149", "90/150", "90/151/505", "90/151/506", "90/151/508", "90/151/512", "37/79"],
              "personal": ["1", "3", "4"]}  # 16 es "Teléfono + Plan": ese precio no es el del equipo solo
POR_PAGINA = 50
MAXIMO = 2500  # tope de la API


def producto_a_oferta(p: dict, tienda: str) -> Oferta | None:
    hay = []
    for it in p.get("items") or []:
        for s in it.get("sellers") or []:
            c = s.get("commertialOffer") or {}
            if c.get("IsAvailable") and c.get("Price"):
                hay.append((c["Price"], c.get("ListPrice") or 0, it))
    if not hay:
        return None
    precio, lista, it = min(hay, key=lambda x: x[0])
    imgs = it.get("images") or []
    return Oferta(
        tienda=tienda,
        sku_tienda=str(p["productId"]),
        titulo=re.sub(r"\s+", " ", p.get("productName") or "").strip(),
        url=p.get("link") or "",
        precio_contado=a_entero(precio),
        precio_lista=a_entero(lista) if lista > precio else None,
        marca=p.get("brand"),
        ean=it.get("ean") or None,
        en_stock=True,
        imagen=imgs[0].get("imageUrl") if imgs else None,
    )


def titulo_personal(p: dict) -> str:
    """"Samsung Galaxy Zflip 8 Gris - 256GB" -> "Celular Samsung Galaxy Z Flip 8 256GB"."""
    from .shopify import titulo_shopify
    t = p.get("productName") or ""
    if "/Equipos/" not in " ".join(p.get("categories") or []):
        return t
    t = re.sub(r"\b(Negro|Gris( Oscuro)?|Gold|Silver|Verde|Azul|Blanco|Arandano)\b", " ", re.sub(r"\bZflip\b", "Z Flip", t), flags=re.I)
    return titulo_shopify(re.sub(r"\s*-\s*(?=\d+ ?[GT]B)", " ", t).strip(), "celulares")


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    vistos, n = set(), 0
    for ruta in CATEGORIAS[tienda]:
        for desde in range(0, MAXIMO, POR_PAGINA):
            url = f"{base}/api/catalog_system/pub/products/search?fq=C:/{ruta}/&_from={desde}&_to={desde + POR_PAGINA - 1}"
            try:
                lote = cliente.get_json(url)
            except Exception as e:
                print(f"  [{tienda}] error en {url}: {e}")
                break
            for p in lote:
                if p.get("productId") in vistos:
                    continue
                vistos.add(p.get("productId"))
                if re.search(r"\bprueba\b|\+ ?plan\b", p.get("productName") or "", re.I):
                    continue
                if tienda == "personal":
                    p = {**p, "productName": titulo_personal(p)}
                o = producto_a_oferta(p, tienda)
                if not o:
                    continue
                o.categoria_tienda = detectar_categoria(o.titulo, None)
                if tienda == "personal" and o.categoria_tienda == "celulares":
                    o.aviso = "bloqueado"  # sus términos: vienen con SIM LOCK; el desbloqueo se pide aparte (29/12/2026)
                if o.categoria_tienda not in categorias:
                    continue
                yield o
                n += 1
                if limite and n >= limite:
                    return
            if len(lote) < POR_PAGINA:
                break
