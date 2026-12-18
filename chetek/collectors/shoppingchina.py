"""Recolector para Shopping China (shoppingchina.com.py, Rails propio). Agregada el 10/12/2026.

Listados de categoría `/<seccion>/<categoria>?page=N` (robots.txt solo prohíbe /br). Cada tarjeta trae nombre,
enlace, foto y precio en guaraníes (con el anterior tachado si hay oferta). Las cuotas con tarjeta están solo en
un banner (imagen), sin cantidad ni valor por producto: se guarda el contado.
"""
from __future__ import annotations

import html
import re
from typing import Iterator

from ..models import Oferta
from .base import a_entero

CATEGORIAS = {
    "celulares": ["electronicos/celulares"],
    "televisores": ["electronicos/tv-y-accesorios"],
    "aires": ["electrodomesticos/ventilador"] + ["electrodomesticos/aire-acondicionado"],
    "cocinas": [f"electrodomesticos/{c}" for c in ("cocina-empotrable", "cocina-espiral", "cocina-induccion", "cocina-infrarroja",
                                                    "horno-electrico", "microondas", "campana", "lavavajilla")],  # 18/12/2026
    # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
    "pequenos": [f"electrodomesticos/{c}" for c in ("aspirador-robot", "aspiradora", "plancha", "plancha-de-viaje")] + [f"electrodomesticos/{c}" for c in (
        "licuadora", "licuadora-personal", "mixer", "batidora", "procesador-de-verduras", "air-fryer", "cafetera", "cafetera-c-moledor", "cafetera-express",
        "molino-de-cafe", "hervidora", "tostadora", "sandwichera", "waflera", "grill", "crepera", "omeletera", "arrocera", "olla-electrica",
        "exprimidor-de-frutas", "exprimidor-de-jugo", "extractor-de-frutas", "panificadora", "maquina-para-yogurt",
        "maquina-para-palomitas-de-maiz")],  # 18/12/2026
    "audio": ["electronicos/speaker", "electronicos/sonido-para-el-hogar", "electronicos/auriculares"],
}
MAX_PAGINAS = 60


def tarjetas(pagina: str) -> list[str]:
    i = pagina.find("data-sc-infinite-grid>")
    return re.split(r"<div[^>]*data-sc-listing-item[^>]*>", pagina[i:])[1:] if i >= 0 else []


def tarjeta_a_oferta(t: str, tienda: str, base: str, categoria: str | None = None) -> Oferta | None:
    u = re.search(r'class="sc-prod-card-link[^"]*" href="(/producto/[^"]+)"', t)
    nombre = re.search(r'class="[^"]*prod-title[^"]*">(.*?)</span>', t, re.S)
    bloque = re.search(r'sc-prod-price">(.*?)</div>', t, re.S)
    if not u or not nombre or not bloque:
        return None
    anterior = re.search(r'line-through">\s*Gs\.?\s*([\d.]+)', bloque.group(1))
    actuales = re.findall(r"Gs\.?\s*([\d.]+)", re.sub(r'<span[^>]*line-through">.*?</span>', "", bloque.group(1), flags=re.S))
    contado = a_entero(actuales[0]) if actuales else None
    if not contado:
        return None
    lista = a_entero(anterior.group(1)) if anterior else None
    img = re.search(r'<img[^>]*\bsrc="([^"]+)"', t)
    return Oferta(
        tienda=tienda,
        sku_tienda=u.group(1).rsplit("-", 1)[-1],
        titulo=re.sub(r"\s+", " ", html.unescape(nombre.group(1))).strip(),
        url=base + u.group(1),
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        categoria_tienda=categoria,
        en_stock=True if "sc-prod-cart-buy" in t else None,
        imagen=html.unescape(img.group(1)) if img else None,
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    vistos, n = set(), 0
    for cat in categorias:
        for ruta in CATEGORIAS.get(cat, []):
            for pag in range(1, MAX_PAGINAS + 1):
                try:
                    h = cliente.get(f"{base}/{ruta}" + (f"?page={pag}" if pag > 1 else ""))
                except Exception as e:
                    print(f"  [{tienda}] error en {ruta} página {pag}: {e}")
                    break
                ts = tarjetas(h)
                if not ts and pag == 1:
                    print(f"  [{tienda}] {ruta} sin productos")
                for t in ts:
                    o = tarjeta_a_oferta(t, tienda, base, cat)
                    if not o or o.sku_tienda in vistos:
                        continue
                    vistos.add(o.sku_tienda)
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
                if not ts or f"page={pag + 1}" not in h:
                    break
