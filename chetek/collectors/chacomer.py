"""Recolector para Chacomer (Magento con GraphQL cerrado).

Su robots.txt bloquea /media/ (donde están los sitemaps) y toda URL con "?" (paginación),
así que se usan solo las páginas de categoría permitidas (primera página, hasta 36 productos)
y las páginas de producto enlazadas. Cubre las motos Kenton/Yamaha y parte de electrodomésticos.

Para ir sumando productos sin salirse de lo permitido, cada semana también se vuelven a visitar
las fichas de Chacomer que aparecieron en las fotos semanales anteriores (rama `datos`,
historial/*.csv). Así, un producto que alguna vez salió en la primera página sigue en la comparación
aunque Chacomer lo haya movido a la página 2. Las fichas de producto (.html) sí están permitidas.

Además, Stefan pega a mano enlaces de productos en una planilla de Google ("Chetek - enlaces de
Chacomer", compartida como "cualquier persona con el enlace puede ver"). Cada recolección (martes y viernes) se leen esas
fichas y se publica reporte/chacomer-enlaces.csv con el estado de cada enlace, que la planilla
muestra en su columna B (para avisar si un enlace dejó de funcionar).

Página .html del producto:
- precio final y "precio habitual" en data-price-amount,
- código de modelo en data-product-sku (ej. DC44) y marca en meta product:brand,
- planes de cuotas propios en <select class="installments">.
"""
from __future__ import annotations

import csv
import html as htmlmod
import io
import os
import subprocess
import urllib.request
import re
from typing import Iterator
from urllib.parse import urlsplit, urlunsplit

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
    "congeladores": ["/hogar/electrodomesticos.html", "/"],  # 16/12/2026
    "cocinas": ["/hogar/electrodomesticos.html", "/"],  # 18/12/2026
    "ventiladores": ["/hogar/electrodomesticos.html", "/"],  # 18/12/2026
    "limpieza": ["/hogar/aspiradoras.html", "/hogar/electrodomesticos.html", "/"],
    "pequenos": ["/hogar/electrodomesticos.html", "/"],  # 18/12/2026
    "lavarropas": ["/hogar/electrodomesticos.html", "/"],
    "televisores": ["/hogar/electrodomesticos.html"],
    "aires": ["/hogar/electrodomesticos.html"],  # y los enlaces de la planilla
}
_LINK_RE = re.compile(r'href="(https://www\.chacomer\.com\.py/[a-z0-9-]+\.html)"')


SEMANAS_HISTORIAL = 16  # fotos (martes y viernes = ~8 semanas): un producto que no aparece en ellas (ej. dado de baja) deja de visitarse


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


# ID de la planilla de Stefan (está en su dirección: docs.google.com/spreadsheets/d/<ID>/edit).
PLANILLA_ID = "1dEDQ8bGvxXUczBZv_Qa7iUhi6TGGa91rsZjKOIEEj8M"


def planilla_url() -> str | None:
    pid = os.environ.get("CHETEK_PLANILLA_CHACOMER") or PLANILLA_ID
    return f"https://docs.google.com/spreadsheets/d/{pid}/export?format=csv" if pid else None


def normalizar_enlace(texto: str) -> str | None:
    """Enlace pegado a mano -> ficha de producto de Chacomer (sin '?…' ni '#…'), o None si no es una."""
    t = (texto or "").strip()
    if not t:
        return None
    if not t.startswith("http"):
        t = "https://" + t
    p = urlsplit(t)
    if p.netloc.lower() not in ("chacomer.com.py", "www.chacomer.com.py"):
        return None
    u = urlunsplit(("https", "www.chacomer.com.py", p.path, "", ""))
    return u if _LINK_RE.fullmatch(f'href="{u}"') else None


def enlaces_de_planilla(texto_csv: str) -> list[str]:
    """Columna A de la planilla (desde la fila 2), tal como la pegó Stefan."""
    filas = list(csv.reader(io.StringIO(texto_csv)))
    return [f[0].strip() for f in filas[1:] if f and f[0].strip()]


def leer_planilla() -> list[str]:
    url = planilla_url()
    if not url:
        return []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ChetekBot/0.1"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return enlaces_de_planilla(r.read().decode("utf-8", "replace"))
    except Exception as e:
        print(f"  [chacomer] no se pudo leer la planilla de enlaces ({type(e).__name__})")
        return []


def estado_enlaces(enlaces: list[str], ofertas) -> list[tuple[str, str]]:
    """(enlace como lo pegó Stefan, estado) para mostrar en la planilla."""
    vistas = {o.url: o for o in ofertas if o.tienda == "chacomer"}
    out = []
    for e in enlaces:
        u = normalizar_enlace(e)
        if not u:
            estado = "No es un enlace de producto de Chacomer"
        elif not vistas:
            estado = "Sin revisar esta semana (Chacomer no respondió)"
        elif u in vistas:
            o = vistas[u]
            estado = f"OK: {o.titulo}" + ("" if o.en_stock is not False else " (sin stock)")
        else:
            estado = "No funciona: el producto ya no está o el enlace está mal"
        out.append((e, estado))
    return out


def escribir_estado_enlaces(ruta: str, ofertas, enlaces: list[str] | None = None) -> None:
    enlaces = leer_planilla() if enlaces is None else enlaces
    if not enlaces:
        return
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["enlace", "estado"])
        w.writerows(estado_enlaces(enlaces, ofertas))
    print(f"{len(enlaces)} enlaces de la planilla de Chacomer -> {ruta}")


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None,
               historial: list[str] | None = None, planilla: list[str] | None = None) -> Iterator[Oferta]:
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
    antes = len(urls)
    # Los enlaces que Stefan eligió a mano entran sin filtrar por categoría.
    urls |= {u for u in map(normalizar_enlace, leer_planilla() if planilla is None else planilla) if u}
    print(f"  [{tienda}] {nuevas} productos en primeras páginas + {antes - nuevas} de semanas anteriores"
          f" + {len(urls) - antes} de la planilla")
    for u in sorted(urls)[:limite]:
        try:
            o = parsear_producto(cliente.get(u), tienda, u)
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o
