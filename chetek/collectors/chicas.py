"""Recolectores de tiendas chicas con página propia. Agregadas el 29/12/2026: el tamaño de la tienda no es motivo para dejarla
afuera (la misión es mostrar dónde está más barato). Todas se clasifican por el nombre del producto.

- Sada (sada.com.py): el listado muestra solo 20 por categoría, así que se abre cada ficha del sitemap (~610, unos 35 min).
  robots.txt prohíbe /buscar/, /carrito/ y afines. Solo contado (el crédito va por solicitud).
- Lemirson (www.lemirson.com): todo el catálogo (~95) está en la portada. Solo contado.
- A Cuotitas (www.acuotitas.com.py): listados /categoria/<nombre>?pag=N; contado y cuotas propias en cada tarjeta.
- Mercado Digital (mercadodigital.com.py): listados /categories/<nombre>?page=N. Cuotas sin intereses solo con tarjeta de banco.
- Zulia (zuliasa.com.py): listados /catalogo?categoria=N&page=N; contado y cuotas propias en cada tarjeta.
- Comercial San Rafael (www.comercialsanrafael.com.py): listado /productos?page=N. Solo contado.
"""
from __future__ import annotations

import html
import json
import re
from typing import Iterator
from urllib.parse import urljoin

from ..models import Oferta, PlanCuotas
from .base import a_entero

NO_NUEVO_RE = re.compile(r"\b(swap|semi-?nuev[oa]s?|usad[oa]s?|reacondicionad[oa]s?|refurbished|cpo|outlet)\b", re.I)
MAX_PAGINAS = 150


