"""Recolector para Chacomer (Magento con GraphQL cerrado).

Su robots.txt bloquea /media/ (donde están los sitemaps) y toda URL con "?" (paginación),
así que se usan solo las páginas de categoría permitidas (primera página, hasta 36 productos)
y las páginas de producto enlazadas. Cubre las motos Kenton/Yamaha y parte de electrodomésticos.

Para ir sumando productos sin salirse de lo permitido, cada semana también se vuelven a visitar
las fichas de Chacomer que aparecieron en las fotos semanales anteriores (rama `datos`,
historial/*.csv). Así, un producto que alguna vez salió en la primera página sigue en la comparación
aunque Chacomer lo haya movido a la página 2. Las fichas de producto (.html) sí están permitidas.

Página .html del producto:
- precio final y "precio habitual" en data-price-amount,
- código de modelo en data-product-sku (ej. DC44) y marca en meta product:brand,
- planes de cuotas propios en <select class="installments">.
"""
from __future__ import annotations

import csv
import html as htmlmod
import io
import subprocess
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import a_entero, filtrar_por_categoria

_FINAL_RE = re.compile(r'data-price-amount="(\d+)"\s+data-price-type="finalPrice"')
_OLD_RE = re.compile(r'data-price-amount="(\d+)"\s+data-price-type="oldPrice"')
_SKU_RE = re.compile(r'data-product-sku="([^"]+)"')
_BRAND_RE = re.compile(r'<meta property="product:brand" content="([^"]*)"')
_TITLE_RE = re.compile(r'<meta property="og:title" content="([^"]*)"')
_NAME_RE = re.compile(r'"pageName":"([^"]+)"')
_CAT_RE = re.compile(r'"item_category":"([^"]*)"')
_STOCK_RE = re.compile(r'"item_stock_status":"([^"]*)"')
_IMG_RE = re.compile(r'<meta property="og:image" content="([^"]*)"')
_INST_RE = re.compile(r'<select class="installments">(.*?)</select>', re.S)
_OPT_RE = re.compile(r'>\s*(\d+)\s*x\s*PYG\s*([\d.]+)\s*<')


def parsear_producto(html: str, tienda: str, url: str) -> Oferta | None:
    f = _FINAL_RE.search(html)
    if not f:
        return None
    contado = int(f.group(1))
    old = _OLD_RE.search(html)
    lista = int(old.group(1)) if old else None
    planes = []
    inst = _INST_RE.search(html)
    if inst:
        planes = sorted({int(n): PlanCuotas(int(n), a_entero(m), "propia") for n, m in _OPT_RE.findall(inst.group(1))}.values(),
                        key=lambda p: p.n_cuotas)
    nombre = _NAME_RE.search(html) or _TITLE_RE.search(html)
    sku = _SKU_RE.search(html)
    marca = _BRAND_RE.search(html)
    titulo = htmlmod.unescape(nombre.group(1)).encode().decode("unicode_escape", "ignore") if nombre else ""
    try:
        titulo = titulo.encode("latin-1").decode("utf-8")
    except UnicodeError:
        pass
    titulo = titulo.replace("\\/", "/")
    modelo = htmlmod.unescape(sku.group(1)) if sku else None
    # El SKU suele ser el código de modelo (ej. DC44); los códigos internos numéricos (5901383AN) no se agregan.
    if modelo and modelo.lower() not in titulo.lower() and not re.match(r"\d{5}", modelo):
        titulo = f"{titulo} {modelo}"  # el código de modelo ayuda al matching
    stock = _STOCK_RE.search(html)
    img = _IMG_RE.search(html)
    cat = _CAT_RE.search(html)
    return Oferta(
        tienda=tienda,
        sku_tienda=modelo or urlsplit(url).path,
        titulo=titulo.strip(),
        url=url,
        precio_contado=contado,
        precio_lista=lista if lista and lista > contado else None,
        marca=htmlmod.unescape(marca.group(1)) if marca else None,
        categoria_tienda=cat.group(1) if cat else None,
        en_stock=(stock.group(1) == "In stock") if stock else None,
        imagen=img.group(1) if img else None,
        planes=planes,
    )


def _slug(u: str) -> str:
    path = urlsplit(u).path.strip("/")
    return path[:-5] if path.endswith(".html") and "/" not in path else ""


# Páginas de categoría permitidas por robots.txt (sin "?"). Muestran hasta 36 productos cada una;
# la paginación (?p=2) está bloqueada, así que se cubre lo que aparece en la primera página.
PAGINAS_CATEGORIA = {
    "motos": ["/moto.html", "/moto/kenton.html", "/moto/yamaha.html", "/moto/electricas.html"],
    "heladeras": ["/hogar/electrodomesticos.html", "/"],
    "lavarropas": ["/hogar/electrodomesticos.html", "/"],
    "televisores": ["/hogar/electrodomesticos.html"],
}
_LINK_RE = re.compile(r'href="(https://www\.chacomer\.com\.py/[a-z0-9-]+\.html)"')


SEMANAS_HISTORIAL = 8  # un producto que no aparece en 8 fotos seguidas (ej. dado de baja) deja de visitarse


def urls_de_historial(csvs: list[str], tienda: str) -> set[str]:
    """URLs de producto de la tienda en las fotos semanales (texto de cada historial/*.csv)."""
    urls = set()
    for texto in csvs:
        for fila in csv.DictReader(io.StringIO(texto)):
            u = (fila.get("url") or "").strip()
            if fila.get("tienda") == tienda and _LINK_RE.fullmatch(f'href="{u}"'):
                urls.add(u)
    return urls


def _leer_historial(semanas: int = SEMANAS_HISTORIAL) -> list[str]:
    """Trae las últimas fotos semanales de la rama `datos` del propio repo (vía git). Si no se puede, nada."""
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True, timeout=120, check=True).stdout
    try:
        git("fetch", "--quiet", "--depth=1", "origin", "datos")
        nombres = sorted(n for n in git("ls-tree", "--name-only", "FETCH_HEAD", "historial/").split()
                         if n.endswith(".csv"))
        return [git("show", f"FETCH_HEAD:{n}") for n in nombres[-semanas:]]
    except Exception as e:
        print(f"  [chacomer] sin historial anterior ({type(e).__name__}); solo primeras páginas")
        return []


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None,
               historial: list[str] | None = None) -> Iterator[Oferta]:
    """Lee las páginas de categoría (permitidas), suma las fichas ya vistas otras semanas y visita cada una."""
    paginas = sorted({p for c in categorias for p in PAGINAS_CATEGORIA.get(c, [])})
    urls: set[str] = set()
    for p in paginas:
        try:
            urls |= set(filtrar_por_categoria(_LINK_RE.findall(cliente.get(base + p)), categorias, _slug))
        except Exception as e:
            print(f"  [{tienda}] categoría {p}: {e}")
    nuevas = len(urls)
    previas = urls_de_historial(_leer_historial() if historial is None else historial, tienda)
    urls |= set(filtrar_por_categoria(previas, categorias, _slug))
    print(f"  [{tienda}] {nuevas} productos en primeras páginas + {len(urls) - nuevas} de semanas anteriores")
    for u in sorted(urls)[:limite]:
        try:
            o = parsear_producto(cliente.get(u), tienda, u)
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o
