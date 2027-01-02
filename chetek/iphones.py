"""Qué iPhone es exactamente, para que el mismo equipo no quede repartido en varias comparaciones. Hecho el 2/1/2027.

Cada tienda agrega al nombre lo que quiere: color, número de modelo (A3473), código de venta (MJW44LL/A), "GAR GLOBAL", la pantalla.
Eso no cambia el equipo. Lo que sí lo cambia, y nunca se junta: el modelo, la capacidad (la pone atributos), si lleva chip o es solo
eSIM, y si es nuevo o no (CPO, SWAP, activado).

Chip o eSIM, en este orden:
1. El número de modelo de Apple (A3473) o el país del código de venta (LL = Estados Unidos). Tabla y países de
   https://support.apple.com/es-lamr/108044, leída el 2/1/2027.
2. Lo que dice el título ("eSIM", "SIM card", "nano-SIM").
3. Si nada lo dice, queda aparte, sin suponer. Si el número y el título se contradicen, no se junta con ninguno.
Los modelos hasta el 13 llevan todos chip, y Air y Duo son todos solo eSIM: no se distingue.
"""
from __future__ import annotations

import re

ESIM, CHIP, CHINO = "esim", "con chip", "dos chips"

# Números de modelo de Apple por equipo: Estados Unidos, grupo de Canadá/Japón/México/Golfo, China, resto del mundo
_MODELOS = {
    "14": ("A2649", "A2881", "A2884", "A2882 A2883"), "14 plus": ("A2632", "A2885", "A2888", "A2886 A2887"),
    "14 pro": ("A2650", "A2889", "A2892", "A2890 A2891"), "14 pro max": ("A2651", "A2893", "A2896", "A2894 A2895"),
    "15": ("A2846", "A3089", "A3092", "A3090"), "15 plus": ("A2847", "A3093", "A3096", "A3094"),
    "15 pro": ("A2848", "A3101", "A3104", "A3102"), "15 pro max": ("A2849", "A3105", "A3108", "A3106"),
    "16": ("A3081", "A3286", "A3288", "A3287"), "16 plus": ("A3082", "A3289", "A3291", "A3290"),
    "16 pro": ("A3083", "A3292", "A3294", "A3293"), "16 pro max": ("A3084", "A3295", "A3297", "A3296"),
    "16e": ("A3212", "A3408", "A3410", "A3409"),
    "17": ("A3258", "A3519", "A3521", "A3520"), "17 pro": ("A3256", "A3522", "A3524", "A3523"),
    "17 pro max": ("A3257", "A3525", "A3527", "A3526"), "17e": ("A3575", "A3575", "A3635", "A3634"),
    "18 pro": ("A3472", "A3713", "A3715", "A3714"), "18 pro max": ("A3473", "A3716", "A3718", "A3717"),
}


def _generacion(modelo: str) -> int:
    m = re.match(r"\d+", modelo)
    return int(m.group()) if m else 0


# número: (equipo, chip o eSIM). El segundo grupo de países es solo eSIM desde el 17.
NUMEROS = {n: (modelo, sim)
           for modelo, grupos in _MODELOS.items()
           for lista, sim in zip(grupos, (ESIM, ESIM if _generacion(modelo) >= 17 else CHIP, CHINO, CHIP))
           for n in lista.split()}

_MODELO_RE = re.compile(r"\b(?:iphone|apple)\s*(air|duo|x[rs]?|\d{1,2})\s*(e\b(?![-\s]*sim|/))?\s*(pro\s*max|pro|plus|mini)?\b", re.I)
# "MJW44LL/A", "MG474LLA", "MG874JA", "MFYN4BE/A_995008"; o el país suelto: "LL/A3473", "HN/A", "J/A", "E/JP", "KSA"
_VENTA_RE = re.compile(r"\bM[A-Z0-9]{3}\d(LL|HN|BE|JA?|ZA|KH|VC|AH|CH|QL|QN|ZD|ZP)(?=/?A?\b|/A_)", re.I)
_PAIS_RE = re.compile(r"\b(LL|HN|BE|J|ZA|KH|VC|AH|CH|QL|ZD|ZP)/A(?=\d{4}\b|\b)|\b(JP|KSA|JAP[OÓ]N(?:[EÉ]S)?)\b|\((LL)\)", re.I)
_ESTADO_RE = re.compile(r"\b(cpo|swap|reacondicionad[oa]|refurbished|semi-?nuev[oa]|usad[oa]|act|activad[oa]|open ?box|caja abierta|vitrina)\b", re.I)


