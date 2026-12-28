"""Juegos armados: tiendas que venden base, colchón y cabecera por separado (Koala, 03/12/2026).

Se suman las piezas de la misma línea y medida para poder compararlas con el juego completo que venden otras tiendas.
Solo se arma cuando la base es sin dudas de esa línea; la cabecera se suma si hay una de esa línea y ese ancho.
El juego armado se usa solo para comparar: no va al historial.
"""
from __future__ import annotations

import re

from .models import Oferta
from .normalize import atributos, limpiar

TIENDAS_POR_PIEZAS = ("koala",)
PREFIJO = "juego:"  # sku de un juego armado (no existe como producto en la tienda)
_NO_LINEA = {"cabecera", "tapizada", "koala", "base", "pt"}


def es_juego(o: Oferta) -> bool:
    return o.sku_tienda.startswith(PREFIJO)


def _linea(texto: str) -> frozenset:
    a = atributos(texto, "Koala")
    return frozenset(t for t in a.modelo_tokens if t not in _NO_LINEA and not t.isdigit())


def _lineas_base(titulo: str) -> list[frozenset]:
    """'Base Koala Top Plus / Top Visco 140x190' sirve para Top Plus y para Top Visco."""
    return [l for l in (_linea(parte) for parte in titulo.split("/")) if l]


def _anchos(titulo: str) -> set[str]:
    return set(re.findall(r"\b(\d{3})(?=\s*(?:cm)?\b|/)", limpiar(titulo)))


def _estado(piezas: list[Oferta]):
    if any(p.en_stock is False for p in piezas):
        return False
    return True if all(p.en_stock for p in piezas) else None


def armar_juegos(ofertas: list[Oferta]) -> list[Oferta]:
    out = []
    for tienda in TIENDAS_POR_PIEZAS:
        propias = [(o, atributos(o.titulo, o.marca, o.categoria_tienda)) for o in ofertas
                   if o.tienda == tienda and o.precio_contado and not es_juego(o)]
        bases = [(o, a.medida[: -len("-solo-base")]) for o, a in propias if (a.medida or "").endswith("-solo-base")]
        cabeceras = [o for o, _ in propias if limpiar(o.titulo).startswith("cabecera")]
        hechos = set()
        for c, a in propias:
            if not (a.medida or "").endswith("-solo-colchon"):
                continue
            med = a.medida[: -len("-solo-colchon")]
            linea = _linea(c.titulo)
            pt = "pt" in a.modelo_tokens
            if not linea or (linea, pt, med) in hechos:
                continue
            base = min((b for b, mb in bases if mb == med and linea in _lineas_base(b.titulo)),
                       key=lambda b: b.precio_contado, default=None)
            if base is None:
                continue
            ancho = med.split("x")[0]
            cab = min((k for k in cabeceras if _linea(k.titulo) == linea and ancho in _anchos(k.titulo)),
                      key=lambda k: k.precio_contado, default=None)
            piezas = [base, c] + ([cab] if cab else [])
            nombre = " ".join(sorted(linea)).title()
            titulo = (f"Sommier Koala {nombre}{' PT' if pt else ''} {med} "
                      + ("B+C+C (base + colchón + cabecera, por separado)" if cab else "B+C (base + colchón, por separado)"))
            hechos.add((linea, pt, med))
            out.append(Oferta(tienda, PREFIJO + "+".join(p.sku_tienda for p in piezas), titulo, c.url,
                              sum(p.precio_contado for p in piezas), marca=c.marca, categoria_tienda="sommiers",
                              en_stock=_estado(piezas), imagen=c.imagen,
                              aviso=next((p.aviso for p in piezas if p.aviso), None)))
    return out
