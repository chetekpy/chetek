"""Recolector para Hogar Feliz (hogarfeliz.com.py, sitio propio). Agregada el 10/12/2026.

Listados de categoría de 20 por página: `/catalogo/<nombre>-c<id>` y las siguientes con `.2`, `.3`... No tiene
robots.txt (404). Cada tarjeta trae código, nombre, foto, precio (y el anterior si hay oferta) y un <select> con todos
los planes de crédito propio (hasta 18 cuotas). El listado no informa stock.
"""
from __future__ import annotations

import html
import re
from typing import Iterator
from urllib.parse import quote, urljoin

from ..http import BloqueadoError, TopePedidosError
from ..models import Oferta, PlanCuotas
from .base import a_entero

CATEGORIAS = {
    "celulares": ["celulares-c142"],
    "televisores": ["televisores-c52"],
    "heladeras": ["refrigeracion-c16"],
    "congeladores": ["congeladores-c28"],  # 16/12/2026
    "cocinas": ["cocinas-a-gas-c12", "cocinas-combinadas-c123", "cocinas-electricas-c81", "cocinas-de-mesa-a-gas-c70",
                "cocinas-de-mesa-combinadas-c50", "cocinas-de-mesa-electricas-c39", "hornos-electricos-c13", "microondas-c14",
                "campanas-c46", "lavavajillas-c9"],  # 18/12/2026
    # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
    "pequenos": ["aspiradoras-c41", "planchas-c3"] + ["batidoras-c53", "cafeteras-c7", "exprimidoras-c47", "freidoras-c73", "hervidoras-c76", "licuadoras-c6", "mixer-c69",
                 "procesadoras-c67", "sandwicheras-c77", "pequenos-electrodomesticos-c269"],  # 18/12/2026
    "lavarropas": ["lavarropas-automaticas-c-frontal-c42", "lavarropas-automaticas-c-superior-c40", "lavarropas-semiautomaticas-c63"],
    "aires": ["ventiladores-de-mesa-c21", "ventiladores-de-pared-c59", "ventiladores-de-pie-c20", "ventiladores-de-techo-c19"] + ["aire-tipo-split-c56", "aire-tipo-portatil-c61"],
    "motos": ["motos-c283"],
    "muebles": ["muebles-c118", "living-y-sofas-c281", "roperos-c280", "sillas-c154"],
    "audio": ["eq-de-sonido-c60", "home-theater-c102", "auriculares-c135"],
}
MAX_PAGINAS = 40


def tarjetas(pagina: str) -> list[str]:
    fin = pagina.find('class="shop-control-bar-bottom"')
    return pagina[:fin if fin > 0 else None].split('<div class="product">')[1:]


def tarjeta_a_oferta(t: str, tienda: str, base: str, categoria: str | None = None) -> Oferta | None:
    u = re.search(r'href="([^"]+-p(\d+))"', t)
    nombre = re.search(r'product__title">(.*?)</h2>', t, re.S)
    bloque = re.search(r'<span class="price">(.*?)<!-- /\.price -->', t, re.S)
    if not u or not nombre or not bloque:
        return None
    precios = [p for p in map(a_entero, re.findall(r"₲\.?\s*([\d.]+)", html.unescape(bloque.group(1)))) if p]
    if not precios:
        return None
    contado, lista = min(precios), max(precios)
    planes = {int(n): PlanCuotas(int(n), a_entero(m), "propia")
              for n, m in re.findall(r"<option[^>]*>\s*(\d+) x ₲\.?\s*([\d.]+)", html.unescape(t)) if int(n) > 1 and a_entero(m)}
    codigo = re.search(r'id="producto-codigo">\s*([^<\s]+)', t)
    img = re.search(r'data-src="([^"]+)"', t)
    return Oferta(
        tienda=tienda,
        sku_tienda=codigo.group(1) if codigo else u.group(2),
        titulo=re.sub(r"\s+", " ", html.unescape(nombre.group(1))).strip(),
        url=urljoin(base + "/", u.group(1)),
        precio_contado=contado,
        precio_lista=lista if lista > contado else None,
        categoria_tienda=categoria,
        imagen=urljoin(base + "/", quote(html.unescape(img.group(1)), safe="/:%")) if img else None,
        planes=sorted(planes.values(), key=lambda p: p.n_cuotas),
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    vistos, n = set(), 0
    for cat in categorias:
        for ruta in CATEGORIAS.get(cat, []):
            for pag in range(1, MAX_PAGINAS + 1):
                try:
                    h = cliente.get(f"{base}/catalogo/{ruta}" + (f".{pag}" if pag > 1 else ""))
                except (BloqueadoError, TopePedidosError):
                    raise
                except Exception as e:
                    print(f"  [{tienda}] error en {ruta} página {pag}: {e}")
                    break
                ts = tarjetas(h)
                if not ts and pag == 1:
                    print(f"  [{tienda}] {ruta} sin productos")
                for t in ts:
                    o = tarjeta_a_oferta(t, tienda, base, cat)
                    if not o or o.url in vistos:
                        continue
                    vistos.add(o.url)
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
                if not ts or f'{ruta}.{pag + 1}"' not in h:
                    break
