"""Recolector para Mega Electrónicos (megaelectronicos.com.py). Agregada el 23/12/2026.

- /celular y /electroportatiles son listados con nombre, precio, precio tachado y stock en cada tarjeta (45 por página,
  `?page=N`): 14 páginas en vez de unas 600 fichas.
- Lo demás (televisores, audio, aires, cocinas) sale de las fichas /producto/<código>/<nombre>, elegidas por el nombre
  que trae la dirección en sitemap.xml. Cada ficha trae el precio por unidad en datos estructurados (ld+json); el
  "Mayorista desde 5 un." no está ahí y no se usa.
- Las categorías (/producto/categoria/...) y la portada muestran el desafío de Cloudflare: no se piden. Si cualquier
  otra página responde así, se corta la lectura y se avisa: no se intenta pasarlo.
- La tienda no deja entrar a GitHub (403 hasta en robots.txt, 23/12/2026): la lee la PC a la par de Tupi
  (herramientas/tupi_pc.py) y la sube a la rama `datos`. GitHub solo lee ese archivo; no le golpea la puerta a la tienda.
- Cuotas: solo con tarjeta de banco y sin monto por producto (/convenios). No se inventa: entra con precio al contado.

Queda afuera: reacondicionados (CPO, SWAP), cajas dañadas o abiertas y lo que anda solo con 110/127 V.
"""
from __future__ import annotations

import csv
import gzip
import html
import io
import json
import re
from datetime import date, timedelta
from typing import Iterator

from ..http import BloqueadoError
from ..models import Oferta
from ..normalize import atributos
from .base import a_entero
from .tupi import DIAS_VIGENCIA, leer_archivo_datos

ARCHIVO_DATOS = "megaelectronicos/precios.csv"
COLUMNAS = ["fecha", "codigo", "titulo", "enlace", "contado", "antes", "stock", "marca", "imagen"]

LISTADOS = ("celular", "electroportatiles")
MAX_PAGINAS = 30
NO_COMPARABLE_RE = re.compile(r"\b(cpo|swap|refurbished|reacondicionad[oa]|usad[oa]|vitrina|open box|cj fea|caja (fea|danada|dañada|abierta)|s/ ?lacre|lacre)\b", re.I)
# Primera palabra del nombre en la dirección: lo que puede entrar en nuestras categorías y no está en los listados
FICHA_RE = re.compile(r"(smart-tv|televisor|speaker|smart-speaker|parlante|caja-de-sonido|torre-de-sonido|soundbar|barra-de-sonido|"
                      r"home-theater|auricular(es)?|audifonos?|aire-acondicionado|ventilador|cocina|cooktop|anafe|horno|microondas|"
                      r"aspiradora|plancha|frigobar|heladera|congelador|freezer|lavarropas?|lavadora|lavavajillas)-")
NO_FICHA_RE = re.compile(r"para-(auto|unas|cabello)|automotriz|-libre-de|smart-speaker-amazon")


