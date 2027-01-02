"""Recolector para tiendas hechas por Porta Agencia Web
(Alex, Electroban, González Giménez por página de producto; Olier, Sueñolar, Koala, Mecal y Reimpex por su API de listado).

Dos fuentes posibles, con los mismos datos (precio, lista, stock, código de barras, cuotas):
- Página /producto/ID/slug -> componente <ficha-producto :skus="[...]"> (Alex, Electroban, González Giménez).
- Endpoint JSON /get-productos?page=N&categoria=ID que usa el propio catálogo del sitio (Olier, Sueñolar, Koala,
  que no publican sitemap). Los ID de categoría salen de los enlaces /categoria/ID/slug de la portada.
"""
from __future__ import annotations

import html as htmlmod
import json
import re
from typing import Iterator
from urllib.parse import urlsplit

from ..models import Oferta, PlanCuotas
from .base import SLUG_CATEGORIAS, a_entero, filtrar_por_categoria, locs

_FICHA_RE = re.compile(r"<ficha-producto\s(.*?)>", re.S)
_ATTR_RE = re.compile(r'([:\w-]+)="([^"]*)"')
_BRAND_RE = re.compile(r'<meta property="product:brand" content="([^"]+)"')
_CAT_LINK_RE = re.compile(r'/categoria/(\d+)/([a-z0-9-]+)')

# Slugs de categoría (no de producto) por categoría de Chetek
CAT_SLUGS = {
    "celulares": re.compile(r"^(celulares?|smartphones?)$"),
    "televisores": re.compile(r"^(televisores?|tv|smart-tv|tvs)$"),
    "heladeras": re.compile(r"^(heladeras?|refrigeracion)$"),
    "congeladores": re.compile(r"^(congeladores|freezer)$"),  # Olier 143 y 146 (16/12/2026)
    # Olier 163, 165, 166, 169, 172 y 173 (18/12/2026)
    "cocinas": re.compile(r"^(cocinas|encimeras|anafes|campanas|hornos(-electricos)?|lavavajillas|microondas)$"),
    # González Giménez 188-428, Olier 118-253, Electroban 324-702, Alex 64 (18/12/2026)
    "pequenos": re.compile(r"^(aspirado-y-limpieza|aspiradoras(-convencionales|-de-mano|-a-bateria|-robot)?|planchas(-secas|-a-vapor|-de-mano|-verticales)?|vaporizador(es)?|"
                           r"batidoras?(-planetarias)?|cafeteras(-con-capsulas|-personales)?|freidoras?(-con-aceite|-electricas)?|air-fryers?|"
                           r"sandwicheras(-y-wafleras)?|tostador(as|es)(-y-sandwicheras)?|exprimidor(es|as)|extractor(es)?-de-jugos?|hervidoras(-electricas)?|"
                           r"licuadoras(-multiprocesadores-y-mixer)?|mixer|multiprocesador(es)?|procesador(as|es)|ollas-electricas|"
                           r"pequenos-electrodomesticos)$"),
    "lavarropas": re.compile(r"^(lavarropas|lavado|lavado-y-secado)$"),
    # Alex 76, Electroban 303, González Giménez 127 y 248-250/493, Olier 87/90/91/198 (03/12/2026)
    "aires": re.compile(r"^(ventilacion|ventilador(es)?(-combinado|-de-(pie|techo|mesa|piso|pared))?|climatizadores|aires?-acondicionados?|acondicionadores-(de-aire|split-[a-z]+|portatiles)|aire-(split|piso-techo|cassette|portatil))$"),
    "motos": re.compile(r"^(motos|motocicletas|motonetas)$"),
    "sommiers": re.compile(r"^(sommiers?|juegos?-de-sommier|sommier-juego-completo|colchones|camas-y-colchones)$"),
    # Olier: "muebles" viene vacío en el listado; los productos están en las subcategorías (30/11/2026)
    # Olier 97/194/197 (08/12/2026)
    "audio": re.compile(r"^(audio|parlantes|equipos-de-sonido|auriculares|barras-de-sonido|minicomponentes)$"),
    "muebles": re.compile(r"^(muebles|muebles-de-cocina|escritorios|mesas-(de-comedor|de-luz|de-centro|laterales|bistro)|"
                          r"sillas-(de-comedor|decorativas|de-escritorio)|roperos|sofas|sofa-cama|"
                          r"dormitorio-(infantil|juvenil)|living|comedor)$"),
}


