"""Recolector para Electromax (electromax.com.py), sitio propio (Laravel).

Revisado el 29/11/2026:
- El sitemap.xml no sirve (trae una sola categoría).
- robots.txt prohíbe la paginación (`page=`), el orden (`orderby=`) y los filtros de precio,
  así que de cada listado se lee solo la primera página (16 productos). Los listados por
  "familia" (/familia/ID/slug) son chicos y entran enteros; para sommiers, que tienen más
  de 16, se suman búsquedas (/buscar?s=..., permitidas) para cubrir el resto.
- Las tarjetas del listado traen solo el precio contado. Las cuotas (crédito propio de
  Electromax, 7 a 18 cuotas) están en la ficha, en el <select id="planes">, así que se abre
  cada ficha. No hay promos con tarjeta de banco publicadas como texto (solo en banners).
- Electromax no vende motos.
"""
from __future__ import annotations

import html as htmlmod
import re
from typing import Iterator
from urllib.parse import quote, urlsplit

from ..models import Oferta, PlanCuotas
from .base import a_entero

# Listados por categoría de Chetek: rutas de familias/rubros y búsquedas. Revisadas el 29/11/2026.
LISTADOS = {
    "celulares": ["/familia/466/celulares"],
    "televisores": ["/familia/443/tv-led"],
    "heladeras": ["/familia/474/heladeras", "/familia/744/refrigeracion"],
    "congeladores": ["/rubro/78/congeladores", "/buscar?s=congelador"],  # 16/12/2026
    "cocinas": ["/familia/412/cocina", "/rubro/201/cocinas", "/familia/413/horno-electrico", "/rubro/208/hornos-electricos",
                "/familia/438/microondas", "/rubro/81/microondas", "/familia/447/anafe", "/rubro/200/anafes-y-placas-de-cocina",
                "/rubro/210/lavavajillas", "/buscar?s=campana"],  # 18/12/2026
    # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
    "pequenos": ["/familia/454/aspiradoras", "/rubro/104/hogar-y-limpieza"] + ["/familia/440/licuadoras", "/familia/437/procesadora", "/familia/419/freidoras", "/familia/453/ollas", "/familia/463/exprimidora",
                 "/rubro/106/pequenos-electrodomesticos", "/rubro/185/preparacion-de-alimentos", "/rubro/197/preparacion-de-bebidas",
                 "/rubro/77/freidoras"],  # 18/12/2026
    "aires": ["/familia/416/ventiladores", "/rubro/75/ventiladores"] + ["/familia/449/aire-acondicionado"],
    "lavarropas": ["/familia/417/lavarropa", "/familia/753/lavado-secado"],
    "motos": [],
    "sommiers": ["/rubro/48/sommier", "/rubro/107/sommiers", "/familia/723/colchones",
                 "/buscar?s=sommier", "/buscar?s=somier"],
    # Muebles (30/11/2026): solo la 1.ª página de cada listado, así que se suman búsquedas por tipo de mueble.
    "audio": ["/rubro/202/equipos-de-sonido"],  # 08/12/2026
    "muebles": ["/rubro/16/muebles", "/familia/353/mueble-de-cocina", "/buscar?s=ropero", "/buscar?s=sofa",
                "/buscar?s=living", "/buscar?s=comoda", "/buscar?s=escritorio", "/buscar?s=rack", "/buscar?s=silla",
                "/buscar?s=mesa", "/buscar?s=cabecera", "/buscar?s=placard"],
}

_PROD_RE = re.compile(r'href="(https?://[^"]+/producto/(\d+)/[^"?#]*)"')
_H1_RE = re.compile(r'<h1[^>]*product_title[^>]*>(.*?)</h1>', re.S)
_OG_TITLE_RE = re.compile(r'<meta property="og:title" content="(?:COD:\s*\d+\s*-\s*)?([^"]*)"')
_PRECIO_RE = re.compile(r'<meta property="product:price:amount" content="([\d.]+)"')
_CONTADO_RE = re.compile(r'CONTADO:\s*</p>\s*<p class="price[^"]*">\s*<span[^>]*>\s*Gs\.\s*([\d.]+)', re.S)
_PLANES_RE = re.compile(r'<select[^>]*id="planes"[^>]*>(.*?)</select>', re.S)
_OPT_RE = re.compile(r'(\d+)\s*cuotas\s*de\s*Gs\.\s*([\d.]+)')
_CODIGO_RE = re.compile(r'C[oó]digo del art[ií]culo</strong>:\s*([\w-]+)')
_MARCA_RE = re.compile(r'<a href="[^"]*/marca/\d+/[^"]*"\s*rel="tag">\s*([^<]+?)\s*</a>')
_IMG_RE = re.compile(r'<meta property="og:image" content="([^"]*)"')
_TAGS_RE = re.compile(r"<[^>]+>")


def _texto(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(_TAGS_RE.sub(" ", s))).strip()


def urls_listado(html: str) -> list[str]:
    """URLs de fichas de un listado (sin repetir, en orden)."""
    vistos, out = set(), []
    for url, cod in _PROD_RE.findall(html):
        if cod not in vistos:
            vistos.add(cod)
            out.append(url)
    return out


def parsear_producto(html: str, tienda: str, url: str, categoria: str | None = None) -> Oferta | None:
    precio = _PRECIO_RE.search(html) or _CONTADO_RE.search(html)
    titulo = _H1_RE.search(html) or _OG_TITLE_RE.search(html)
    if not (precio and titulo):
        return None
    contado = a_entero(precio.group(1))
    if not contado:
        return None
    planes = {}
    sel = _PLANES_RE.search(html)  # solo el select de la ficha, no las tarjetas de relacionados
    if sel:
        for n, monto in _OPT_RE.findall(sel.group(1)):
            if int(n) > 1:
                planes[int(n)] = PlanCuotas(int(n), a_entero(monto), "propia")
    cod = _CODIGO_RE.search(html)
    marca = _MARCA_RE.search(html)
    marca_txt = _texto(marca.group(1)) if marca else None
    img = _IMG_RE.search(html)
    m_url = re.search(r"/producto/(\d+)/", url)
    return Oferta(
        tienda=tienda,
        sku_tienda=cod.group(1) if cod else (m_url.group(1) if m_url else url),
        titulo=_texto(titulo.group(1)),
        url=url,
        precio_contado=contado,
        marca=marca_txt if marca_txt and marca_txt.upper() != "S/D" else None,
        categoria_tienda=categoria,
        imagen=img.group(1) if img else None,
        planes=sorted(planes.values(), key=lambda p: p.n_cuotas),
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    host = urlsplit(base).netloc
    vistos, n = set(), 0
    for cat in categorias:
        for ruta in LISTADOS.get(cat, []):
            if ruta.startswith("/buscar?s="):
                ruta = "/buscar?s=" + quote(ruta.split("=", 1)[1])
            try:
                urls = urls_listado(cliente.get(base + ruta))
            except Exception as e:
                print(f"  [{tienda}] error en {ruta}: {e}")
                continue
            for u in urls:
                if urlsplit(u).netloc != host or u in vistos:
                    continue
                vistos.add(u)
                try:
                    o = parsear_producto(cliente.get(u), tienda, u, cat)
                except Exception as e:
                    print(f"  [{tienda}] error en {u}: {e}")
                    continue
                if o:
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
