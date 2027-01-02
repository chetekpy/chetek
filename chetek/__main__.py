"""CLI de Chetek.

  python -m chetek recolectar [--tiendas bristol,alex] [--categorias celulares,televisores] [--limite N]
  python -m chetek comparar   [--salida reporte]
  python -m chetek exportar   [--salida historial]   # foto semanal de precios en CSV
"""
from __future__ import annotations

import argparse
import os
import time

from . import db
from .http import BloqueadoError, Cliente, TopePedidosError
from .juegos import armar_juegos
from .match import agrupar
from .normalize import detectar_categoria
from .report import comparables, escribir_csv, escribir_html, escribir_no_reconocidos, exclusivas
from .tiendas import EXTRA, PROTOTIPO, TIENDAS


# Por debajo de esto no es el producto: es un error de la tienda (Electromuebles publicaba un lavarropas a 15.342, 2/1/2027)
# o un accesorio ("control para TV"). El más barato de verdad ese día: celular 360.000, tele 591.000, lavarropas 548.000.
PRECIO_MINIMO = {"heladeras": 150_000, "congeladores": 150_000, "lavarropas": 150_000, "televisores": 150_000, "celulares": 60_000}

PRECIO_MAXIMO = 300_000_000  # Nissei publicaba auriculares a 1.461.506.000 (1/1/2027); lo más caro de verdad, un horno industrial, 164 millones


def precio_creible(o) -> bool:
    return o.precio_contado <= PRECIO_MAXIMO and o.precio_contado >= PRECIO_MINIMO.get(detectar_categoria(o.titulo, o.categoria_tienda), 0)


def recolectar(args) -> None:
    os.makedirs(os.path.dirname(args.db) or ".", exist_ok=True)
    con = db.conectar(args.db)
    cliente = Cliente(pausa=args.pausa, max_pedidos=args.max_pedidos or None)
    cats = args.categorias.split(",")
    for clave in args.tiendas.split(","):
        t = {**TIENDAS, **EXTRA}[clave]
        print(f"== {t['nombre']} ==")
        inicio, lote, n = time.time(), [], 0
        try:
            for o in t["recolector"](cliente, clave, t["base"], cats, args.limite):
                if not precio_creible(o):
                    print(f"  precio imposible, no se guarda: {o.titulo} {o.precio_contado} {o.url}")
                    continue
                lote.append(o)
                n += 1
                if len(lote) >= 25:
                    db.guardar(con, lote)
                    lote = []
                    print(f"  {n} ofertas...")
        except BloqueadoError as e:
            print(f"  BLOQUEADO: {e}")
        except TopePedidosError as e:
            print(f"  TOPE: {e}")
        except Exception as e:
            print(f"  ERROR: {e}")
        db.guardar(con, lote)
        print(f"  {n} ofertas en {time.time() - inicio:.0f}s")


def comparar(args) -> None:
    ofertas = _cargar_todas(args.db)
    grupos = agrupar(ofertas + armar_juegos(ofertas))  # Koala: base + colchón (+ cabecera) contra el juego completo
    comp = comparables(grupos)
    resumen = {}
    for o in ofertas:
        resumen[o.tienda] = resumen.get(o.tienda, 0) + 1
    resumen = {k: f"{v} productos recolectados" for k, v in resumen.items()}
    os.makedirs(args.salida, exist_ok=True)
    escribir_csv(comp, os.path.join(args.salida, "comparacion.csv"))
    excl = exclusivas(grupos)
    escribir_csv(excl, os.path.join(args.salida, "exclusivas.csv"))  # sección "Solo en 1 tienda" de la web
    escribir_html(comp, os.path.join(args.salida, "comparacion.html"), resumen)
    escribir_info(os.path.join(args.salida, "info.json"), ofertas, comp, args.fecha, args.atrasadas)
    sin_reconocer = escribir_no_reconocidos(ofertas, os.path.join(args.salida, "no-reconocidos.csv"))
    from .collectors import chacomer
    chacomer.escribir_estado_enlaces(os.path.join(args.salida, "chacomer-enlaces.csv"), ofertas)
    print(f"{len(ofertas)} ofertas, {len(grupos)} productos, {len(comp)} en 2+ tiendas, "
          f"{len(excl)} solo en 1 tienda, {sin_reconocer} sin reconocer -> {args.salida}/")