def _planes(cuotas) -> list[PlanCuotas]:
    planes = {}
    for c in cuotas or []:
        n = c.get("cuota") or c.get("cantidad")
        monto = c.get("monto_cuota")
        oferta = c.get("monto_oferta")
        if oferta and monto and 0 < oferta < monto:  # González Giménez: cuota promocional
            monto = oferta
        if n and monto:
            planes[int(n)] = PlanCuotas(int(n), int(monto), "propia")
    return sorted(planes.values(), key=lambda p: p.n_cuotas)


def sku_a_oferta(s: dict, tienda: str, url: str, marca=None, categoria=None) -> Oferta | None:
    contado = a_entero(s.get("getPrecio")) or a_entero(s.get("precio_oferta")) or a_entero(s.get("precio_retail"))
    if not contado:
        return None
    lista = max(a_entero(s.get("precio_lista")) or 0, a_entero(s.get("precio_retail")) or 0,
                a_entero(s.get("getPrecioAnterior")) or 0)
    cat = s.get("categoria") or {}
    prod = s.get("producto") or {}
    img = (s.get("imagenes_secundarias") or [None])[0] or s.get("primera_imagen")
    return Oferta(
        tienda=tienda,
        sku_tienda=str(s.get("codigo_articulo") or s.get("id")),
        titulo=re.sub(r"\s+", " ", s.get("nombre", "")).strip(),
        url=url or s.get("url_ver") or s.get("enlace") or "",
        precio_contado=contado,
        precio_lista=lista if lista > contado else None,
        marca=marca or ((prod.get("marca") or {}).get("nombre") if isinstance(prod.get("marca"), dict) else None),
        categoria_tienda=categoria or cat.get("nombre"),
        ean=s.get("codigo_barras") or s.get("ean") or None,
        # Koala no publica el stock en el listado: sin el dato, no se lo da por agotado
        en_stock=None if "existencia" not in s else (a_entero(s.get("existencia")) or 0) > 0,
        imagen=img if isinstance(img, str) else None,
        planes=_planes(s.get("cuotas")),
    )


_ADD_RE = re.compile(r"<add-to-cart-with-input\s(.*?)>", re.S)
_OG_TITLE_RE = re.compile(r'<meta property="og:title" content="([^"]*)"')
_H1_RE = re.compile(r'<h1[^>]*>\s*([^<]+?)\s*</h1>')


def _parsear_add_to_cart(html: str, tienda: str, url: str) -> Oferta | None:
    """Variante de Electroban: <add-to-cart-with-input precio=... v-bind:cuotas=...>."""
    m = _ADD_RE.search(html)
    # Algunas fichas traen og:title vacío (auriculares, 08/12/2026): entonces el nombre sale del <h1>
    t = _OG_TITLE_RE.search(html)
    if not (t and t.group(1).strip()):
        t = _H1_RE.search(html)
    if not m or not t:
        return None
    a = {k.split(":")[-1]: htmlmod.unescape(v) for k, v in _ATTR_RE.findall(m.group(1))}
    s = {"nombre": htmlmod.unescape(t.group(1)).strip(), "codigo_articulo": a.get("codigo_articulo"),
         "getPrecio": a.get("precio"), "getPrecioAnterior": a.get("precio-anterior"),
         "existencia": a.get("existencia"), "cuotas": json.loads(a.get("cuotas") or "[]")}
    b = _BRAND_RE.search(html)
    return sku_a_oferta(s, tienda, url, htmlmod.unescape(b.group(1)) if b else None)


def parsear_producto(html: str, tienda: str, url: str) -> Oferta | None:
    m = _FICHA_RE.search(html)
    if not m:
        return _parsear_add_to_cart(html, tienda, url)
    attrs = {k.lstrip(":"): htmlmod.unescape(v) for k, v in _ATTR_RE.findall(m.group(1))}
    if "skus" not in attrs:
        return None
    skus = json.loads(attrs["skus"])
    s = skus[0] if isinstance(skus, list) else skus
    b = _BRAND_RE.search(html)
    return sku_a_oferta(s, tienda, url, attrs.get("marca-nombre") or (htmlmod.unescape(b.group(1)) if b else None),
                        attrs.get("categoria-nombre"))


def _slug(u: str) -> str:
    m = re.search(r"/producto/\d+/(.+)$", urlsplit(u).path)
    return m.group(1) if m else ""


# Alex vende motos Star en una sección propia (/motos/ID). Las fichas se llaman solo "XRM 150" (sin "moto" ni marca),
# así que el filtro por nombre del sitemap no las encuentra: se leen del listado que usa esa sección. (30/11/2026)
MOTOS_CATEGORIA = {"alex": 97}


