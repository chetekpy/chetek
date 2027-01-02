"""Recolector para Visuar (visuar.com.py, PrestaShop). Agregada el 10/12/2026.

Todo sale de los listados de categoría (24 por página, `?page=N`, permitido por robots.txt), sin abrir las fichas:
nombre, código, marca, precio, precio anterior, stock y la promo de cuotas sin intereses con tarjeta
("Con Continental 18x sin intereses de 327.722 ₲"). El crédito personal (financiera) se calcula con un módulo en
/modules/, que el robots.txt no permite: no se lee.

Solo se guarda lo que está en stock: la mitad del listado figura "Fuera de stock" con precios viejos.

Tienda Móvil (tiendamovil.com.py/shop) usa la misma plantilla, pero NO se suma: el 10/12/2026, 381 de 384 productos en
común tenían el mismo precio que en Visuar, y las dos juntas armaban 417 comparaciones falsas "en 2 tiendas".
"""
from __future__ import annotations

import html
import re
from typing import Iterator

from ..models import Oferta, PlanCuotas
from .base import a_entero
from .fichas import con_cuotas

# Marcas por separado en celulares: la categoría madre trae fundas, cargadores y láminas.
_CELULARES = [f"celulares/{m}/" for m in ("samsung", "xiaomi", "motorola", "honor", "iphone", "otras-marcas")]
_TVS = [f"smart-tv-{t}/" for t in ("32-a-50-pulgadas", "55-pulgadas", "65-pulgadas", "70-pulgadas-o-mas")]
_AUDIO = ["audio/parlantes/", "audio/barras-de-sonido/", "audio/torres-de-sonido/", "audio/auriculares/"]
CATEGORIAS = {
    "visuar": {
        "celulares": _CELULARES,
        "televisores": ["tvs/" + t for t in _TVS],
        "heladeras": ["electrodomesticos/heladeras-y-freezers/heladeras/"],
        "congeladores": ["electrodomesticos/heladeras-y-freezers/freezers-y-congeladores/"],  # 16/12/2026
        "cocinas": [f"electrodomesticos/cocina/{c}/" for c in ("cocinas", "anafes", "hornos-electricos", "microondas", "campanas")]
                   + ["electrodomesticos/lavado-y-secado/lavavajillas/"],  # 18/12/2026
        # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
        "pequenos": ["electrodomesticos/limpieza/aspiradoras/", "electrodomesticos/pequenos-electrodomesticos/planchas/"] + [f"electrodomesticos/pequenos-electrodomesticos/{c}/" for c in
                     ("batidoras-y-mixers", "cafeteras", "exprimidores-y-extractores", "freidoras-de-aire", "hervidoras")],  # 18/12/2026
        "lavarropas": ["electrodomesticos/lavado-y-secado/lavarropas/", "electrodomesticos/lavado-y-secado/lavasecarropas/"],
        "aires": ["climatizacion/ventiladores/"] + ["climatizacion/aires-acondicionados/"],
        "muebles": ["hogar-y-jardin/muebles/", "gaming-streaming/sillas-gamer/", "gaming-streaming/escritorios-gamer/"],
        "audio": _AUDIO,
    },
}
MAX_PAGINAS = 40
# Reacondicionados ("iPhone SWAP") y combos: no se comparan con el producto nuevo y suelto.
NO_COMPARABLE_RE = re.compile(r"\b(swap|reacondicionad[oa]|refurbished|usad[oa]|outlet|cpo|combo)\b", re.I)