def _texto(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _uno(patron: str, s: str) -> str | None:
    m = re.search(patron, s, re.S)
    return html.unescape(m.group(1)).strip() if m else None


def _oferta(tienda, sku, titulo, url, contado, **k) -> Oferta | None:
    contado = a_entero(contado)
    if not contado or not titulo or not url or NO_NUEVO_RE.search(titulo):
        return None
    return Oferta(tienda=tienda, sku_tienda=sku, titulo=titulo, url=url, precio_contado=contado, **k)


def sada_ficha(h: str, tienda: str, url: str) -> Oferta | None:
    i = h.find('class="product-info"')
    if i < 0:
        return None
    info = h[i:i + 2500]
    return _oferta(tienda, url.rsplit("=", 1)[1], _texto(_uno(r"<h1>(.*?)</h1>", info) or ""), url,
                   _uno(r'price-block--large">\s*<strong>\s*Gs\.?\s*([\d.]+)', info),
                   marca=_uno(r'class="eyebrow">([^<]+)', info), imagen=_uno(r'<img class="product-real-image[^"]*" src="([^"]+)"', h),
                   en_stock=False if "stock--out" in info or re.search(r"sin stock|agotado", info, re.I) else True)


def lemirson_ofertas(h: str, tienda: str, base: str) -> list[Oferta]:
    r = []
    for a in re.findall(r'<article class="catalog-card".*?</article>', h, re.S):
        ruta = _uno(r'<h3><a href="([^"]+)"', a) or ""
        img = _uno(r'<img src="([^"]+)"', a)
        r.append(_oferta(tienda, ruta.strip("/").rsplit("/", 1)[-1], _texto(_uno(r"<h3>(.*?)</h3>", a) or ""), base + ruta,
                         _uno(r'catalog-card-price">\s*Gs\.?\s*([\d.]+)', a), imagen=urljoin(base, img) if img else None))
    return [o for o in r if o]


def acuotitas_ofertas(h: str, tienda: str, base: str) -> list[Oferta]:
    r = []
    for a in re.findall(r'<article class="tarj".*?</article>', h, re.S):
        ruta = _uno(r'tarj__nombre"><a href="([^"]+)"', a) or ""
        try:
            planes = json.loads(_uno(r'data-planes="([^"]*)"', a) or "{}")
        except ValueError:
            planes = {}
        img = _uno(r'<img src="([^"]+)"', a)
        r.append(_oferta(tienda, ruta.rsplit("/", 1)[-1], _texto(_uno(r'tarj__nombre">(.*?)</h3>', a) or ""), base + ruta,
                         _uno(r'tarj__contado">\s*Contado Gs\.?\s*([\d.]+)', a), marca=_uno(r'tarj__marca">([^<]+)', a),
                         imagen=urljoin(base, img) if img else None,
                         planes=[PlanCuotas(int(n), int(p["cuota"]), "propia") for n, p in planes.items() if int(n) > 1 and p.get("cuota")]))
    return [o for o in r if o]


def mercadodigital_ofertas(h: str, tienda: str, base: str) -> list[Oferta]:
    r = []
    for ruta, titulo, a in re.findall(r'<a href="(/products/[^"]+)" class="card-link" title="([^"]*)"(.*?)</a>', h, re.S):
        img = _uno(r'(https://cdn\.mercadodigital\.com\.py/photos/[^"\s]+)', a)
        cuota = re.search(r"(\d+) cuotas de Gs\.\s*([\d.]+)", a)
        r.append(_oferta(tienda, ruta.rsplit("id=", 1)[-1] if "id=" in ruta else ruta.rsplit("/", 1)[1], _texto(titulo),
                         base + html.unescape(ruta), _uno(r'class="price"[^>]*>\s*Gs\.\s*([\d.]+)', a),
                         precio_lista=a_entero(_uno(r'class="compare-at"[^>]*>\s*Gs\.\s*([\d.]+)', a)),
                         marca=_uno(r'class="brand"[^>]*>([^<]+)', a), imagen=img,
                         planes=[PlanCuotas(int(cuota[1]), a_entero(cuota[2]), "tarjeta")] if cuota else []))
    return [o for o in r if o]


def zulia_ofertas(h: str, tienda: str, base: str) -> list[Oferta]:
    r = []
    for a in re.findall(r'<article class="product-card">.*?</article>', h, re.S):
        url = _uno(r'product-card__title">\s*<a href="([^"]+)"', a) or ""
        planes = {(int(n), a_entero(m)) for n, m in re.findall(r"(\d+) x Gs\.\s*([\d.]+)", a)}
        r.append(_oferta(tienda, url.rsplit("=", 1)[-1], _texto(_uno(r'product-card__title">(.*?)</h3>', a) or ""), url,
                         _uno(r'price--current">\s*Gs\.\s*([\d.]+)', a), imagen=_uno(r'<img src="([^"]+)"[^>]*product-card__img', a),
                         planes=[PlanCuotas(n, m, "propia") for n, m in sorted(planes) if n > 1 and m]))
    return [o for o in r if o]


def sanrafael_ofertas(h: str, tienda: str, base: str) -> list[Oferta]:
    r = []
    for a in h.split('<div class="group relative')[1:]:
        url = _uno(r'<!-- Product Name -->\s*<a href="([^"]+)"', a) or ""
        r.append(_oferta(tienda, url.rsplit("/", 1)[-1], _texto(_uno(r"<h3[^>]*>(.*?)</h3>", a) or ""), url,
                         _uno(r'text-lg font-bold"[^>]*>\s*([\d.]+)\s*Gs', a), imagen=_uno(r'<img\s+src="([^"]+)"', a)))
    return [o for o in r if o]


# Categorías de cada tienda que tienen productos de los que comparamos
ACUOTITAS = ["air-fryer", "aire-acondicionado", "aires", "cafeteras", "campana-y-purificadores", "celulares-y-tablets", "cocinas", "comedor",
             "cristalera-y-aparadores", "dormitorio", "heladeras", "hidrolavadoras-y-aspiradoras", "hornos", "lavado", "microondas",
             "muebles-de-cocina", "muebles-de-oficina", "productos-pequenos", "roperos-y-comodas", "sala", "sillones", "tecnologia",
             "tocadores", "tv-audio-y-entretenimiento", "ventiladores", "combos", "cabeceras"]
MERCADODIGITAL = ["aires-acondicionados", "celulares", "heladeras", "parlantes", "televisores", "ventiladores"]
ZULIA = [158, 159, 208, 2, 6, 206, 41, 42, 43, 40, 44, 47, 146, 136, 140, 145, 27, 28, 29, 30, 31, 32, 33, 34, 35, 166, 107, 23,
         87, 88, 89, 91, 247, 153, 154, 155, 76, 62, 63, 64, 65, 66, 67, 68, 69, 71, 72, 73, 74, 75, 207, 245, 246, 224, 226, 227, 228]
LISTADOS = {
    "lemirson": (lemirson_ofertas, ["/"], None),
    "acuotitas": (acuotitas_ofertas, [f"/categoria/{c}" for c in ACUOTITAS], "pag"),
    "mercadodigital": (mercadodigital_ofertas, [f"/categories/{c}" for c in MERCADODIGITAL], "page"),
    "zulia": (zulia_ofertas, [f"/catalogo?categoria={c}" for c in ZULIA], "page"),
    "sanrafael": (sanrafael_ofertas, ["/productos"], "page"),
}


def _todas(cliente, tienda: str, base: str) -> Iterator[Oferta]:
    if tienda == "sada":
        for url in re.findall(r"<loc>([^<]*/producto/\?id=\d+)</loc>", cliente.get(f"{base}/sitemap.xml")):
            try:
                o = sada_ficha(cliente.get(url), tienda, url)
            except Exception as e:
                print(f"  [{tienda}] error en {url}: {e}")
                continue
            if o:
                yield o
        return
    leer, rutas, param = LISTADOS[tienda]
    for ruta in rutas:
        de_ruta = set()
        for pag in range(1, MAX_PAGINAS + 1):
            try:
                h = cliente.get(base + ruta + (f"{'&' if '?' in ruta else '?'}{param}={pag}" if pag > 1 else ""))
            except Exception as e:
                print(f"  [{tienda}] error en {ruta} página {pag}: {e}")
                break
            ofertas = leer(h, tienda, base)
            nuevas = [o for o in ofertas if o.sku_tienda not in de_ruta]
            if pag == 1 and not ofertas:
                print(f"  [{tienda}] {ruta} sin productos")
            de_ruta.update(o.sku_tienda for o in nuevas)
            yield from nuevas
            if not nuevas or not param:  # pasada la última página, algunas repiten la última o vienen vacías
                break


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    vistos, n = set(), 0
    for o in _todas(cliente, tienda, base):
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