def oferta_moto(s: dict, tienda: str) -> Oferta | None:
    """Una moto del listado de motos: el nombre corto ("XRM 150") se completa con "Moto" + marca + cilindrada."""
    p = s.get("producto") or {}
    marca = re.sub(r"^moto\s*", "", ((p.get("marca") or {}).get("nombre") or ""), flags=re.I).strip().title() or None
    nombre = re.sub(r"\s+", " ", s.get("nombre", "")).strip()
    titulo = f"Moto {marca + ' ' if marca and marca.lower() not in nombre.lower() else ''}{nombre}"
    cc = re.search(r"(\d{2,4})\s*cc", p.get("titulo_pagina") or "", re.I)
    if cc and cc.group(1) not in nombre:
        titulo += f" {cc.group(1)}cc"
    return sku_a_oferta({**s, "nombre": titulo}, tienda, s.get("url_ver") or "", marca, "motos")


def recolectar_motos(cliente, tienda: str, base: str) -> Iterator[Oferta]:
    page, ultima = 1, 1
    while page <= ultima:
        d = cliente.get_json(f"{base}/catalogo/get-productos?page={page}&categoria={MOTOS_CATEGORIA[tienda]}",
                             headers={"X-Requested-With": "XMLHttpRequest"})
        pag = d["paginacion"]
        ultima = pag.get("last_page") or 1
        for s in pag.get("data") or []:
            o = oferta_moto(s, tienda)
            if o:
                yield o
        page += 1


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    """Modo sitemap + página de producto."""
    vistas: set[str] = set()
    if "motos" in categorias and tienda in MOTOS_CATEGORIA:
        try:
            for o in recolectar_motos(cliente, tienda, base):
                vistas.add(o.url)
                yield o
        except Exception as e:
            print(f"  [{tienda}] error en el listado de motos: {e}")
    urls = [u for u in filtrar_por_categoria(locs(cliente.get(base + "/sitemap.xml")), categorias, _slug) if u not in vistas]
    for u in urls[:limite]:
        try:
            o = parsear_producto(cliente.get(u), tienda, u)
        except Exception as e:
            print(f"  [{tienda}] error en {u}: {e}")
            continue
        if o:
            yield o


# Reimpex (motos Leopard, Maruti, QJMotor y Royal Enfield; 15/12/2026). No tiene sitemap: se lee el listado completo
# (256 artículos, 13 páginas) y se dejan solo las categorías de motos, sin accesorios ni indumentaria.
MOTOS_REIMPEX = {10, 11, 12, 13, 14}  # rutera, motoneta, todo terreno, tradicional, alta gamma
_ENTREGA_RE = re.compile(r"entrega\s+m[ií]nima\s+de\s+Gs\.?\s*(\d[\d.]*\d)", re.I)


def ofertas_reimpex(skus: list[dict], tienda: str) -> list[Oferta]:
    """Cada color es un artículo: se nombran por el modelo, así quedan juntos.

    Las Royal Enfield piden una entrega mínima además de las cuotas: su cuota no se puede comparar con las de otras
    tiendas, así que va como nota y no como plan. Algunos colores no traen la aclaración y la toman de su modelo.
    """
    def clave(s):
        return ((s.get("producto") or {}).get("marca") or {}).get("nombre"), s.get("modelo")

    motos = [s for s in skus if (s.get("producto") or {}).get("categoria_id") in MOTOS_REIMPEX]
    entregas = {}
    for s in motos:
        m = _ENTREGA_RE.search(s["producto"].get("resumen") or "")
        if m:
            entregas[clave(s)] = m.group(1)
    out = []
    for s in motos:
        marca = (clave(s)[0] or "").strip().title() or None
        nombre = s.get("nombre") or ""
        modelo = re.sub(r"\s*\([^)]*\)", "", s.get("modelo") or nombre)
        if marca:
            modelo = re.sub(rf"\b{re.escape(marca)}\b", "", modelo, flags=re.I)
        for version in ("DUAL", "PLUS"):  # el campo "modelo" no las distingue
            if re.search(rf"\b{version}\b", nombre) and version not in modelo:
                modelo += f" {version}"
        o = sku_a_oferta({**s, "nombre": f"Moto {marca or ''} {modelo}"}, tienda, s.get("url_ver") or "", marca, "motos")
        if not o:
            continue
        o.en_stock = None  # la tienda publica existencia 0 en todos: no informa el stock
        if "image_placeholder" in (o.imagen or ""):
            o.imagen = None
        entrega = entregas.get(clave(s))
        if entrega and o.planes:
            # sin el monto: la web toma cualquier "37 x Gs. ..." de este texto como una cuota común
            o.nota_cuotas = f"En cuotas, con entrega mínima de Gs. {entrega}"
            o.planes = []
        out.append(o)
    return out


