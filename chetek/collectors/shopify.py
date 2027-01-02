"""Recolector para tiendas Shopify (Inverfin, Go Home, XMarket, Artaza Hermanos).

- Productos y contado: /collections/<handle>/products.json (JSON público).
- Cuotas: el HTML de la colección trae, por variante, un <select id="card__installments-<product_id>">
  con opciones value="18x19900000" (18 cuotas de Gs. 199.000,00).

Go Home (gohome.com.py, mueblería, 177 productos el 30/11/2026): se lee el catálogo entero de /products.json y se
clasifica por el nombre (sofás, sillones, camas, colchones, sommiers...). No publica cuotas en la web (paga con tarjeta
por Pagopar o al recibir): solo contado. Marca propia "Go Home".

XMarket y Artaza Hermanos (29/12/2026): se leen las colecciones de cada categoría y se clasifica por el nombre. Solo entra
lo disponible (en Artaza, más de la mitad del catálogo figura agotado). El contado es el precio publicado; el 5 % menos de
XMarket pide un código al pagar y no se cuenta. Las cuotas de XMarket están solo en cada ficha: no se leen.

Nota: a veces Cloudflare responde con un desafío anti-bot. No se intenta evadirlo:
se reporta como bloqueado y se reintenta en la próxima corrida (o desde otra conexión).
"""
from __future__ import annotations

import re
from typing import Iterator

from ..models import Oferta, PlanCuotas
from .base import a_entero
from .fichas import con_cuotas

COLECCIONES = {"celulares": ["smartphones-1"], "televisores": ["televisores"], "heladeras": ["heladeras"],
               "congeladores": ["congeladores", "freezer"],  # 16/12/2026
               "cocinas": ["cocinas", "anafes", "hornos", "microondas", "campanac", "lavavajillas"],  # 18/12/2026
               # también aspiradoras y planchas; los ventiladores van en "aires" (18/12/2026)
               "pequenos": ["aspiradoras-1", "planchas"] + ["licuadoras", "mixer", "batidoras", "cafeteras", "extractores-y-exprimidores", "freidoras", "hervidoras",
                            "mixtera-grill-sandwichera", "tostadoras"],  # 18/12/2026
               "lavarropas": ["lavarropas"], "motos": ["motos"], "sommiers": ["sommier"], "aires": ["ventilador-de-pie", "ventilador-de-techo", "ventilador-de-industrial", "climatizacion"] + ["aires"],
               "muebles": ["muebles"], "audio": ["audio"]}  # Inverfin "audio" (380 productos, 08/12/2026)

_SELECT_RE = re.compile(r'id="card__installments-(\d+)"[^>]*>(.*?)</select>', re.S)
_OPT_RE = re.compile(r'value="(\d+)x(\d+)"')


