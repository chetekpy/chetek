"""Resumen por mes y tienda para mostrarle a cada tienda: toques a su enlace, en cuántas comparaciones aparece y en cuántas gana.

"Toques al enlace" son veces que alguien tocó el enlace de esa tienda en Chetek (una por producto y visita). No son
personas (la misma puede volver otro día) ni ventas (no sabemos si compró).

Los toques salen de la pestaña "Salidas" de la planilla: Archivo > Descargar > CSV, con esa pestaña abierta.
Las comparaciones salen de la última recolección del mes guardada en la rama `datos` (la foto a fin de mes, no un promedio).

Uso:  python herramientas/resumen_salidas.py Salidas.csv 2027-01 [--salida resumen.csv]
      python herramientas/resumen_salidas.py Salidas.csv 2027-01 --comparacion comparacion.csv   (sin usar git)
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chetek.tiendas import TIENDAS  # noqa: E402
from paginas_producto import cuota  # noqa: E402

COLUMNAS = ["Mes", "Tienda", "Toques al enlace", "Con la cuota más baja", "Con el contado más bajo",
            "Comparaciones donde aparece", "Gana en cuota", "Gana al contado", "Gana en algo"]


def toques(texto: str, mes: str) -> dict[str, Counter]:
    c: dict[str, Counter] = defaultdict(Counter)
    for f in csv.DictReader(io.StringIO(texto)):
        if f["Fecha"].startswith(mes + "-") and f["Tienda"] in TIENDAS:
            n = int(f["Toques al enlace"])
            c[f["Tienda"]]["toques"] += n
            c[f["Tienda"]]["cuota"] += n * (f["Era la cuota más baja"] == "Sí")
            c[f["Tienda"]]["contado"] += n * (f["Era el contado más bajo"] == "Sí")
    return c


def comparaciones(texto: str) -> dict[str, Counter]:
    """Con las mismas reglas que la web (web/datos.js): sin stock, outlet y últimas unidades no ganan; las cuotas con tarjeta
    de banco no compiten por la cuota más baja. Si empatan, ganan las dos."""
    grupos = defaultdict(list)
    for f in csv.DictReader(io.StringIO(texto)):
        grupos[f["grupo"]].append(f)
    c: dict[str, Counter] = defaultdict(Counter)
    for filas in grupos.values():
        con_stock = [f for f in filas if f["en_stock"] != "0" and f["contado"]]
        valen = [f for f in con_stock if not f["aviso"]] or con_stock
        contado = min((int(f["contado"]) for f in valen), default=None)
        mas_baja = min((q[1] for f in valen if (q := cuota(f))), default=None)
        for t in {f["tienda"] for f in filas}:
            c[t]["aparece"] += 1
            suyas = [f for f in valen if f["tienda"] == t]
            en_cuota = any((q := cuota(f)) and q[1] == mas_baja for f in suyas)
            al_contado = any(int(f["contado"]) == contado for f in suyas)
            c[t]["cuota"] += en_cuota
            c[t]["contado"] += al_contado
            c[t]["algo"] += en_cuota or al_contado
    return c


def resumen(salidas: str, comparacion: str, mes: str) -> list[list]:
    t, c = toques(salidas, mes), comparaciones(comparacion)
    filas = [[mes, TIENDAS[x]["nombre"] if x in TIENDAS else x, t[x]["toques"], t[x]["cuota"], t[x]["contado"],
              c[x]["aparece"], c[x]["cuota"], c[x]["contado"], c[x]["algo"]] for x in {*t, *c}]
    return sorted(filas, key=lambda f: (-f[2], -f[5], f[1]))


def comparacion_del_mes(mes: str) -> tuple[str, str]:
    """(CSV, fecha) de la última recolección guardada en ese mes en la rama `datos`."""
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", check=True, timeout=300).stdout
    a, m = map(int, mes.split("-"))
    siguiente = date(a + m // 12, m % 12 + 1, 1)
    git("fetch", "--quiet", "origin", "datos")
    # por la fecha del commit en hora de Paraguay
    c = git("log", "-1", "--format=%H %cs", f"--before={siguiente}T00:00:00-03:00", f"--since={mes}-01T00:00:00-03:00",
            "FETCH_HEAD", "--", "reporte/comparacion.csv").split()
    if not c:
        raise SystemExit(f"No hay ninguna recolección guardada en {mes}")
    return git("show", f"{c[0]}:reporte/comparacion.csv"), c[1]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("salidas", type=Path)
    ap.add_argument("mes", help="AAAA-MM")
    ap.add_argument("--comparacion", type=Path)
    ap.add_argument("--salida", type=Path)
    args = ap.parse_args()
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", args.mes):
        ap.error("el mes va como AAAA-MM")
    texto, cuando = (args.comparacion.read_text(encoding="utf-8"), args.comparacion.name) if args.comparacion else comparacion_del_mes(args.mes)
    filas = resumen(args.salidas.read_text(encoding="utf-8-sig"), texto, args.mes)
    if args.salida:
        with args.salida.open("w", newline="", encoding="utf-8-sig") as f:  # con BOM, para que Excel lea los acentos
            csv.writer(f).writerows([COLUMNAS, *filas])
    print(f"Comparaciones según la recolección: {cuando}")
    print("| " + " | ".join(COLUMNAS) + " |\n|" + "---|" * len(COLUMNAS))
    for f in filas:
        print("| " + " | ".join(map(str, f)) + " |")


if __name__ == "__main__":
    main()