def escribir_info(ruta: str, ofertas, comp, fecha: str | None = None, atrasadas: str | None = None) -> None:
    """Fecha y totales de la corrida, para la página web (muestra "precios del dd/mm/aaaa")."""
    import json
    from datetime import date
    info = {"fecha": fecha or date.today().isoformat(), "ofertas": len(ofertas), "productos_comparables": len(comp),
            "tiendas": sorted({o.tienda for o in ofertas})}
    if atrasadas and os.path.exists(atrasadas):  # tiendas que hoy no respondieron: {tienda: fecha de sus precios}
        with open(atrasadas, encoding="utf-8") as f:
            info["atrasadas"] = json.load(f)
    from .collectors import a_mano
    for t in info["tiendas"]:  # cargadas a mano: la fecha de la copia queda a la vista
        if a_mano.fecha(t):
            info.setdefault("atrasadas", {})[t] = a_mano.fecha(t)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False)


def _cargar_todas(ruta: str):
    import glob
    rutas = [r for parte in ruta.split(",") for r in (sorted(glob.glob(parte)) if "*" in parte else [parte])]
    return [o for r in rutas for o in db.cargar(db.conectar(r))]


def exportar(args) -> None:
    """Foto de precios del día: un CSV por semana que se acumula como historial."""
    import csv
    from datetime import date
    ofertas = _cargar_todas(args.db)
    os.makedirs(args.salida, exist_ok=True)
    ruta = os.path.join(args.salida, f"{args.fecha or date.today().isoformat()}.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tienda", "sku_tienda", "titulo", "marca", "contado", "precio_lista", "en_stock", "planes", "url"])
        for o in sorted(ofertas, key=lambda o: (o.tienda, o.sku_tienda)):
            planes = " ".join(f"{p.n_cuotas}x{p.monto_cuota}" for p in sorted(o.planes, key=lambda p: p.n_cuotas))
            w.writerow([o.tienda, o.sku_tienda, o.titulo, o.marca or "", "" if o.sin_contado else o.precio_contado, o.precio_lista or "",
                        "" if o.en_stock is None else int(o.en_stock), planes, o.url])
    print(f"{len(ofertas)} ofertas -> {ruta}")


def main() -> None:
    p = argparse.ArgumentParser(prog="chetek")
    p.add_argument("--db", default="data/chetek.db")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("recolectar")
    r.add_argument("--tiendas", default=",".join(PROTOTIPO))
    r.add_argument("--categorias", default="celulares,televisores,heladeras,congeladores,cocinas,pequenos,lavarropas,aires,motos,sommiers,muebles,audio")
    r.add_argument("--limite", type=int, default=None)
    r.add_argument("--pausa", type=float, default=3.0, help="segundos entre pedidos a la misma tienda (±30 %%)")
    r.add_argument("--max-pedidos", type=int, default=2500, help="tope de pedidos por tienda (0 = sin tope)")
    r.set_defaults(fn=recolectar)
    c = sub.add_parser("comparar")
    c.add_argument("--salida", default="reporte")
    c.add_argument("--fecha", default=None, help="fecha de los precios, AAAA-MM-DD (por defecto, hoy)")
    c.add_argument("--atrasadas", default=None, help="JSON de completar_tiendas.py: tiendas con precios de una lectura anterior")
    c.set_defaults(fn=comparar)
    e = sub.add_parser("exportar")
    e.add_argument("--salida", default="historial")
    e.add_argument("--fecha", default=None, help="AAAA-MM-DD (por defecto, hoy)")
    e.set_defaults(fn=exportar)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
