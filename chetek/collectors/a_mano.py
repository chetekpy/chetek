"""Tiendas que bloquean a los lectores automáticos: los precios los copia una persona (capturas) en chetek/a_mano/<tienda>.json.

La fecha de la copia se muestra en la página ("Tigo, al 29/12/2026"). Con más de 7 días la tienda se retira sola: como la
página se rehace los martes y viernes, no entra si cumpliría más de 7 días antes de la siguiente vez.
Para renovarla: cambiar los precios y la "fecha" del archivo. Agregado el 29/12/2026.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Iterator

from ..models import Oferta, PlanCuotas

CARPETA = Path(__file__).resolve().parent.parent / "a_mano"
DIAS = 7


def cargar(tienda: str) -> dict:
    return json.loads((CARPETA / f"{tienda}.json").read_text(encoding="utf-8"))


def fecha(tienda: str) -> str | None:
    """Fecha de la copia, o None si la tienda no se carga a mano."""
    return cargar(tienda)["fecha"] if (CARPETA / f"{tienda}.json").exists() else None


def vigente(copia: str, hoy: date | None = None) -> bool:
    hoy = hoy or date.today()
    proxima = next(d for d in (hoy + timedelta(days=i) for i in range(1, 8)) if d.weekday() in (1, 4))  # martes o viernes
    return (proxima - date.fromisoformat(copia)).days <= DIAS


def recolectar(cliente, tienda: str, base: str, categorias, limite: int | None = None) -> Iterator[Oferta]:
    datos = cargar(tienda)
    if not vigente(datos["fecha"]):
        print(f"  [{tienda}] la copia es del {datos['fecha']}: se retira hasta que se renueve")
        return
    if "celulares" not in categorias:
        return
    for p in datos["productos"][:limite]:
        # Sin contado publicado no se inventa uno: adentro va el total de las cuotas, y al escribir los reportes queda vacío.
        yield Oferta(tienda=tienda, sku_tienda=p["id"], titulo=p["titulo"], url=p.get("url") or base, precio_contado=p.get("contado") or p["cuotas"][0] * p["cuotas"][1],
                     aviso=None if p.get("contado") else "sincontado",
                     marca=p.get("marca"), categoria_tienda="celulares", planes=[PlanCuotas(*p["cuotas"])] if p.get("cuotas") else [])
