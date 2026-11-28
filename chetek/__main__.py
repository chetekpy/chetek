"""CLI de Chetek.

  python -m chetek recolectar [--tiendas bristol,alex] [--categorias celulares,televisores] [--limite N]
  python -m chetek comparar   [--salida reporte]
"""
from __future__ import annotations

import argparse
import os
import time

from . import db
from .http import BloqueadoError, Cliente
from .match import agrupar
from .report import comparables, escribir_csv, escribir_html
from .tiendas import EXTRA, PROTOTIPO, TIENDAS


def recolectar(args) -> None:
    os.makedirs(os.path.dirname(args.db) or ".", exist_ok=True)
    con = db.conectar(args.db)
    cliente = Cliente(pausa=args.pausa)
    cats = args.categorias.split(",")
    for clave in args.tiendas.split(","):
        t = {**TIENDAS, **EXTRA}[clave]
        print(f"== {t['nombre']} ==")
        inicio, lote, n = time.time(), [], 0
        try:
            for o in t["recolector"](cliente, clave, t["base"], cats, args.limite):
                lote.append(o)
                n += 1
                if len(lote) >= 25:
                    db.guardar(con, lote)
                    lote = []
                    print(f"  {n} ofertas...")
        except BloqueadoError as e:
            print(f"  BLOQUEADO: {e}")
        except Exception as e:
            print(f"  ERROR: {e}")
        db.guardar(con, lote)
        print(f"  {n} ofertas en {time.time() - inicio:.0f}s")


def comparar(args) -> None:
    import glob
    rutas = sorted(glob.glob(args.db)) if "*" in args.db else [args.db]
    ofertas = [o for r in rutas for o in db.cargar(db.conectar(r))]
    grupos = agrupar(ofertas)
    comp = comparables(grupos)
    resumen = {}
    for o in ofertas:
        resumen[o.tienda] = resumen.get(o.tienda, 0) + 1
    resumen = {k: f"{v} productos recolectados" for k, v in resumen.items()}
    os.makedirs(args.salida, exist_ok=True)
    escribir_csv(comp, os.path.join(args.salida, "comparacion.csv"))
    escribir_html(comp, os.path.join(args.salida, "comparacion.html"), resumen)
    print(f"{len(ofertas)} ofertas, {len(grupos)} productos, {len(comp)} en 2+ tiendas -> {args.salida}/")


def main() -> None:
    p = argparse.ArgumentParser(prog="chetek")
    p.add_argument("--db", default="data/chetek.db")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("recolectar")
    r.add_argument("--tiendas", default=",".join(PROTOTIPO))
    r.add_argument("--categorias", default="celulares,televisores,heladeras,lavarropas,motos,sommiers")
    r.add_argument("--limite", type=int, default=None)
    r.add_argument("--pausa", type=float, default=1.5, help="segundos entre pedidos a la misma tienda")
    r.set_defaults(fn=recolectar)
    c = sub.add_parser("comparar")
    c.add_argument("--salida", default="reporte")
    c.set_defaults(fn=comparar)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
