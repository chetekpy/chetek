"""Recolector de tiendas que publican cada producto con sus datos para buscadores (JSON-LD "Product"). Agregadas el 2/1/2027.

Del sitemap se eligen las direcciones de lo que comparamos y se abre cada ficha: nombre, contado en guaraníes, stock, marca y
foto salen del JSON-LD; las cuotas, del texto de la ficha (planes_de_ficha, que usan también otros recolectores).

- Misionera (misionera.com.py): unas 1.040 fichas. Publica una sola cuota (la de 12).
- Home Tienda (www.hometienda.com.py): robots.txt cierra filtros y paginación, pide 10 segundos entre páginas y ofrece el sitemap.
- JK (jkeas.com.py): cuotas propias de 2 a 12.
- Aumento (www.aumentosa.com, Wix): cuotas escritas como texto ("6 cuotas de 720.000gs").
- La Hora de las Compras (lahoradelascompras.com): solo contado (sus cuotas son con tarjeta y sin monto).
- America Shop (americashop.com.py, Encarnación): solo contado. Los reacondicionados (SWAP, CPO) y de caja abierta no van.
- Computex (computex.com.py, Caacupé): solo contado. Su "12 cuotas de" es el contado dividido 12, para todo producto.
"""
from __future__ import annotations

import html
import json
import re
from typing import Iterator
from urllib.parse import quote, unquote

from ..models import Oferta, PlanCuotas
from .base import a_entero, filtrar_por_categoria, locs

NO_NUEVO_RE = re.compile(r"\b(swap|semi-?nuev[oa]s?|usad[oa]s?|reacondicionad[oa]s?|refurbished|cpo|outlet|open ?box|caja abierta|vitrina)\b", re.I)
_LD_RE = re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S)

# tienda: (sitemap, lo que tiene que tener la dirección de un producto)
SITEMAPS = {
    "misionera": ("/sitemap.xml", "/productos/"),
    "hometienda": ("/sitemap_products_1.xml", "/producto/"),
    "jk": ("/sitemap.xml", "/producto/"),
    "aumento": ("/store-products-sitemap.xml", "/pagina-del-producto/"),
    "lahora": ("/sitemap.xml", "/producto/"),
    "americashop": ("/sitemap.xml", "/catalogo/p/"),
    "computex": ("/sitemap.xml", "/productos/"),
}


def _plano(h: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h)))


def _bloque(h: str, desde: str, hasta: str) -> str:
    """Solo el cuadro de cuotas del producto: más abajo vienen los de los productos relacionados."""
    i = h.find(desde)
    if i < 0:
        return ""
    fin = h.find(hasta, i)
    return h[i:fin if fin > 0 else None]


_N_X_MONTO = r"(\d{1,2})\s*x\s*(?:Gs\.?\s*)?(\d{1,3}(?:\.\d{3})+)"
# tienda: (dónde empieza el cuadro de cuotas, dónde termina, cómo está escrita cada cuota)
CUOTAS = {
    "misionera": ("Pagá en cuotas", "Elegí las cuotas", r"(\d{1,2})\s*cuotas de\s*Gs\.\s*([\d.]+)"),
    "hometienda": ('<select name="fees"', "</select>", _N_X_MONTO),
    "aumento": ("Precio en cuotas", "</ul>", r"(\d{1,2})\s*cuotas\s*de\s*([\d.]+)"),
    "ibitec": ('<select name="cuotas"', "</select>", _N_X_MONTO),
    "fullhogar": ('class="cwc-select"', "</select>", _N_X_MONTO),
    "rincon": ('class="costo-cuotas"', "</div>", _N_X_MONTO),
    "sauce": ("Solicitá en cuotas", "</select>", _N_X_MONTO),
    "casadaniela": ('accordion__title"> Cuotas', "</details>", _N_X_MONTO),
}