def _sim_por_pais(pais: str, generacion: int) -> str | None:
    pais = pais.upper()
    if pais == "LL":
        return ESIM
    if pais[0] == "J" or pais in ("KSA", "VC", "AH"):  # Japón, Arabia Saudita, Canadá, Emiratos
        return ESIM if generacion >= 17 else CHIP
    if pais == "CH" or (pais == "ZA" and generacion <= 16):  # China; Hong Kong hasta el 16
        return CHINO
    return CHIP


def _sim_por_texto(t: str) -> str | None:
    t = re.sub(r"\bchip virtual\b", "esim", t, flags=re.I)
    esim = re.search(r"\be-?\s?sim\b", t, re.I)
    resto = re.sub(r"\be-?\s?sim\b|\bdual\s+sim\b|\bsin sim\b", " ", t, flags=re.I)  # "dual sim" lo dicen de los dos
    if re.search(r"\b(sim|nano|nanosim|chip)\b", resto, re.I):
        return CHIP
    return ESIM if esim else None


def identificar(titulo: str) -> tuple[str, str, str] | None:
    """(equipo, chip o eSIM, estado): ("18 pro max", "esim", ""). None si el título no alcanza o se contradice."""
    m = _MODELO_RE.search(titulo)
    if not m:
        return None
    modelo = " ".join(f"{m.group(1)}{'e' if m.group(2) else ''} {m.group(3) or ''}".lower().split())
    estado = (e.group(1).lower() if (e := _ESTADO_RE.search(titulo)) else "")
    gen = _generacion(modelo)
    if gen < 14:  # hasta el 13, todos con chip; Air y Duo, todos solo eSIM
        return modelo, "", estado
    sims = set()
    for n in re.findall(r"A\d{4}(?!\d)", titulo, re.I):
        if n.upper() in NUMEROS:
            equipo, sim = NUMEROS[n.upper()]
            if equipo != modelo:
                return None
            sims.add(sim)
    for v in _VENTA_RE.finditer(titulo):
        sims.add(_sim_por_pais(v.group(1), gen))
    if not sims:
        for p in _PAIS_RE.finditer(titulo):
            sims.add(_sim_por_pais(next(g for g in p.groups() if g), gen))
    texto = _sim_por_texto(titulo)
    dual_esim = re.search(r"\b(s[oó]lo|dual) e-?sim\b", titulo, re.I)  # así nombran las tiendas a los que no llevan chip
    if len(sims) > 1:
        return None
    if sims:
        sim = sims.pop()
        if (sim == ESIM and texto == CHIP) or (sim != ESIM and dual_esim):
            return None
        return modelo, sim, estado
    return modelo, texto or "", estado


def nombre(titulo: str, gb: int) -> str:
    """"iPhone 18 PRO MAX ESIM 256GB", "iPhone 17 256GB con chip", "iPhone 13 CPO 128GB". Si la tienda no aclara, sin nada.
    Escrito como ya salía (mayúsculas, ESIM y CPO antes de la capacidad): las direcciones /p/ se guardan por el nombre."""
    modelo, sim, estado = identificar(titulo)
    estado = {"act": "activado"}.get(estado, estado)
    chip = {CHIP: CHIP, CHINO: "con dos chips"}.get(sim, "")
    return " ".join(f"iPhone {modelo} {'esim' if sim == ESIM else ''} {estado}".upper().replace("IPHONE", "iPhone", 1).split()) + f" {gb}GB {chip}".rstrip()
