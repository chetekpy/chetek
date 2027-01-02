"""Recolector de Creditop (creditop.com.py). Hecho el 2/1/2027.

El listado de cada sección (/productos/buscar?iddivision=N, de a 12, &offset=) ya dice nombre, precio de lista y contado en
guaraníes: no hace falta abrir las fichas. Las secciones se toman del menú, con lo que no comparamos afuera.
- Contado: la tienda aclara "solo pagos en efectivo".
- Da crédito, pero no publica el monto de la cuota: va sin planes.
- No dice si hay stock: queda sin dato.
robots.txt (2/1/2027): para los lectores comunes solo cierra /admin/.
"""
from __future__ import annotations

import html
import re
from typing import Iterator

from ..models import Oferta
from .base import a_entero
from .fichas import NO_NUEVO_RE

# Secciones sin nada que comparemos: bicicletas, cama y baño, cuidado personal, gimnasio, perfumes, jardín, etc.
AFUERA = {"5", "32", "11", "13", "36", "26", "24", "45", "21", "31", "46"}
POR_PAGINA = 12
_TARJETA_RE = re.compile(
    r'<a href="(?P<url>https://creditop\.com\.py/productos/(?P<id>\d+)/[^"]*)">\s*<img[^>]*?src="(?P<img>[^"]*)"'
    r'.*?<h5 class="card-title">(?P<titulo>.*?)</h5>(?P<precios>.*?)Ver m', re.S)
_CONTADO_RE = re.compile(r"Contado</small>\s*(?:<br\s*/?>)?\s*([\d.]+)")


def secciones(h: str) -> list[str]:
    return [i for i in dict.fromkeys(re.findall(r"buscar\?iddivision=(\d+)", h)) if i not in AFUERA]


def parsear_listado(h: str) -> list[Oferta]:
    ofertas = []
    for m in _TARJETA_RE.finditer(h):
        contado = _CONTADO_RE.search(m["precios"])
        contado = a_entero(contado.group(1)) if contado else None
        # "(RT)", "(FC)": códigos internos del final
        titulo = re.sub(r"\s*\((?:RT|FC|FS)\)", "", re.sub(r"\s+", " ", html.unescape(m["titulo"])), flags=re.I).strip()
        titulo = re.sub(r"\bNEG\b", "NEGRO", re.sub(r"\bBCO\b", "BLANCO", titulo))  # abreviado no se reconoce como color
        if contado and titulo and not NO_NUEVO_RE.search(titulo):  # los "SWAP" son usados
            ofertas.append(Oferta(tienda="creditop", sku_tienda=m["id"], titulo=titulo, url=m["url"], precio_contado=contado,
                                  imagen=m["img"].replace(" ", "%20") or None))
    return ofertas


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    n, vistos = 0, set()
    for seccion in secciones(cliente.get(base + "/")):
        offset = 0
        while True:
            h = cliente.get(f"{base}/productos/buscar?iddivision={seccion}" + (f"&offset={offset}" if offset else ""))
            for o in parsear_listado(h):
                if o.sku_tienda in vistos:
                    continue
                vistos.add(o.sku_tienda)
                o.categoria_tienda = detectar_categoria(o.titulo, None)
                if o.categoria_tienda not in categorias:
                    continue
                yield o
                n += 1
                if limite and n >= limite:
                    return
            offset += POR_PAGINA
            if f"iddivision={seccion}&offset={offset}\"" not in h.replace("&amp;", "&"):
                break
