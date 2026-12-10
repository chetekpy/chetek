"""Qué productos publica el agente de redes cada día y en qué horario.

Reglas (diseño del 03/12/2026): 4 productos por día, al menos 2 "ganchos" (celulares y televisores atraen más que
la mayor diferencia de precio), sin dos de la misma categoría seguidos, solo productos en 2 o más tiendas y con stock,
y sin repetir un producto en 14 días. El Reel de las 19:00 lleva el mejor gancho.
06/12/2026: dentro de cada categoría se prefieren las opciones más accesibles (precio "desde" más bajo).
"""
import datetime as dt
from itertools import permutations

GANCHOS = ("celulares", "televisores")  # sumar "tecnologia" cuando el recolector tenga esa categoría
DIAS_SIN_REPETIR = 14
# 05/12: 4 productos por día, cada uno una vez (2 a la mañana y 2 a la tarde) = 4 publicaciones de producto.
FRANJAS_MANANA = ["10", "13"]
FRANJAS_TARDE = ["17", "20"]
FRANJAS = FRANJAS_MANANA + FRANJAS_TARDE
FRANJA_CARRUSEL = "13"
DIAS_CARRUSEL = (4,)  # viernes, cuando hay precios nuevos (antes martes y jueves)


def _rango(p: dict) -> tuple:
    precios = p.get("precios") or [0]
    return (-p["tiendas"], -(max(precios) - min(precios)), p["nombre"])


def _precio(p: dict) -> float:
    return p.get("desde") or min(p.get("precios") or [0])


def _puesto_por_precio(productos: list[dict]) -> dict[int, int]:
    """Puesto de cada producto dentro de su categoría, del más barato (0) al más caro."""
    por_cat: dict[str, list] = {}
    for p in productos:
        por_cat.setdefault(p["categoria"], []).append(p)
    puesto = {}
    for lista in por_cat.values():
        valores = sorted({_precio(p) for p in lista})
        for p in lista:
            puesto[id(p)] = valores.index(_precio(p))
    return puesto


def _por_accesible(lista: list[dict], extra=lambda p: ()) -> list[dict]:
    puesto = _puesto_por_precio(lista)
    return sorted(lista, key=lambda p: (*extra(p), puesto[id(p)], _rango(p)))


def _sin_seguidas(lista: list[dict]) -> bool:
    return all(a["categoria"] != b["categoria"] for a, b in zip(lista, lista[1:]))


def _candidatos(productos: list[dict], usados: dict[str, str], hoy: dt.date) -> list[dict]:
    def libre(p):
        f = usados.get(p["nombre"])
        dias = (hoy - dt.date.fromisoformat(f[:10])).days if f else None
        # Los anotados hoy mismo siguen libres: repetir la corrida del día da los mismos productos.
        return dias is None or dias == 0 or dias >= DIAS_SIN_REPETIR
    # Primero los que tienen cuotas (04/12: en Paraguay importa la cuota); después, los más accesibles de su categoría.
    return _por_accesible([p for p in productos if p["tiendas"] >= 2 and p["conStock"] and libre(p)],
                          extra=lambda p: (not p.get("cuota"),))


def _variado(ordenados: list[dict], n: int) -> list[dict]:
    """Los n primeros sin categoría repetida seguida (si no alcanza, completa igual)."""
    out, resto = [], list(ordenados)
    while resto and len(out) < n:
        p = next((x for x in resto if not out or x["categoria"] != out[-1]["categoria"]), resto[0])
        out.append(p)
        resto.remove(p)
    return out


def elegir_del_dia(productos: list[dict], usados: dict[str, str], hoy: dt.date, n: int = len(FRANJAS)) -> list[dict]:
    """Los 4 productos del día, ya ordenados por horario: el primero (10) es el mejor gancho."""
    cand = _candidatos(productos, usados, hoy)
    ganchos = [p for p in cand if p["categoria"] in GANCHOS]
    otros = [p for p in cand if p["categoria"] not in GANCHOS]
    # Tres ganchos y uno de otra categoría para variar; si falta de un lado, se completa con el otro.
    g = _variado(ganchos, max(n - 1, n - len(otros)))
    o = _variado(otros, n - len(g))
    g += [p for p in ganchos if p not in g][: n - len(g) - len(o)]
    elegidos = g + o
    if not elegidos:
        return []
    mejor = ganchos[0] if ganchos else elegidos[0]
    pos = 0
    validas = [list(x) for x in permutations(elegidos)
               if (len(x) <= pos or x[pos] is mejor) and _sin_seguidas(x)]
    if validas:
        return min(validas, key=lambda x: [_rango(p) for p in x])
    return elegidos


def elegir_carrusel(productos: list[dict], n: int = 8) -> list[dict]:
    cand = _por_accesible([p for p in productos if p["tiendas"] >= 2 and p["conStock"]])
    ganchos = [p for p in cand if p["categoria"] in GANCHOS]
    return _variado(ganchos + [p for p in cand if p not in ganchos], n)


def franjas_del_dia(elegidos: list[dict], hoy: dt.date, carrusel: list[dict] | None = None) -> list[dict]:
    piezas = [{"producto": p, "franja": f, "formato": "enlace"}  # 04/12: solo enlaces, son los que traen clics
              for p, f in zip(elegidos, FRANJAS)]
    if hoy.weekday() in DIAS_CARRUSEL and carrusel:
        piezas.append({"productos": carrusel, "franja": FRANJA_CARRUSEL, "formato": "carrusel"})
    return piezas
