"""Recolector para Big Center (bigcenter.com.py): WordPress + WooCommerce, sobre todo muebles de oficina y hogar.

Revisado el 30/11/2026:
- La API pública de WooCommerce (/wp-json/...) responde 403: no se usa.
- robots.txt prohíbe /tienda/page/*, "perpage=", "filter_cat=" y la búsqueda, pero NO las páginas de categoría
  /categoria-producto/<ruta>/page/N/. Se recorren esas (16 productos por página).
- Cada tarjeta del listado trae nombre, enlace, precio (con <del>/<ins> si está en oferta), stock y las cuotas
  propias en un <select id="selecuotasID"> con opciones value="12x134557" (12 cuotas de Gs. 134.557).
- Se clasifica cada producto por su nombre (las categorías de la tienda mezclan soportes, congeladores, etc.).
"""
from __future__ import annotations

import html as htmlmod
import re
from typing import Iterator

from ..models import Oferta, PlanCuotas
from .base import a_entero

# Rutas de categoría de la tienda por categoría de Chetek
RUTAS = {
    "celulares": ["electronica-informatica/celular-tablet"],
    "televisores": ["electrodomesticos-del-hogar/televisores"],
    "heladeras": ["electrodomestico-de-cocina/heladera-congelador"],
    "congeladores": ["electrodomestico-de-cocina/heladera-congelador"],  # 16/12/2026
    "cocinas": ["electrodomestico-de-cocina/cocinas-extractor", "electrodomestico-de-cocina/horno-microondas"],  # 18/12/2026
    "ventiladores": ["electrodomesticos-del-hogar/aire-acondicionado"],  # 18/12/2026
    "limpieza": ["electrodomesticos-del-hogar", "electrodomestico-de-cocina/pequenos-electrodomesticos"],
    "pequenos": ["electrodomestico-de-cocina/pequenos-electrodomesticos"],  # 18/12/2026
    "lavarropas": ["electrodomesticos-del-hogar/lavarropa-secarropa"],
    "sommiers": ["dormitorio/somieres"],
    "aires": ["electrodomesticos-del-hogar/aire-acondicionado"],
    "audio": ["electronica-informatica/audio-y-sonido"],  # 08/12/2026
    "muebles": ["oficina", "dormitorio", "sala-star", "cocina-comedor", "jardin", "infantil"],
}

_TARJETA_RE = re.compile(r'<div class="column-item product\b(.*?)(?=<div class="column-item product\b|</main>|$)', re.S)
_ID_RE = re.compile(r'\bpost-(\d+)\b')
_TITULO_RE = re.compile(r'<h3 class="product-title">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_PRECIO_RE = re.compile(r'<span class="price">(.*?)</span>\s*(?:<div|$)', re.S)
_MONTO_RE = re.compile(r'(?:&nbsp;|\s| )([\d.]+)</bdi>')
_DEL_RE = re.compile(r'<del\b.*?</del>', re.S)
_CUOTA_RE = re.compile(r'<option value="(\d+)x(\d+)"')
_IMG_RE = re.compile(r'<img[^>]+src="([^"]+)"')


def _texto(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def parsear_tarjeta(t: str, tienda: str = "bigcenter") -> Oferta | None:
    m = _TITULO_RE.search(t)
    pm = _PRECIO_RE.search(t)
    if not m or not pm:
        return None
    url, titulo = m.group(1), _texto(m.group(2))
    bloque = pm.group(1)
    tachado = _DEL_RE.search(bloque)
    actual = _MONTO_RE.findall(_DEL_RE.sub("", bloque))
    precio = a_entero(actual[-1]) if actual else None
    if not precio:
        return None
    lista = a_entero(_MONTO_RE.findall(tachado.group(0))[-1]) if tachado and _MONTO_RE.findall(tachado.group(0)) else None
    planes = {int(n): PlanCuotas(int(n), int(c), "propia") for n, c in _CUOTA_RE.findall(t)}
    pid = _ID_RE.search(t[:400])
    img = _IMG_RE.search(t)
    clases = t[:400]
    return Oferta(
        tienda=tienda,
        sku_tienda=pid.group(1) if pid else url,
        titulo=titulo,
        url=url,
        precio_contado=precio,
        precio_lista=lista if lista and lista > precio else None,
        en_stock=False if "outofstock" in clases else (True if "instock" in clases else None),
        imagen=img.group(1) if img else None,
        planes=sorted(planes.values(), key=lambda p: p.n_cuotas),
    )


def tarjetas(html: str) -> list[str]:
    return [m.group(0) for m in _TARJETA_RE.finditer(html)]


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    vistos, n = set(), 0
    for cat in categorias:
        for ruta in RUTAS.get(cat, []):
            pagina = 1
            while pagina <= 80:
                url = f"{base}/categoria-producto/{ruta}/" + (f"page/{pagina}/" if pagina > 1 else "")
                try:
                    html = cliente.get(url)
                except Exception as e:  # la página siguiente a la última da 404
                    if pagina == 1:
                        print(f"  [{tienda}] error en {url}: {e}")
                    break
                ts = tarjetas(html)
                if not ts:
                    break
                for t in ts:
                    o = parsear_tarjeta(t, tienda)
                    if not o or o.url in vistos:
                        continue
                    # solo lo de la categoría que se está recorriendo (en "infantil" hay bicicletas, en
                    # "heladera-congelador" bases con ruedas, etc.)
                    if detectar_categoria(o.titulo, None) != cat:
                        continue
                    c = cat
                    vistos.add(o.url)
                    o.categoria_tienda = c
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
                if f"/page/{pagina + 1}/" not in html:
                    break
                pagina += 1
