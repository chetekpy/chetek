"""Avisa si una tienda perdió de golpe una categoría o una marca respecto de la recolección anterior.

El 22/12/2026 Electrojet entregó vacío el listado de Samsung, sin error, y nadie se enteró. Compara la foto de precios
de hoy con la anterior de la rama `datos`. Puede ser una baja real de la tienda: es un aviso para mirar, no frena nada.
Con las fotos del 15, 18 y 22/12/2026 dio 2 avisos la primera vez y 5 la segunda, entre ellos el de Electrojet.

Al rehacer la página se mira solo Tupi, que la PC lee después de la recolección. Se compara con la foto que había antes de
pisarla (la del mismo día, si ya tenía a Tupi): sin esto, una lectura mala de Tupi no se notaba nunca.

Uso (en GitHub):  python herramientas/avisar_bajas.py salida/historial antes [tupi]
"""
from __future__ import annotations

import csv
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chetek.normalize import atributos  # noqa: E402

MINIMO = 10  # con menos productos, unos pocos agotados ya parecen una caída
QUEDA_CATEGORIA = 0.65
QUEDA_MARCA = 0.5
SIN_MIRAR = {"otros", "accesorios"}  # no salen en la web


def contar(filas) -> Counter:
    """(tienda, título) -> cantidad por (tienda, categoría, marca); con categoría o marca vacías, los totales."""
    c: Counter = Counter()
    for tienda, titulo in filas:
        a = atributos(titulo)
        c[tienda, "", ""] += 1
        c[tienda, a.categoria, ""] += 1
        if a.marca:
            c[tienda, a.categoria, a.marca] += 1
    return c


def bajas(antes: Counter, hoy: Counter) -> list[str]:
    avisos, vistos = [], set()
    for (tienda, cat, marca), n in sorted(antes.items()):  # primero la tienda, después la categoría y al final la marca
        ahora = hoy[tienda, cat, marca]
        if n < MINIMO or (tienda, "") in vistos or (tienda, cat) in vistos or cat in SIN_MIRAR:
            continue
        if not cat:
            if not ahora:
                vistos.add((tienda, ""))
                avisos.append(f"{tienda}: sin productos (la vez anterior, {n})")
        elif ahora <= n * (QUEDA_MARCA if marca else QUEDA_CATEGORIA):
            if not marca:
                vistos.add((tienda, cat))
            avisos.append(f"{tienda}: {cat}{' ' + marca if marca else ''}, de {n} a {ahora}")
    return avisos


def leer(ruta: Path, tienda: str | None = None) -> Counter:
    with ruta.open(encoding="utf-8", newline="") as f:
        return contar((r["tienda"], r["titulo"]) for r in csv.DictReader(f) if tienda in (None, r["tienda"]))


def revisar(carpeta_hoy: Path, historial: Path, tienda: str | None = None) -> list[str]:
    """Con `tienda` (al rehacer): solo esa, contra la última foto que la tenga, incluida la de esa misma fecha."""
    hoy = max(carpeta_hoy.glob("*.csv"))
    if tienda:
        for ruta in sorted((r for r in historial.glob("*.csv") if r.stem <= hoy.stem), reverse=True):
            if antes := leer(ruta, tienda):
                return bajas(antes, leer(hoy, tienda))
        return []
    anteriores = [r for r in historial.glob("*.csv") if r.stem < hoy.stem]
    return bajas(leer(max(anteriores, key=lambda r: r.stem)), leer(hoy)) if anteriores else []


def main() -> None:
    tiendas = " ".join(sys.argv[3:]).split() or [None]  # "tupi megaelectronicos" al rehacer
    avisos = [a for t in tiendas for a in revisar(Path(sys.argv[1]), Path(sys.argv[2]), t)]
    for a in avisos:
        print(f"::warning title=Baja de golpe::{a}")
    if not avisos:
        print("Ninguna tienda bajó de golpe")
    if avisos and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("bajas=" + " | ".join(avisos) + "\n")


if __name__ == "__main__":
    main()
