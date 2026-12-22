"""Recolector para Electrojet (sitio Next.js propio).

Fuente: los listados /categorias/<slug> (traen todos los productos de la categoría en una sola
página) -> /producto/<slug>. Hasta el 29/11/2026 el sitemap.xml listaba los productos; desde
entonces solo tiene páginas institucionales, así que se usa como fuente extra por si vuelve. El HTML renderizado trae "Precio contado",
el precio tachado (lista) y un <select aria-label="Cantidad de cuotas"> con "N× Gs. X".
"""
from __future__ import annotations

import html as htmlmod
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import a_entero, filtrar_por_categoria, locs

_TITLE_RE = re.compile(r'<meta property="og:title" content="([^"]*)"')
_IMG_RE = re.compile(r'<meta property="og:image" content="([^"]*)"')
_CONTADO_RE = re.compile(r'Precio contado</p>.*?Gs\.\s*(?:<!-- -->)?([\d.]+)</span>(?:<span[^>]*line-through[^>]*>Gs\.\s*(?:<!-- -->)?([\d.]+))?', re.S)
_SELECT_RE = re.compile(r'aria-label="Cantidad de cuotas"[^>]*>(.*?)</select>', re.S)
_OPT_RE = re.compile(r'<option value="(\d+)">\d+(?:<!-- -->)?×\s*Gs\.\s*(?:<!-- -->)?([\d.]+)</option>')


def parsear_producto(html: str, tienda: str, url: str) -> Oferta | None:
    m = _CONTADO_RE.search(html)
    t = _TITLE_RE.search(html)
    if not m or not t:
        return None
    contado = a_entero(m.group(1))
    lista = a_entero(m.group(2)) if m.group(2) else None
    planes = []
    s = _SELECT_RE.search(html)
    if s:
        planes = sorted({int(n): PlanCuotas(int(n), a_entero(v), "propia") for n, v in _OPT_RE.findall(s.group(1))}.values(),
                        key=lambda p: p.n_cuotas)
    img = _IMG_RE.search(html)
    return Oferta(
        tienda=tienda,
        sku_tienda=urlsplit(url).path.rsplit("/", 1)[-1],
        titulo=htmlmod.unescape(t.group(1)).strip(),
        url=url,
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        en_stock="NO DISPONIBLE" not in html[: m.start() + 4000],
        imagen=img.group(1) if img else None,
        planes=planes,
    )


def _slug(u: str) -> str:
    path = urlsplit(u).path
    return path.split("/producto/", 1)[1] if "/producto/" in path else ""


# Listados por categoría de Chetek (slugs de /categorias/<slug>), revisados el 29/11/2026.
# Celulares, motos y sommiers se listan por subcategoría (marca, cilindrada o medida).
LISTADOS = {
    "celulares": ["apple", "samsung", "xiaomi", "honor", "huawei", "tecno", "nokia", "unnecto",
                  "marca-de-celulares-de-grandes-prestaciones-a-precios-muy-competitivos"],
    "televisores": ["televisores"],
    "heladeras": ["heladeras"],
    "congeladores": ["congeladores"],  # 16/12/2026
    "cocinas": ["cocinas", "microondas", "lavavajillas", "hornos-elctricos", "campanas-de-cocina", "placas-de-cocinas", "empotrables-de-cocina"],
    # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
    "pequenos": ["aspiradoras-para-el-hogar", "planchas"] + ["licuadoras", "batidoras", "amasadoras", "cafeteras-elctricas", "freidoras", "freidoras-de-aire", "productos-pequeos-de-cocina"],  # 18/12/2026
    "aires": ["ventiladores", "ventiladores-industriales"] + ["acond-de-aire-tipo-pared"],
    "lavarropas": ["lavarropas", "lavasecarropas"],
    "motos": ["motonetas", "motos-de-125-cc-a-250-cc", "motos-cargo", "motos-trail"],
    "sommiers": ["sommier-100-x-190", "sommier-120-x-190", "sommier-140-x-190", "sommier-160-x-200",
                 "sommier-180-x-200", "sommier-200-x-200", "colchones-con-resortes", "colchones-de-espuma"],
    "muebles": ["muebles-de-sala-racks-paneles-cristaleros", "racks-de-tv", "cabeceras", "muebles-de-dormitorios",
                "muebles-de-cocina", "muebles-de-oficina", "muebles-usos-varios", "sillas-decorativas",
                "sillas-de-oficina", "juegos-de-sillas-y-mesa", "muebles-para-bebs-y-cunas"],  # 30/11/2026
}
_PROD_HREF_RE = re.compile(r'href="(/producto/[^"?#]+)"')


def urls_listado(html: str, base: str) -> list[str]:
    vistos, out = set(), []
    for ruta in _PROD_HREF_RE.findall(html):
        if ruta not in vistos:
            vistos.add(ruta)
            out.append(base + ruta)
    return out


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    urls: list[str] = []

    def leer(slugs: list[str]) -> list[str]:
        """Suma los productos de cada listado; devuelve los que vinieron vacíos o con error."""
        vacios = []
        for slug in slugs:
            nuevas = []
            try:
                nuevas = urls_listado(cliente.get(f"{base}/categorias/{slug}"), base)
            except Exception as e:
                print(f"  [{tienda}] error en la categoría {slug}: {e}")
            urls.extend(u for u in nuevas if u not in urls)
            if not nuevas:
                vacios.append(slug)
        return vacios

    # El 22/12/2026 el listado de Samsung vino vacío y sin error: los vacíos se leen otra vez al final, minutos después
    vacios = leer([slug for cat in categorias for slug in LISTADOS.get(cat, [])])
    for slug in leer(vacios):
        print(f"  [{tienda}] AVISO: {slug} sin productos en las dos lecturas")
    try:  # el sitemap ya no trae productos, pero si vuelve a traerlos se suman
        urls += [u for u in filtrar_por_categoria(locs(cliente.get(base + "/sitemap.xml")), categorias, _slug)
                 if u not in urls]
    except Exception as e:
        print(f"  [{tienda}] error en el sitemap: {e}")
    if not urls:
        print(f"  [{tienda}] AVISO: no se encontró ningún producto (¿cambió la web?)")
    for u in urls[:limite]:
        try:
            o = parsear_producto(cliente.get(u), tienda, u)
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o
