"""Recolector para tiendas WordPress + WooCommerce (Wilmar Center).

Usa la API pública de la propia tienda (Store API): /wp-json/wc/store/v1/products?category=ID
(hasta 100 productos por página; total de páginas en la cabecera X-WP-TotalPages, acá se sigue
pidiendo mientras la página venga llena).

Wilmar Center (29/11/2026):
- robots.txt solo prohíbe /wp-admin/, carpetas internas de WooCommerce y los enlaces "?add-to-cart=".
- Precio: se usa `prices.price`, que es el que muestra la ficha. `sale_price` a veces trae un valor
  más bajo que la ficha NO muestra (oferta programada), por eso no se usa.
- No publica cuotas en la web (la compra es por pedido de WhatsApp): solo precio contado.
- No vende motos ni sommiers, y los celulares están ocultos en la tienda online.

TecnoStore (29/12/2026, la tienda está en /v2):
- robots.txt permite leerla a los buscadores en general y prohíbe una lista de robots que entrenan inteligencia
  artificial; ChetekBot no está en esa lista ni entrena nada.
- Sus nombres no dicen el tipo ("SAMSUNG A17 128GB/4 NEGRO", "JBL GO 5"): se confía en la categoría de la tienda y se
  sacan los accesorios. Los iPhone SEMINUEVO no se guardan: Chetek compara productos nuevos.
- No publica el monto de las cuotas ("hasta 24 cuotas" con solicitud de crédito): solo contado.

Pirámide (29/12/2026): catálogo chico (unos 250 productos), se lee entero y se clasifica por el nombre. Solo contado.
GrandShop y Tecno Boutique (29/12/2026): igual que Pirámide. GrandShop publica el precio en efectivo o transferencia.
"""
from __future__ import annotations

import html as htmlmod
import re
from typing import Iterator

from ..models import Oferta
from .base import SLUG_CATEGORIAS, a_entero
from .fichas import con_cuotas

# Categorías de WooCommerce por categoría de Chetek, por tienda. Revisadas el 29/11/2026.
CATEGORIAS_WOO = {
    "wilmar": {
        "celulares": [18, 566],
        "televisores": [24, 572],
        "heladeras": [57],
        "congeladores": [64],  # 16/12/2026
        "cocinas": [62, 360, 361, 56, 371],  # cocinas, anafes, campanas, hornos y microondas, lavavajillas (18/12/2026)
        # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
        "pequenos": [369, 372, 413] + [51, 53, 77, 298, 354, 355, 356, 646],  # 18/12/2026
        "lavarropas": [54],
        "aires": [204] + [205],
        "audio": [52, 653, 344, 570],  # parlantes y minicomponentes, auriculares, barras, portátiles (08/12/2026)
        "muebles": [22],  # Muebles (living, comedor, dormitorio, cocina), 30/11/2026
    },
    "tecnostore": {  # 29/12/2026
        "celulares": [424],
        "televisores": [432, 554],
        "pequenos": [578, 604],  # freidoras y aspiradoras
        "aires": [613],
        "audio": [436],
    },
}

POR_PAGINA = 100

# Usados: no se comparan con el producto nuevo
USADO_RE = re.compile(r"\b(semi-?nuev[oa]|usad[oa]|reacondicionad[oa]|refurbished|swap|cpo|outlet)\b", re.I)
_AUDIO = r"auricular(es)?|soundbar|parlantes?|buds"
# Tiendas cuyo nombre no empieza con el tipo de producto: qué se saca de cada categoría
SIN_TIPO = {
    "tecnostore": {
        "celulares": re.compile(rf"\b({_AUDIO}|fundas?|cargador(es)?|cables?|laminas?|smart ?watch|tablet|pad)\b", re.I),
        "audio": re.compile(r"\b(microfonos?|cables?|fundas?|estuche|soporte|adaptador|echo show|pads?|ear ?pads?)\b", re.I),
        "pequenos": re.compile(r"\b(balanzas?|cepillo|filtro|repuesto|accesorios?)\b", re.I),
        "aires": re.compile(r"\b(soporte|control|kit)\b", re.I),
    },
}