def recolectar_reimpex(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    if "motos" not in categorias:
        return
    page, ultima, skus = 1, 1, {}
    while page <= ultima:
        pag = cliente.get_json(f"{base}/get-productos?page={page}")["paginacion"]
        ultima = pag.get("last_page") or 1
        skus.update({s["id"]: s for s in pag.get("data") or []})
        page += 1
    yield from ofertas_reimpex(list(skus.values()), tienda)[:limite]


# Tiendas chicas: su catálogo entero entra en /get-productos sin categoría (las categorías del menú vienen vacías
# en el listado). Se lee todo y se clasifica por el nombre. Sueñolar y Koala son fábricas: la marca es la de la
# fábrica si el nombre no dice otra. Sueñolar: 250 productos, Koala: 110 (30/11/2026).
# Mecal (mueblería, 586 productos, 30/11/2026): vende muchas marcas; la marca sale del menú /marca/ID/slug de la
# portada (marca_id del producto). Su "precio_lista" no se muestra en la web (la web solo muestra el contado y las
# cuotas), así que no se usa como precio "antes".
CATALOGO_COMPLETO = {"suenolar": "Sueñolar", "koala": "Koala", "mecal": None, "megared": None}  # Megared: 330 productos, 2/1/2027
SIN_PRECIO_LISTA = {"mecal"}
_MARCA_LINK_RE = re.compile(r'/marca/(\d+)/([a-z0-9-]+)')


def marcas_de_portada(html: str) -> dict[int, str]:
    """{marca_id: "Santos Andira"} desde los enlaces /marca/8/santos-andira del menú."""
    return {int(i): slug.replace("-", " ").title() for i, slug in _MARCA_LINK_RE.findall(html)}


def recolectar_catalogo(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    from ..normalize import detectar_categoria
    marcas: dict[int, str] = {}
    if CATALOGO_COMPLETO[tienda] is None:
        try:
            marcas = marcas_de_portada(cliente.get(base + "/"))
        except Exception as e:
            print(f"  [{tienda}] no se pudieron leer las marcas: {e}")
    page, ultima, n, vistos = 1, 1, 0, set()
    while page <= ultima:
        pag = cliente.get_json(f"{base}/get-productos?page={page}")["paginacion"]
        ultima = pag.get("last_page") or 1
        for s in pag.get("data") or []:
            if s.get("id") in vistos:
                continue
            vistos.add(s.get("id"))
            cat = detectar_categoria(s.get("nombre", ""), None)
            if cat not in categorias:
                continue
            o = sku_a_oferta(s, tienda, s.get("url_ver") or s.get("enlace") or "", None, cat)
            if o:
                mid = (s.get("producto") or {}).get("marca_id")
                o.marca = o.marca or marcas.get(int(mid) if mid else -1) or CATALOGO_COMPLETO[tienda]
                if tienda in SIN_PRECIO_LISTA:
                    anterior = a_entero(s.get("getPrecioAnterior")) or 0
                    o.precio_lista = anterior if anterior > o.precio_contado else None
                yield o
                n += 1
                if limite and n >= limite:
                    return
        page += 1


def recolectar_api(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    """Modo API de listado (sitios sin sitemap)."""
    if tienda in CATALOGO_COMPLETO:
        yield from recolectar_catalogo(cliente, tienda, base, categorias, limite)
        return
    portada = cliente.get(base + "/")
    cats = {}
    for cid, slug in _CAT_LINK_RE.findall(portada):
        for c in categorias:
            if CAT_SLUGS[c].match(slug):
                cats[cid] = c
    vistos, n = set(), 0
    for cid, cat in cats.items():
        page, ultima = 1, 1
        while page <= ultima:
            d = cliente.get_json(f"{base}/get-productos?page={page}&categoria={cid}")
            pag = d["paginacion"]
            ultima = pag.get("last_page") or 1
            for s in pag.get("data") or []:
                if s.get("id") in vistos:
                    continue
                vistos.add(s.get("id"))
                o = sku_a_oferta(s, tienda, s.get("url_ver") or s.get("enlace") or "", None, cat)
                # en el listado, solo productos de la categoría pedida (las categorías mezclan accesorios)
                if o and SLUG_CATEGORIAS[cat].match(_slug(o.url) or ""):
                    yield o
                    n += 1
                    if limite and n >= limite:
                        return
            page += 1