def _texto(h: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def _campo(bloque: str, clase: str) -> str | None:
    m = re.search(rf'class="{clase}[^"]*">\s*<a[^>]*>(.*?)</a>', bloque, re.S)
    return (_texto(m.group(1)) or None) if m else None


def articulos(pagina: str) -> list[str]:
    """Las tarjetas del listado (no las de carruseles de otras secciones)."""
    i = pagina.find('id="js-product-list"')
    if i < 0:
        return []
    fin = pagina.find('id="js-product-list-bottom"', i)
    return re.findall(r"<article\b.*?</article>", pagina[i:fin if fin > 0 else None], re.S)


def articulo_a_oferta(a: str, tienda: str, categoria: str | None = None) -> Oferta | None:
    t = re.search(r'product-title">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', a, re.S)
    p = re.search(r'class="product-price" content="([\d.]+)"[^>]*>(.*?)</span>', a, re.S)
    if not t or not p or "₲" not in html.unescape(p.group(2)):  # solo guaraníes
        return None
    titulo, contado = _texto(t.group(2)), a_entero(float(p.group(1)))
    if not contado or NO_COMPARABLE_RE.search(titulo) or "product-flag pack" in a:
        return None
    lista = re.search(r'class="regular-price[^"]*">([^<]+)<', a)
    lista = a_entero(lista.group(1)) if lista else None
    if "fuera de stock" in _texto(a).lower():
        return None
    img = re.search(r'data-full-size-image-url="([^"]+)"', a)
    pid = re.search(r'data-id-product="(\d+)"', a)
    planes, notas = {}, []
    for banco, n, monto in re.findall(r"Con ([^<]+?) (\d+)x sin intereses de ([\d.]+)", html.unescape(a)):
        if int(n) > 1 and a_entero(monto):
            planes[int(n)] = PlanCuotas(int(n), a_entero(monto), "tarjeta")
            notas.append(f"{n} cuotas ({banco.strip()})")
    return Oferta(
        tienda=tienda,
        sku_tienda=pid.group(1) if pid else t.group(1),
        titulo=titulo,
        url=html.unescape(t.group(1)),
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        marca=_campo(a, "product-brand"),
        categoria_tienda=categoria,
        en_stock=True,
        imagen=img.group(1) if img else None,
        planes=sorted(planes.values(), key=lambda x: x.n_cuotas),
        # Mismo formato que Nissei: report.bancos_cuota_minima saca de acá el banco.
        nota_cuotas="Sin intereses con tarjeta: " + "; ".join(notas) if notas else None,
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    vistos, n = set(), 0
    for cat in categorias:
        for ruta in CATEGORIAS[tienda].get(cat, []):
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
                    o = articulo_a_oferta(a, tienda, cat)
                    if not o or o.sku_tienda in vistos:
                        continue
                    vistos.add(o.sku_tienda)
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
                if not arts or f"?page={pag + 1}" not in h:
                    break


# Sauce e Innovagame (2/1/2027): mismo sistema, otra plantilla. Se leen las secciones de arriba, que juntan las de abajo, y se
# clasifica por el nombre. Las cuotas propias de Sauce están en cada ficha.
SECCIONES = {
    "sauce": ["3-electrodomesticos", "5-climatizacion", "68-television", "8-tecnologia-e-informatica", "10-hogar", "186-otros-muebles-de-la-sala"],
    "innovagame": ["11-electronica", "13-grandes-electrodomesticos", "31-climatizacion", "34-tv-y-video", "38-pequenos-electrodomesticos",
                   "134-audio", "135-telefonia", "102-muebles-y-hogar", "132-muebles-de-hogar"],
}


def tarjeta_a_oferta(a: str, tienda: str) -> Oferta | None:
    t = re.search(r'<h3[^>]*>\s*<a href="([^"]+)" class="product_name[^"]*" title="([^"]*)"', a)
    p = re.search(r'<span[^>]*class="price[^"]*"[^>]*>([^<]+)</span>', a)
    if not t or not p or "Gs" not in p.group(1):  # solo guaraníes
        return None
    titulo, contado = _texto(t.group(2)), a_entero(p.group(1))
    if not contado or NO_COMPARABLE_RE.search(titulo):
        return None
    lista = re.search(r'class="regular-price[^"]*">([^<]+)<', a)
    lista = a_entero(lista.group(1)) if lista else None
    img = re.search(r'data-full-size-image-url\s*=\s*"([^"]+)"', a)
    marca = re.search(r'class="manufacturer">\s*<a[^>]*>([^<]+)</a>', a)
    return Oferta(tienda=tienda, sku_tienda=re.search(r'data-id-product="(\d+)"', a).group(1), titulo=titulo, url=html.unescape(t.group(1)),
                  precio_contado=contado, precio_lista=lista if lista and lista > contado else None,
                  marca=_texto(marca.group(1)) if marca else None, en_stock="in-stock" in a, imagen=img.group(1) if img else None)


def _secciones(cliente, tienda: str, base: str, categorias, limite: int | None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    vistos, n = set(), 0
    for ruta in SECCIONES[tienda]:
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
                o = tarjeta_a_oferta(a, tienda)
                if not o or o.sku_tienda in vistos:
                    continue
                vistos.add(o.sku_tienda)
                o.categoria_tienda = detectar_categoria(o.titulo, None)
                if o.categoria_tienda not in categorias:
                    continue
                yield o
                n += 1
                if limite and n >= limite:
                    return
            if not arts or f"page={pag + 1}" not in h:
                break


def recolectar_secciones(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    ofertas = _secciones(cliente, tienda, base, categorias, limite)
    yield from con_cuotas(cliente, ofertas) if tienda == "sauce" else ofertas