def _entra(p: dict, tienda: str, cat: str) -> bool:
    """¿Es de verdad un producto de esa categoría? (las tiendas mezclan soportes, fundas, etc.)"""
    slug, nombre = p.get("slug") or "", _texto(p.get("name", ""))
    if slug.endswith("__trashed"):  # borrado en la tienda, pero la API lo sigue dando
        return False
    fuera = SIN_TIPO.get(tienda, {}).get(cat)
    if fuera:
        return not fuera.search(nombre) and not USADO_RE.search(nombre)
    return bool(SLUG_CATEGORIAS[cat].match(slug))


def _texto(s: str) -> str:
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


_AURICULAR_JBL = re.compile(r"\b(tune|live|wave|endurance|sense|vibe|quantum|soundgear|beam|jr\d+\w*|t\d{3}\w*|airpods|solo \d)\b", re.I)
_PARLANTE_JBL = re.compile(r"\b(party ?box|grip|flip|charge|xtreme|boombox|clip|pulse|go|play lamp)\b", re.I)


def titulo_tecnostore(nombre: str, cat: str | None, slugs: set[str]) -> str:
    """TecnoStore escribe a su manera; se deja como lo escriben las demás para poder comparar."""
    t = re.sub(r"\*", "", nombre)
    if cat == "celulares":
        t = re.sub(r"\b(\d{2,4}GB)/(\d{1,2})\b", r"\2/\1", t)  # "128GB/4" -> "4/128GB"
        # "homologado" es la garantía local; "c/chip+eSIM" es el modelo común (el que es solo eSIM dice "ESIM")
        t = re.sub(r"\s*\bHOMOLOGADO\b|\s*\bC/CHIP ?\+ ?ESIM\b", "", t, flags=re.I)
        t = re.sub(r"^PHONE\b", "IPHONE", t)
    elif cat == "audio":
        t = re.sub(r"\bPARTY BOX\b", "PARTYBOX", t, flags=re.I)
        t = re.sub(r"\bJBL T(\d{3})", r"JBL TUNE \1", t, flags=re.I)
        if not re.search(rf"\b({_AUDIO}|speaker|audifonos?|lentes)\b", t, re.I):
            es_auricular = bool(_AURICULAR_JBL.search(t)) or not _PARLANTE_JBL.search(t) and "auriculares" in slugs
            if es_auricular or "parlantes" in slugs or _PARLANTE_JBL.search(t):
                t = ("AURICULAR " if es_auricular else "PARLANTE ") + t
    return re.sub(r"\s+", " ", t).strip()


