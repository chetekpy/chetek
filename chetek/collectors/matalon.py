"""Recolector para Matalon (www.matalon.com.py, PrestaShop). Agregada el 29/12/2026.

Todo sale de los listados de categoría (`?page=N`, permitido por robots.txt; ordenar, filtrar y buscar no lo están): nombre,
referencia, marca, contado, precio anterior y las cuotas del crédito de la tienda (3 a 16). No se abren las fichas.
La categoría sale del nombre: los listados mezclan accesorios.
"""
from __future__ import annotations

import html
import re
from typing import Iterator

from ..models import Oferta, PlanCuotas
from .base import a_entero

LISTADOS = [
    "24-celulares", "10-televisores", "21-heladeras", "850-frigobar", "20-congeladores", "16-lavarropas", "849-lavasecarropas",
    "23-splits", "13-ventiladores", "14-cocinas", "18-hornos", "19-microondas", "29-anafes", "57-purificadores", "19005139-lavavajillas",
    "12-airfryers", "87-freidoras", "40-cafeteras", "42-aspiradoras", "43-batidoras", "44-licuadoras", "49-arroceras", "69-hervidoras",
    "72-mixers", "19005043-plancha", "19005133-sandwicheras-y-grills", "19005134-tostadoras", "19005135-jugueras-y-exprimidores",
    "19005136-procesadores-y-picadoras", "19005137-ollas-electricas", "22-sommiers", "19005140-sommiers-completos", "15-speakers",
    "38-auriculares", "71-barra-de-sonido", "35-muebles", "809-habitacion-o-dormitorio", "810-muebles-de-cocina-y-comedor",
    "811-muebles-de-oficina", "821-muebles-de-sala", "829-silla-gmaer",
]
MAX_PAGINAS = 150
NO_NUEVO_RE = re.compile(r"\b(swap|semi-?nuev[oa]|usad[oa]|reacondicionad[oa]|refurbished|cpo)\b", re.I)


def _texto(h: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def articulos(pagina: str) -> list[str]:
    """Las tarjetas del listado (antes vienen las de carruseles de otras categorías)."""
    i = pagina.find('id="js-product-list"')
    if i < 0:
        return []
    fin = pagina.find('id="js-product-list-bottom"', i)
    return re.findall(r"<article\b.*?</article>", pagina[i:fin if fin > 0 else None], re.S)


def articulo_a_oferta(a: str, tienda: str) -> Oferta | None:
    t = re.search(r'product-title">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', a, re.S)
    p = re.search(r'<span class="price">\s*([\d.]+)\s*Gs', a)
    contado = a_entero(p.group(1)) if p else None
    if not t or not contado:
        return None
    lista = re.search(r'class="regular-price">\s*([\d.]+)\s*Gs', a)
    lista = a_entero(lista.group(1)) if lista else None
    pid = re.search(r'data-id-product="(\d+)"', a)
    marca = re.search(r'class="pl_manufacturer">.*?<strong>(.*?)</strong>', a, re.S)
    img = re.search(r'data-full-size-image-url\s*=\s*"([^"]+)"', a)
    planes = {int(n): PlanCuotas(int(n), a_entero(m), "propia")
              for n, m in re.findall(r'<option value="(\d+)" data-cuota="([\d.]+)"', a) if int(n) > 1 and a_entero(m)}
    return Oferta(
        tienda=tienda,
        sku_tienda=pid.group(1) if pid else t.group(1),
        titulo=_texto(t.group(2)),
        url=html.unescape(t.group(1)),
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        marca=_texto(marca.group(1)) if marca else None,
        en_stock=True if 'data-button-action="add-to-cart"' in a else None,
        imagen=img.group(1) if img else None,
        planes=sorted(planes.values(), key=lambda x: x.n_cuotas),
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    vistos, n = set(), 0
    for ruta in LISTADOS:
        for pag in range(1, MAX_PAGINAS + 1):
            try:
                h = cliente.get(f"{base}/{ruta}" + (f"?page={pag}" if pag > 1 else ""))
            except Exception as e:
                print(f"  [{tienda}] error en {ruta} página {pag}: {e}")
                break
            arts = articulos(h)
            if not arts and pag == 1:
                print(f"  [{tienda}] {ruta} sin productos")
            for a in arts:
                o = articulo_a_oferta(a, tienda)
                if not o or o.sku_tienda in vistos or NO_NUEVO_RE.search(o.titulo):
                    continue
                vistos.add(o.sku_tienda)
                o.categoria_tienda = detectar_categoria(o.titulo, None)
                if o.categoria_tienda not in categorias:
                    continue
                yield o
                n += 1
                if limite and n >= limite:
                    return
            if not arts or f"?page={pag + 1}" not in h:
                break