def planes_de_ficha(h: str, tienda: str, contado: int) -> list[PlanCuotas]:
    if tienda == "jk":
        pares = re.findall(r'"cuota(\d{1,2})":\s*"?(\d+)', html.unescape(_bloque(h, 'class="cuotas-selector"', "</select>")))
    elif tienda == "tioiphonero":
        pares = re.findall(r'data-n="(\d{1,2})"\s+data-monto="([\d.]+)"', _bloque(h, 'id="tio-cuotas-wrap"', 'id="tcBtnWA"'))
    elif tienda in CUOTAS:
        desde, hasta, patron = CUOTAS[tienda]
        h = re.sub(r"\s+", " ", h)
        if tienda == "rincon":  # si este producto no tiene cuotas, la primera que aparece es de otro
            h = re.split(r'class="(?:related|up-sells|upsells)', h)[0]
        pares = re.findall(patron, _plano(_bloque(h, desde, hasta)), re.I)
    else:
        return []
    planes = {int(n): PlanCuotas(int(n), a_entero(m), "propia") for n, m in pares if int(n) > 1 and a_entero(m)}
    # Un total menor que el contado es un error de la tienda (un cero de menos): esa cuota no se muestra. 1 % por redondeo.
    return sorted((p for p in planes.values() if p.total >= contado * 0.99), key=lambda p: p.n_cuotas)


def con_cuotas(cliente, ofertas: Iterator[Oferta]) -> Iterator[Oferta]:
    """Para tiendas cuyo listado no dice las cuotas: se abre la ficha de cada producto que vamos a comparar."""
    for o in ofertas:
        try:
            o.planes = planes_de_ficha(cliente.get(o.url), o.tienda, o.precio_contado)
        except Exception as e:
            from ..http import BloqueadoError, TopePedidosError
            if isinstance(e, (BloqueadoError, TopePedidosError)):
                raise
            print(f"  [{o.tienda}] sin cuotas en {o.url}: {e}")
        yield o


def _producto(h: str) -> dict | None:
    for bloque in _LD_RE.findall(h):
        try:
            d = json.loads(bloque, strict=False)
        except ValueError:
            continue
        cola = d if isinstance(d, list) else d.get("@graph") or [d]
        for x in cola:
            if isinstance(x, dict) and x.get("@type") in ("Product", ["Product"]):
                return x
    return None


def ficha(h: str, tienda: str, url: str) -> Oferta | None:
    p = _producto(h)
    if not p:
        return None
    of = p.get("offers") or {}
    of = of[0] if isinstance(of, list) and of else of
    if not isinstance(of, dict) or of.get("priceCurrency") != "PYG":  # solo guaraníes
        return None
    try:
        contado = a_entero(float(of.get("price") or 0))
    except ValueError:
        return None
    titulo = re.sub(r"\s+", " ", html.unescape(p.get("name") or "")).strip()
    if not contado or not titulo or NO_NUEVO_RE.search(titulo) or "New" not in of.get("itemCondition", "New"):
        return None
    marca, img = p.get("brand"), p.get("image")
    img = img[0] if isinstance(img, list) and img else img
    img = img.get("contentUrl") or img.get("url") if isinstance(img, dict) else img
    return Oferta(tienda=tienda, sku_tienda=unquote(url.rstrip("/").rsplit("/", 1)[-1]), titulo=titulo, url=url, precio_contado=contado,
                  marca=((marca.get("name") if isinstance(marca, dict) else marca) or None),
                  en_stock="OutOfStock" not in str(of.get("availability")) and "SoldOut" not in str(of.get("availability")),
                  imagen=img if isinstance(img, str) else None, planes=planes_de_ficha(h, tienda, contado))


def titulo_ficha(titulo: str, tienda: str) -> str:
    from .shopify import titulo_shopify
    if tienda == "americashop" and re.match(r"celular|iphone", titulo, re.I):
        return titulo_shopify(titulo, "celulares")
    return titulo


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    sitemap, parte = SITEMAPS[tienda]
    # Wix pone eñes y tildes en la dirección: van codificadas
    urls = [quote(u, safe=":/?=&%") for u in locs(cliente.get(base + sitemap)) if parte in u]
    n, vistos = 0, set()
    for u in filtrar_por_categoria(dict.fromkeys(urls), categorias, lambda u: unquote(u.split(parte, 1)[1]).strip("/")):
        try:
            o = ficha(cliente.get(u), tienda, u)
        except Exception as e:
            from ..http import BloqueadoError, TopePedidosError
            if isinstance(e, (BloqueadoError, TopePedidosError)):
                raise
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if not o or o.sku_tienda in vistos:
            continue
        vistos.add(o.sku_tienda)
        o.titulo = titulo_ficha(o.titulo, tienda)
        o.categoria_tienda = detectar_categoria(o.titulo, None)
        if o.categoria_tienda not in categorias:
            continue
        yield o
        n += 1
        if limite and n >= limite:
            return