def producto_a_oferta(p: dict, tienda: str, categoria: str | None = None) -> Oferta | None:
    pr = p.get("prices") or {}
    precio = a_entero(pr.get("price"))
    if not precio:
        return None
    decimales = int(pr.get("currency_minor_unit") or 0)
    if decimales:  # guaraníes no usan decimales, pero por las dudas
        precio //= 10 ** decimales
    regular = a_entero(pr.get("regular_price")) or 0
    if decimales:
        regular //= 10 ** decimales
    marcas = p.get("brands") or []
    imgs = p.get("images") or []
    cats = p.get("categories") or []
    titulo = _texto(p.get("name", ""))
    if tienda == "tecnostore":
        titulo = titulo_tecnostore(titulo, categoria, {c.get("slug") for c in cats})
    return Oferta(
        tienda=tienda,
        sku_tienda=str(p.get("sku") or p.get("id")),
        titulo=titulo,
        url=p.get("permalink") or "",
        precio_contado=precio,
        precio_lista=regular if regular > precio else None,
        marca=marcas[0].get("name") if marcas else None,
        categoria_tienda=categoria or (cats[0].get("name") if cats else None),
        en_stock=bool(p.get("is_in_stock")),
        imagen=imgs[0].get("src") if imgs else None,
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    if tienda in CATALOGO_COMPLETO:
        ofertas = recolectar_catalogo(cliente, tienda, base, categorias, limite)
        yield from con_cuotas(cliente, ofertas) if tienda in CON_CUOTAS else ofertas
        return
    ids = CATEGORIAS_WOO.get(tienda, {})
    vistos, n = set(), 0
    for cat in categorias:
        for cid in ids.get(cat, []):
            pagina = 1
            while pagina <= 50:
                url = f"{base}/wp-json/wc/store/v1/products?category={cid}&per_page={POR_PAGINA}&page={pagina}"
                try:
                    lote = cliente.get_json(url)
                except Exception as e:
                    print(f"  [{tienda}] error en {url}: {e}")
                    break
                if not isinstance(lote, list):
                    break
                for p in lote:
                    if p.get("id") in vistos:
                        continue
                    if not _entra(p, tienda, cat):
                        continue
                    vistos.add(p.get("id"))
                    o = producto_a_oferta(p, tienda, cat)
                    if o:
                        yield o
                        n += 1
                        if limite and n >= limite:
                            return
                if len(lote) < POR_PAGINA:
                    break
                pagina += 1


CATALOGO_COMPLETO = {"piramide", "grandshop", "tecnoboutique", "electromuebles", "fazzil", "ibitec", "rincon", "fullhogar", "tioiphonero"}
# 2/1/2027. Las cuotas propias no vienen en la API: se abre la ficha de cada producto que comparamos (fichas.con_cuotas).
# Electromuebles las calcula aparte, al pedirlas, y Fazzil no las publica: solo contado.
CON_CUOTAS = {"ibitec", "rincon", "fullhogar", "tioiphonero"}
# Tecno Boutique vende insumos "para reparación de celulares": no son celulares
DE_TALLER_RE = re.compile(r"reparaci[oó]n|servicio t[eé]cnico|repuesto|desmontaje|apertura de pantalla", re.I)


def titulo_catalogo(p: dict, tienda: str) -> str | None:
    """El nombre para comparar, o None si no va. GrandShop y Tecno Boutique agregan texto después de " – " (el color o una
    frase de venta) y códigos en los celulares."""
    from .shopify import titulo_shopify
    nombre = _texto(p.get("name", ""))
    if tienda in ("piramide", "electromuebles", "fazzil", "ibitec", "fullhogar"):
        return None if re.match(r"combo\b", nombre, re.I) else nombre  # "combo TV + rack": no es el producto suelto
    nombre = re.split(r"\s+[–—]\s+", nombre)[0].replace("″", '"').replace("»", '"')
    if tienda == "tecnoboutique":
        # Es también un taller: mucho repuesto y herramienta. Sus iPhone son usados o "americanos" aunque no siempre lo
        # diga el nombre, y ganarían a los nuevos: no van.
        if re.search(r"iphone", nombre, re.I) or re.match(r"(plancha separador|ficha|base con|lavadora ultra|chromecast|mi tv stick)", nombre, re.I):
            return None
        if re.search(r"celular", nombre, re.I) and not re.match(r"celular\b", nombre, re.I):
            return None
    if re.search(r"\b(watch|ipad|tab|tablet|pad|mac\w*|buds|airpods|pencil|cargador|cable|adaptador|funda|case|capa|magsafe|airtag|smart ?band|band)\b", nombre, re.I):
        return nombre
    return titulo_shopify(nombre, "celulares")


def recolectar_catalogo(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    n = 0
    for pagina in range(1, 31):
        lote = cliente.get_json(f"{base}/wp-json/wc/store/v1/products?per_page={POR_PAGINA}&page={pagina}")
        for p in lote:
            nombre = titulo_catalogo(p, tienda)
            cat = detectar_categoria(nombre, None) if nombre else None
            # lo usado se mira en el nombre entero: Tío Iphonero lo escribe al final ("iPhone 16 Pro 512GB – Seminuevo")
            if cat not in categorias or USADO_RE.search(_texto(p.get("name", ""))) or DE_TALLER_RE.search(nombre):
                continue
            o = producto_a_oferta({**p, "name": nombre}, tienda, cat)
            if o:
                yield o
                n += 1
                if limite and n >= limite:
                    return
        if len(lote) < POR_PAGINA:
            break