def _texto(h: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def solo_110(titulo: str) -> bool:
    """Anda solo con 110/127 V: en Paraguay (220 V) no es el mismo producto que el de las otras tiendas."""
    t = titulo.lower().replace("-", " ")
    return bool(re.search(r"\b1[12][07] ?v", t)) and not re.search(r"\bbivolt\b|\b2[234]0 ?v|\b220\b", t)


def limpiar_titulo(titulo: str) -> str:
    """Saca lo que las otras tiendas no dicen: pantalla y cámaras, NFC, voltaje, código interno y color del celular."""
    if re.match(r"(celular|cel|apple iphone)\b", titulo, re.I):
        titulo = re.sub(r"\s+-\s*[^-\d]*$", "", titulo)  # el color, siempre al final ("Pantone Alaskan Blue")
        titulo = re.sub(r"\b(?:SM-[A-Z]\d{3}\w*|XT\d{4}(?:-\d+)?|RMX\d{4}|[A-Z]{3}-[A-Z]{1,2}\d+\w*)\s", "", titulo)
    t = re.sub(r"\s+de \d(?:\.\d+)?\"\s*[\d+]+\s?MP(?:\s?/\s?[\d+]+\s?MP)?", "", titulo)
    t = re.sub(r"\bNFC\b|\bNano(?: SIM)? ?\+ ?eSIM\b|\((?:Anatel|Global)\)", "", t)
    t = re.sub(r"(?<=iPhone )(.*?)\bA\d{4}\b", r"\1", t)
    t = re.sub(r"\bBivolt\b|\b\d{3}(?: ?[-/] ?\d{3})? ?V\b", "", t, flags=re.I)
    t = re.sub(r"(?:\b\d{3} ?)?~? ?\b\d{2}(?: ?[/ ] ?\d{2})? ?Hz\b", "", t, flags=re.I)
    t = re.sub(r"\bde (?=\d+ ?[GT]B)", "", t)
    return re.sub(r"\s+", " ", t).strip(" -")


def _oferta(codigo, titulo, url, precio, lista=None, stock=True, marca=None, imagen=None) -> Oferta | None:
    if not (titulo and precio) or NO_COMPARABLE_RE.search(titulo) or solo_110(titulo):
        return None
    return Oferta(tienda="megaelectronicos", sku_tienda=codigo, titulo=limpiar_titulo(titulo), url=url, precio_contado=precio,
                  precio_lista=lista if lista and lista > precio else None, marca=marca, en_stock=stock, imagen=imagen, planes=[])


def parsear_listado(pagina: str) -> list[Oferta]:
    urls = {c: u for u, c in re.findall(r'href="(https://megaelectronicos\.com\.py/producto/(\d+)/[^"?#]+)"', pagina)}
    salida = []
    tarjetas = re.split(r"(?=Cód:\s*\d+)", pagina)
    for antes, t in zip(tarjetas, tarjetas[1:]):
        codigo = re.match(r"Cód:\s*(\d+)", t).group(1)
        titulo = re.search(r'class="p-title[^>]*>(.*?)</h3>', t, re.S)
        pie = re.search(r"product-card-price-col(.*?)product-card-actions", t, re.S)
        if not titulo or not pie or codigo not in urls:
            continue
        tachado = re.search(r"line-through[^>]*>\s*Gs\.\s*([\d.]+)", pie.group(1))
        precio = re.search(r"text-brand[^>]*>\s*Gs\.\s*([\d.]+)", pie.group(1))
        fotos = re.findall(r'src="(https://resource\.megaeletronicos\.com/uploads/Product/[^"]+)"', antes)  # va arriba del código
        o = _oferta(codigo, _texto(titulo.group(1)), urls[codigo], a_entero(precio.group(1)) if precio else None,
                    a_entero(tachado.group(1)) if tachado else None, "En stock" in t[:pie.start()],
                    imagen=fotos[-1] if fotos else None)
        if o:
            salida.append(o)
    return salida


def parsear_ficha(pagina: str) -> Oferta | None:
    for bloque in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", pagina, re.S):
        try:
            datos = json.loads(bloque)
        except ValueError:
            continue
        for d in datos.get("@graph", [datos]) if isinstance(datos, dict) else []:
            of = d.get("offers") if isinstance(d, dict) and d.get("@type") == "Product" else None
            if not isinstance(of, dict) or of.get("priceCurrency") != "PYG" or "NewCondition" not in of.get("itemCondition", "NewCondition"):
                continue
            return _oferta(str(d.get("sku")), _texto(d.get("name") or ""), of.get("url"), a_entero(float(of.get("price") or 0)),
                           stock="InStock" in of.get("availability", ""), marca=(d.get("brand") or {}).get("name"),
                           imagen=(d.get("image") or [None])[0])
    return None


def fichas(sitemap: str, categorias, vistos=()) -> list[str]:
    """Direcciones de productos que entran en nuestras categorías, según el nombre que traen."""
    salida = []
    for url, codigo, nombre in re.findall(r"<loc>(https://megaelectronicos\.com\.py/producto/(\d+)/([^<]+))</loc>", sitemap):
        titulo = nombre.replace("-", " ")
        if codigo not in vistos and FICHA_RE.match(nombre) and not NO_FICHA_RE.search(nombre) and not NO_COMPARABLE_RE.search(titulo) \
                and not solo_110(titulo) and (atributos(titulo).categoria in categorias or nombre.startswith("caja-de-sonido")):
            salida.append(url)
    return salida


def _bajar(cliente, url: str) -> str:
    # Sin comprimir, cada página pesa unos 850 KB; comprimida, 85.
    r = cliente._get_raw(url, headers={"Accept-Encoding": "gzip"})
    return (gzip.decompress(r) if r[:2] == b"\x1f\x8b" else r).decode("utf-8", "replace")


def recolectar_sitio(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    """Lee la tienda (desde la PC). Si bloquea, corta con BloqueadoError: una lectura a medias no se sube."""
    vistos: set[str] = set()
    n = 0
    for seccion in LISTADOS:
        for pag in range(1, MAX_PAGINAS + 1):
            pagina = _bajar(cliente, f"{base}/{seccion}" + (f"?page={pag}" if pag > 1 else ""))
            for o in parsear_listado(pagina):
                if o.sku_tienda in vistos or atributos(o.titulo).categoria not in categorias:
                    continue
                yield o
                n += 1
                if limite and n >= limite:
                    return
            vistos.update(re.findall(r"Cód:\s*(\d+)", pagina))
            if not re.search(rf"[?&;]page={pag + 1}\b", pagina):
                break
    for url in fichas(_bajar(cliente, f"{base}/sitemap.xml"), categorias, vistos):
        try:
            o = parsear_ficha(_bajar(cliente, url))
        except BloqueadoError:
            raise
        except Exception as e:  # una ficha caída no corta el resto
            print(f"  [{tienda}] error en {url}: {e}")
            continue
        if o and atributos(o.titulo, o.marca).categoria in categorias:
            yield o
            n += 1
            if limite and n >= limite:
                return


def a_texto(ofertas, fecha: date) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNAS)
    for o in ofertas:
        w.writerow([fecha.isoformat(), o.sku_tienda, o.titulo, o.url, o.precio_contado, o.precio_lista or "",
                    "si" if o.en_stock else "", o.marca or "", o.imagen or ""])
    return buf.getvalue()


def desde_texto(texto: str, tienda: str, hoy: date | None = None) -> list[Oferta]:
    """Lo que subió la PC -> Ofertas. Vale hasta DIAS_VIGENCIA días, como Tupi: un precio viejo no pasa por nuevo."""
    limite = (hoy or date.today()) - timedelta(days=DIAS_VIGENCIA)
    return [Oferta(tienda=tienda, sku_tienda=f["codigo"], titulo=f["titulo"], url=f["enlace"], precio_contado=int(f["contado"]),
                   precio_lista=int(f["antes"]) if f["antes"] else None, marca=f["marca"] or None,
                   en_stock=f["stock"] == "si", imagen=f["imagen"] or None, planes=[])
            for f in csv.DictReader(io.StringIO(texto)) if date.fromisoformat(f["fecha"]) >= limite]


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    """En GitHub: solo lo que subió la PC."""
    ofertas = [o for o in desde_texto(leer_archivo_datos(ARCHIVO_DATOS, tienda), tienda)
               if atributos(o.titulo, o.marca).categoria in categorias]
    print(f"  [{tienda}] {len(ofertas)} productos leídos desde la PC")
    yield from ofertas[:limite]