def cuotas_desde_html(html: str) -> dict[str, list[PlanCuotas]]:
    out: dict[str, list[PlanCuotas]] = {}
    for vid, cuerpo in _SELECT_RE.findall(html):
        planes = {int(n): PlanCuotas(int(n), int(m) // 100, "propia") for n, m in _OPT_RE.findall(cuerpo)}
        if planes:
            out[vid] = sorted(planes.values(), key=lambda p: p.n_cuotas)
    return out


def producto_a_oferta(p: dict, tienda: str, base: str, categoria: str | None = None) -> Oferta | None:
    v = (p.get("variants") or [{}])[0]
    precio = a_entero(float(v["price"])) if v.get("price") else None
    if not precio:
        return None
    lista = a_entero(float(v["compare_at_price"])) if v.get("compare_at_price") else None
    tags = p.get("tags") or []
    return Oferta(
        tienda=tienda,
        sku_tienda=str(v.get("sku") or v.get("id") or p.get("id")),
        titulo=p.get("title", "").strip(),
        url=f"{base}/products/{p.get('handle')}",
        precio_contado=precio,
        precio_lista=lista if lista and lista > precio else None,
        marca=p.get("vendor"),
        categoria_tienda=categoria or p.get("product_type") or (tags[2] if len(tags) > 2 else None),
        en_stock=v.get("available"),
        imagen=((p.get("images") or [{}])[0]).get("src"),
    )


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    if tienda in POR_NOMBRE:
        yield from recolectar_por_nombre(cliente, tienda, base, categorias, limite)
        return
    if tienda in CATALOGO_COMPLETO:
        ofertas = recolectar_catalogo(cliente, tienda, base, categorias, limite)
        yield from con_cuotas(cliente, ofertas) if tienda == "casadaniela" else ofertas
        return
    n = 0
    for cat in categorias:
        for handle in COLECCIONES.get(cat, []):
            # 1) cuotas por variante, desde el HTML paginado de la colección
            cuotas: dict[str, list[PlanCuotas]] = {}
            page = 1
            while True:
                nuevas = cuotas_desde_html(cliente.get(f"{base}/collections/{handle}?page={page}"))
                if not nuevas or all(k in cuotas for k in nuevas):
                    break
                cuotas.update(nuevas)
                page += 1
                if limite and len(cuotas) >= limite:
                    break
            # 2) productos y contado, desde el JSON de la colección
            page = 1
            while True:
                prods = cliente.get_json(f"{base}/collections/{handle}/products.json?limit=250&page={page}")["products"]
                if not prods:
                    break
                for p in prods:
                    o = producto_a_oferta(p, tienda, base, cat)
                    if not o:
                        continue
                    v0 = (p.get("variants") or [{}])[0]
                    o.planes = cuotas.get(str(p.get("id"))) or cuotas.get(str(v0.get("id"))) or []
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
                page += 1


# Tiendas chicas con catálogo entero en /products.json: {tienda: marca propia}
# Casa Daniela y Syopar (2/1/2027) venden muchas marcas y ponen el nombre de la tienda como marca: queda vacía y sale del nombre.
CATALOGO_COMPLETO = {"gohome": "Go Home", "casadaniela": None, "syopar": None}


def recolectar_catalogo(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    n, page, vistos = 0, 1, set()
    while page <= 40:
        prods = cliente.get_json(f"{base}/products.json?limit=250&page={page}").get("products") or []
        if not prods:
            break
        for p in prods:
            if p.get("id") in vistos:
                continue
            vistos.add(p.get("id"))
            cat = detectar_categoria(p.get("title", ""), p.get("product_type") if tienda == "gohome" else None)
            if cat not in categorias or NO_NUEVO_RE.search(p.get("title", "")):
                continue
            o = producto_a_oferta(p, tienda, base, cat)
            if not o:
                continue
            # el "vendor" de Go Home es el nombre de la tienda escrito de varias formas: usar la marca propia
            o.marca = CATALOGO_COMPLETO[tienda]
            yield o
            n += 1
            if limite and n >= limite:
                return
        page += 1


# Tiendas con muchas otras cosas (perfumes, juguetes...): colecciones que interesan; la categoría sale del nombre
POR_NOMBRE = {
    "xmarket": ["celulares", "smart-tv-paraguay", "heladeras", "lavarropas", "aires-acondicionados", "ventiladores", "microondas-y-hornos",
                "cafeteras", "freidoras-de-aire", "licuadoras", "hogar-y-cocina", "parlantes", "auriculares"],
    "artaza": ["televisores", "heladeras", "congeladoras", "lavarropas-1", "lavasecarropas", "aires-acondicionados", "climatizadores-de-aire",
               "combati-el-calor", "celulares-samsung", "celulares-xiaomi", "celulares-honor", "iphones-apple", "celulares-1", "cocinas",
               "anafes-y-placas-electricas", "campanas-extractoras", "purificadores-de-cocina", "hornos-electricos", "microondas",
               "lavavajillas", "airfryer", "freidoras", "aspiradoras", "batidoras", "cafeteras", "creperas-y-waffleras", "exprimidoras",
               "extractores-de-jugo-jugueras", "hervidoras", "licuadoras", "mixers", "multiprocesadoras", "planchas", "sandwicheras",
               "tostadoras", "arroceras", "panificadoras", "pipoqueras", "molinillos-de-cafe", "camas-y-somiers", "ropero", "comoda",
               "escritorios-y-estaciones-de-trabajo", "auriculares", "parlantes", "equipos-de-sonido-minicomponentes",
               "soundbars-barras-de-sonido"],
}
NO_NUEVO_RE = re.compile(r"\b(swap|semi-?nuev[oa]|usad[oa]|reacondicionad[oa]|refurbished|cpo|outlet|activado)\b", re.I)
SOLO_110_RE = re.compile(r"\b1[12]\d ?v\b", re.I)


def recolectar_por_nombre(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    n, vistos = 0, set()
    for handle in POR_NOMBRE[tienda]:
        for page in range(1, 21):
            try:
                prods = cliente.get_json(f"{base}/collections/{handle}/products.json?limit=250&page={page}").get("products") or []
            except Exception as e:
                print(f"  [{tienda}] error en {handle} página {page}: {e}")
                break
            for p in prods:
                titulo = re.sub(r"\s+", " ", p.get("title") or "").strip()
                if p.get("id") in vistos or NO_NUEVO_RE.search(titulo + " " + " ".join(p.get("tags") or [])):
                    continue
                vistos.add(p.get("id"))
                cat = detectar_categoria(titulo_shopify(titulo, handle), None)
                hay = [v for v in p.get("variants") or [] if v.get("available") and float(v.get("price") or 0) > 0]
                if SOLO_110_RE.search(titulo) and not re.search(r"\b(220|bivolt)", titulo, re.I):
                    continue  # no anda en Paraguay (220 V): no se compara con el de acá
                if cat not in categorias or not hay or cat == "celulares" and _varias_memorias(titulo):
                    continue
                # los colores pueden tener distinto precio: vale el más bajo que se pueda comprar
                o = producto_a_oferta({**p, "title": titulo_shopify(titulo, handle),
                                       "variants": [min(hay, key=lambda v: float(v["price"]))]}, tienda, base, cat)
                yield o
                n += 1
                if limite and n >= limite:
                    return
            if len(prods) < 250:
                break


_SOBRA_CELULAR = re.compile(
    r"\([^)]*\)"                                     # colores
    r"|\b\d(\.\d+)?\""                              # pulgadas
    r"|\b(DS|LTE|NFC|\d+W)\b|\bSIM F[ií]sico \+ eSIM\b|-?\s*Garant[ií]a Global\b"
    r"|\b((HN|CH|LL|AJ|BE)/)?A\d{4}\b|\b(CH|LL|HN)/A\b"  # códigos de iPhone
    r"|\b(SM-)?[ASF]\d{3}[A-Z]?(/DS)?\b"                         # Samsung: "Galaxy A17 A175F"
    r"|\bXT\d{4}(-\d+)?\b|\bRMX\d+\b|\b[A-Z]{3}-[A-Z]{1,2}\d\b|\bTA-\d+\b|\s*\+\s*cargador\b", re.I)


def titulo_shopify(titulo: str, handle: str) -> str:
    """El nombre como lo escriben las demás tiendas, para poder compararlo. Solo cambian los celulares."""
    if "celulares" not in handle and "iphone" not in handle:
        return titulo
    # Artaza escribe muchos sin decir "celular" ("Samsung A27 5G 8/256GB")
    if re.match(r"(samsung|honor|poco|xiaomi|redmi|oukitel|tcl|motorola|oppo|iphone|apple)\b", titulo, re.I):
        titulo = "Celular " + titulo
    if not re.match(r"celular\b", titulo, re.I):
        return titulo
    return re.sub(r"[\s-]+$", "", re.sub(r"\s+", " ", _SOBRA_CELULAR.sub(" ", titulo)))


def _varias_memorias(titulo: str) -> bool:
    """"256GB - 512GB": un solo artículo con varias memorias; el precio más bajo no es el de todas."""
    return len(set(re.findall(r"\b(\d+ ?[GT]B)\b", titulo, re.I))) > 1
