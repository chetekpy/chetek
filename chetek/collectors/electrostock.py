"""Recolector para ElectroStock (electrostock.com.py, sitio propio en PHP). Agregada el 29/12/2026.

Fuente: sitemap.xml (todos los productos, `/producto/<8 letras>-<nombre>`) -> ficha de cada uno. El listado de cada
categoría trae solo 15 y el resto lo pide a `/ajax_categoria_scroll.php`, que el robots.txt no permite: no se usa.
Cada ficha trae nombre, código, contado (y el anterior si hay oferta) y un <select id="cant_cuotas"> con los planes de
crédito propio (2 a 18 cuotas).

Muchos muebles y sommiers dicen "SOLICITAR ... Contactar con un vendedor" en vez de "CONTADO", con el precio y sin cuotas
ni botón de compra (entrega en 10 días hábiles): se guardan con el aviso "pedido", así se ven pero no ganan.
"""
from __future__ import annotations

import html
import re
from typing import Iterator

from ..http import BloqueadoError, TopePedidosError
from ..models import Oferta, PlanCuotas
from .base import SLUG_CATEGORIAS, a_entero, locs

# Nombres de esta tienda que no empiezan con el tipo de producto
EXTRA = {
    "celulares": re.compile(r"^(apple-iphone|cel)-"),
    "heladeras": re.compile(r"^hladera?da?-"),
    "sommiers": re.compile(r"^juego-completo-(sommier-)?parana-"),
    "aires": re.compile(r"^ac-\d"),
    "audio": re.compile(r"^(bluetooth-speaker|partylight|bar-series|caja-acustica|eon-one|go-play|bocina|mini-barra-de-sonido|auricu)-"),
    "pequenos": re.compile(r"^(mini-?process?ador|licuamixer|lucuadora|cefetera|panadera|aspiradorada)-"),
    "muebles": re.compile(r"^(home|bancada|tohalet|buffet|bar-buffet|panel-(win-new-para-tv|lotus-para-tv)|sillas|comodza|el-sofa)-"),
}


def slug(url: str) -> str:
    return re.sub(r"^[0-9a-f]{8}-", "", url.split("/producto/", 1)[1]) if "/producto/" in url else ""


def categoria(url: str) -> str | None:
    s = slug(url)
    return next((c for c, p in SLUG_CATEGORIAS.items() if s and (p.search(s) or c in EXTRA and EXTRA[c].search(s))), None)


def parsear_producto(h: str, tienda: str, url: str, cat: str | None = None) -> Oferta | None:
    i = h.find('id="producto_info"')
    if i < 0:
        return None
    fin = h.find("Sobre el producto", i)  # más abajo vienen otros productos recomendados, con sus precios
    bloque = h[i:fin if fin > 0 else i + 40000]
    nombre = re.search(r"<h1[^>]*>(.*?)</h1>", bloque, re.S)
    # El precio que vale es el de la caja "CONTADO" (o "SOLICITAR"); el tachado (<del>) es el anterior
    caja = re.search(r">\s*(?:CONTADO|SOLICITAR)\s*<(.*?)<(?:button|a)\b", bloque, re.S)
    precio = re.search(r"<span[^>]*>\s*Gs\.\s*([\d.]+)", caja.group(1)) if caja else None
    contado = a_entero(precio.group(1)) if precio else None
    if not nombre or not contado:
        return None
    antes = re.search(r"<del[^>]*>\s*Gs\.\s*([\d.]+)", caja.group(1))
    lista = a_entero(antes.group(1)) if antes else None
    planes = {int(n): PlanCuotas(int(n), int(m), "propia")
              for n, m in re.findall(r'<option value="(\d+)"\s+data-monto="(\d+)"', bloque) if int(n) > 1 and int(m)}
    codigo = re.search(r"Cód\. Artículo:</small>\s*<code>\s*([^<\s]+)", bloque)
    img = re.search(r'property="og:image" content="([^"]+)"', h)
    return Oferta(
        tienda=tienda,
        sku_tienda=codigo.group(1) if codigo else url.split("/producto/", 1)[1][:8],
        titulo=re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", nombre.group(1)))).strip(),
        url=url,
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        categoria_tienda=cat,
        aviso="pedido" if re.search(r">\s*SOLICITAR\s*<", bloque) else None,
        imagen=html.unescape(img.group(1)) if img else None,
        planes=sorted(planes.values(), key=lambda p: p.n_cuotas),
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    n = 0
    for u in dict.fromkeys(locs(cliente.get(base + "/sitemap.xml"))):
        cat = categoria(u)
        if cat not in categorias:
            continue
        try:
            o = parsear_producto(cliente.get(u), tienda, u, cat)
        except (BloqueadoError, TopePedidosError):
            raise
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o
            n += 1
            if limite and n >= limite:
                return
