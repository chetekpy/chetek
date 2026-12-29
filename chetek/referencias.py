"""Catálogos oficiales de marca: llevan los títulos de cada tienda a un mismo modelo (03/12/2026).

Tokyo (catálogo de tokyo.com.py, de NGO, el importador; se baja con herramientas/referencia_tokyo.py): cada tienda
escribe distinto el mismo televisor ("TV TOKYO 32SMART TOKHF32 GOOGLE C/CROMEC", "Smart TV Tokyo 32" HD Google TV
Frameless") y el mismo lavarropas ("Cecilia Aut. 8KG C/F Inv. BL", "Cecilia Inverter 8 Kg Gris").

Un título de tienda se asigna a un modelo oficial si:
1. trae el código oficial o un pedazo largo de él ("TOKHF32G" dentro de "TVTOKHF32G5"); o
2. tiene la misma categoría y tamaño (pulgadas o kg) y sus rasgos (línea, panel, resolución, sistema...) caben en los
   del modelo oficial. Si caben en varios gana el más parecido; si empatan, no se asigna.
Heladeras solo por código: los litros y el nombre ("Magna 300" de 205 L) se mezclan entre tiendas.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

from .normalize import COLORES, _pulgadas, limpiar

CARPETA = Path(__file__).with_name("referencias")
CATEGORIAS = ("televisores", "lavarropas", "heladeras")

# Rasgos que separan modelos aunque el catálogo oficial no los use (otra línea, otro sistema)
EXTRA = {"televisores": {"android", "webos", "vidaa", "roku", "tizen", "oled", "qled", "hd", "fhd", "4k", "google"},
         "lavarropas": {"semiautomatica", "inverter", "touch", "slim", "next", "care", "viva", "cecilia", "iris"}}
# Si el modelo oficial lo tiene, la tienda tiene que decirlo (nadie vende un QLED sin decir QLED)
HAY_QUE_DECIRLO = {"qled", "touch", "slim"}
# Lo que unas tiendas dicen y otras no, sin cambiar de modelo
SUAVES = {"frameless", "chromecast", "5.0", "google", "inverter"}
NO_CUENTA = {"tokyo", "smart", "tv", "televisor", "led", "c", "con", "incluido", "integrado", "in", "de", "y", "para",
             "mod", "modelo", "lavarropas", "lavarropa", "lavasecarropas", "automatica", "automatico", "aut", "carga",
             "frontal", "sup", "superior", "f", "s", "lav", "cent", "heladera", "puertas", "puerta", "pulg", "pulgadas",
             "kg", "kgs", "k", "kls", "kilos", "l", "lt", "lts", "litros"}
SINONIMOS = ((r"\b(ultra hd|uhd)\b", "4k"), (r"\bfull hd\b", "fhd"), (r"\bc?(chrom|crom)\w*|\bchr\b", "chromecast"),
             (r"\bsemi\s*-?\s*aut\w*|\bsemiaut\w*|\bsemi\b", "semiautomatica"), (r"\binv(ert|erter)?\b", "inverter"),
             (r"\bclean\s*mas\b", "clean mas"), (r"(?<=[a-z])(?=\d{3,4}\s*rpm)", " "), (r"(\d{3,4})\s*r[pf]m\b", r"\1rpm"))  # "1000RFM" (Rubén Darío)
_CODIGO = re.compile(r"(?=[a-z0-9]*[a-z])(?=[a-z0-9]*\d)[a-z0-9]{4,}")


@dataclass
class Modelo:
    clave: str
    categoria: str
    tamano: Optional[float]
    rasgos: frozenset[str]
    codigo: str
    nombre: str


def _texto(titulo: str) -> str:
    t = limpiar(titulo)
    for pat, rep in SINONIMOS:
        t = re.sub(pat, rep, t)
    return re.sub(r"(?<!\d)\.|\.(?!\d)", " ", t)  # "6K.1000RPM", "AUT." (el punto de "5.0" queda)


def rasgos(titulo: str) -> frozenset[str]:
    out = set()
    for tok in re.split(r"[^a-z0-9.]+", _texto(titulo)):
        if tok == "4k":
            out.add(tok)
            continue
        if not tok or tok in COLORES or tok in NO_CUENTA or (re.fullmatch(r"\d+(\.\d+)?", tok) and tok != "5.0"):
            continue
        if re.fullmatch(r"\d+(?:\.\d+)?(kg|kgs|k|kls|kilos?|l|lt|lts|litros?|w|v|hz|mm)", tok):
            continue
        if _CODIGO.fullmatch(tok) and not re.fullmatch(r"\d{3,4}rpm|\dk", tok):
            continue  # códigos: van por el otro camino
        out.add(tok)
    return frozenset(out)


def _tamano(titulo: str, cat: str) -> Optional[float]:
    t = limpiar(titulo)
    if cat == "televisores":
        n = _pulgadas(t)
        return float(n) if n else None
    if cat == "lavarropas":  # con decimales: el Cecilia de 6,5 kg no es el de 6 kg
        m = re.search(r"\b(\d{1,2}(?:\.\d)?)\s*(?:kg|kgs|kilos?|kls|k)\b", t)
        return float(m.group(1)) if m else None
    return None


def _cat_oficial(categoria: str, nombre: str) -> Optional[str]:
    c, n = categoria.lower(), nombre.lower()
    if c in ("leds", "televisores"):
        return "televisores"
    if c.startswith("lavarropas") and "lavarropa" in n:
        return "lavarropas"
    if c.startswith("heladeras"):
        return "heladeras"
    return None


@lru_cache(maxsize=None)
def catalogo(marca: str) -> tuple[Modelo, ...]:
    ruta = CARPETA / f"{marca}.json"
    if not ruta.exists():
        return ()
    modelos = []
    for p in json.loads(ruta.read_text(encoding="utf-8")):
        cat = _cat_oficial(p["categoria"], p["nombre"])
        if cat and p["sku"]:
            codigo = re.sub(r"[^A-Z0-9]", "", p["sku"].upper())
            modelos.append(Modelo(codigo, cat, _tamano(p["nombre"], cat), rasgos(p["nombre"]), codigo, p["nombre"]))
    # El mismo modelo en otro color (CECIINV6B / CECIINV6G): una sola clave
    # En heladeras el número del código es el modelo (HETOKMAGNA300 y HETOKMAGNA360 son dos): no se juntan.
    primero: dict[tuple, str] = {}
    for m in modelos:
        numero = tuple(re.findall(r"\d+", m.codigo)) if m.categoria == "heladeras" else ()
        m.clave = primero.setdefault((m.categoria, m.tamano, m.rasgos, numero), m.clave)
    # El sitio repite algunos televisores con menos detalle ("Televisor LED 32″ HD Smart | Google Tv", T3560): si
    # caben en un solo modelo más detallado del mismo tamaño, son ese.
    for m in modelos:
        if m.categoria != "televisores" or m.rasgos & HAY_QUE_DECIRLO:
            continue
        mas = {n.clave for n in modelos if n.categoria == m.categoria and n.tamano == m.tamano and n.clave != m.clave
               and m.rasgos < n.rasgos and not n.rasgos & HAY_QUE_DECIRLO}
        if len(mas) == 1:
            viejo, nuevo = m.clave, mas.pop()
            for x in modelos:
                if x.clave == viejo:
                    x.clave = nuevo
    return tuple(modelos)


_ORDEN_TV = ("oled", "qled", "4k", "fhd", "hd", "google", "android", "webos")


def nombre(clave: str) -> Optional[str]:
    """'tokyo:TVTOKLE65KA4' -> 'TV Tokyo 65" QLED 4K Google' (para el título del grupo)."""
    marca, _, codigo = clave.partition(":")
    modelos = [m for m in catalogo(marca) if m.clave == codigo]
    if not modelos:
        return None
    m = max(modelos, key=lambda x: len(x.rasgos))
    rasgos_ = set().union(*(x.rasgos for x in modelos))
    tam = f"{m.tamano:g}".replace(".", ",") if m.tamano else ""
    if m.categoria == "televisores":
        partes = [p.upper() if p in ("oled", "qled", "4k", "fhd", "hd") else p.title() for p in _ORDEN_TV if p in rasgos_]
        return " ".join(["TV", marca.title(), f'{tam}"', *partes])
    if m.categoria == "lavarropas":
        orden = [p for p in _texto(m.nombre).split() if p in m.rasgos and p not in ("semiautomatica",)]
        orden = [p.upper() if p.endswith("rpm") else p.title() for p in dict.fromkeys(orden)]
        semi = " Semiautomático" if "semiautomatica" in m.rasgos else ""
        return " ".join([f"Lavarropas{semi}", marca.title(), *orden, f"{tam} kg"])
    return None


@lru_cache(maxsize=None)
def _lexico(marca: str, cat: str) -> frozenset[str]:
    return frozenset(r for m in catalogo(marca) if m.categoria == cat for r in m.rasgos) | EXTRA.get(cat, set())


def modelo_oficial(titulo: str, marca: Optional[str], cat: str) -> Optional[str]:
    """Clave del modelo oficial ("tokyo:TVTOKHF32G5") o None si no se puede decir con seguridad."""
    if not marca or cat not in CATEGORIAS:
        return None
    modelos = [m for m in catalogo(marca) if m.categoria == cat]
    if not modelos:
        return None
    tam = _tamano(titulo, cat)

    codigos = {tok.replace("-", "").upper() for tok in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", limpiar(titulo))}
    codigos = {c for c in codigos if len(c) >= 5 and _CODIGO.fullmatch(c.lower())}
    por_codigo = {m.clave for m in modelos for c in codigos
                  if (c == m.codigo or (len(c) >= 7 and c in m.codigo)) and (tam is None or m.tamano in (None, tam))}
    if por_codigo:
        return f"{marca}:{por_codigo.pop()}" if len(por_codigo) == 1 else None

    if cat == "heladeras" or tam is None:
        return None
    r = rasgos(titulo) & _lexico(marca, cat)
    if not r - SUAVES:
        return None  # "TV Tokyo 32 Smart": no alcanza para saber cuál
    puntaje: dict[str, int] = {}
    for m in modelos:
        if m.tamano == tam and (r - SUAVES) <= m.rasgos and not (m.rasgos & HAY_QUE_DECIRLO) - r:
            p = len(m.rasgos ^ r)
            puntaje[m.clave] = min(p, puntaje.get(m.clave, p))
    orden = sorted(puntaje.items(), key=lambda kv: kv[1])
    if not orden or (len(orden) > 1 and orden[0][1] == orden[1][1]):
        return None
    return f"{marca}:{orden[0][0]}"
