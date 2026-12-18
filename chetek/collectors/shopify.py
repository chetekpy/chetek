"""Recolector para tiendas Shopify (Inverfin, Go Home).

- Productos y contado: /collections/<handle>/products.json (JSON público).
- Cuotas: el HTML de la colección trae, por variante, un <select id="card__installments-<product_id>">
  con opciones value="18x19900000" (18 cuotas de Gs. 199.000,00).

Go Home (gohome.com.py, mueblería, 177 productos el 30/11/2026): se lee el catálogo entero de /products.json y se
clasifica por el nombre (sofás, sillones, camas, colchones, sommiers...). No publica cuotas en la web (paga con tarjeta
por Pagopar o al recibir): solo contado. Marca propia "Go Home".

Nota: a veces Cloudflare responde con un desafío anti-bot. No se intenta evadirlo:
se reporta como bloqueado y se reintenta en la próxima corrida (o desde otra conexión).
"""
from __future__ import annotations

import re
from typing import Iterator

from ..models import Oferta, PlanCuotas
from .base import a_entero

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
    if tienda in CATALOGO_COMPLETO:
        yield from recolectar_catalogo(cliente, tienda, base, categorias, limite)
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
CATALOGO_COMPLETO = {"gohome": "Go Home"}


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
            cat = detectar_categoria(p.get("title", ""), p.get("product_type"))
            if cat not in categorias:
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
