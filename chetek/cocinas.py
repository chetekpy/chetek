"""Cocinas y hornos (Stefan, 18/12/2026): cocinas, anafes, hornos, microondas, campanas y lavavajillas.

Cada tienda escribe el mismo producto de otra forma ("COC GAS MUELLER MODERATTO BLANCO 4H", "Cocina a Gas Mueller
Moderatto MFI4BA 4 Hornallas - Negro"). Reglas, de más a menos seguras, siempre dentro de la misma marca y tipo:
1. Los dos tienen código de modelo: manda el código. Una sola letra distinta al final es otra versión (GW-35F y GW-35S).
2. Ninguno tiene código: misma línea ("Moderatto", "Listo Plus") y la misma medida (hornallas, litros, cm o cubiertos).
3. Uno con código y otro sin: igual que 2, y solo si un único código coincide; si hay dos posibles, no se une.
El color no separa (igual que en celulares); el encendido, el tipo de energía y la "triple llama" sí.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

from .normalize import ALIAS_MARCA, COLORES, MARCAS, limpiar, tipo_cocina

# Marcas propias del rubro (van aparte para no cambiar cómo se leen las demás categorías)
MARCAS_COCINA = {
    "bosch", "candy", "ariston", "fischer", "tramontina", "nappo", "quanta", "parise", "itatiaia", "abbatec", "dako",
    "haustec", "ferre", "fog", "electrobras", "megastar", "tecmax", "kumtel", "bloom", "cadence", "ooni", "ariete", "xion",
    "ftx", "livetech", "italux", "petrycoski", "venax", "severin", "cuisinart", "blackdecker", "hamilton", "smartfy",
    "matsui", "decakila", "gastromaq", "multilaser", "mox", "qylar", "bionica", "kenok", "maryland", "valencia", "smeg",
    "kitchenaid", "maestrodobrasil", "ufesa", "peabody", "maxwell", "cecotec", "teka", "siemens", "llanos", "franke",
    "moulinex", "ninja", "gafa", "orbis", "longvie", "ventus", "sirman", "progas", "venancio", "layr", "mallory", "philco",
    "arno", "chigo", "indurama", "croix", "katana",
}
# Palabras de la lista general que en este rubro son línea o adorno, no marca
_NO_MARCA = {"star", "win", "jet", "royal", "hero", "blu", "apple", "google", "roku", "nobile", "vivo", "colibri", "dreams", "go",
             "beats", "castor", "piero", "parana", "premium"}
_SINONIMOS = ((r"\bmega ?star\b", "megastar"), (r"\bblack ?(&|and|y|n)? ?decker\b", "blackdecker"), (r"\bpetrycosky\b", "petrycoski"),
              (r"\bwhirpool\b", "whirlpool"), (r"\bgeneral electric\b", "ge"), (r"\bmaestro do brasil\b", "maestrodobrasil"),
              (r"\bmoderato\b", "moderatto"), (r"\bexqusite\b", "exquisite"), (r"\btitanium\b", "titanio"), (r"\bair ?-?fry(er)?\b", "airfryer"),
              (r"\b(sin|s/) ?gril+\b", " "), (r"\bgril\b", "grill"), (r"\baqua max\b", "aquamax"), (r"\bsin ?c/", "s/"), (r"\bmca\. ?", ""), (r"\bdri+t+a\b", "dritta"))

# Lo que no dice de qué modelo se trata
_RUIDO = set("""
 cocina cocinas cocinilla coc horno hornos hornito anafe anafes encimera cooktop cookt placa placas microondas microonda micro onda ondas
 campana campanas extractor extractora extract purificador purificadora depurador lavavajillas lavavajilla lavaplatos lava vajillas
 a al de del la el en con sin c s y e o p para por un una n x m t i ii con/ gas glp electrico electrica elect elec electricos mixta
 combinado combinada unica mod modelo ref cod reg nl novo industrial ind mesa mesada empotrable empotrar empot embutir embutible
 emp encastre piso pared portatil convencional conv inox inoxidable acero esmaltado esmaltada vidrio vidr vid vitro vitroceramica vitroceramico
 vitrocer ceramico ceramica infrarroja infrarrojo infra induccion inducc indu induc templado temp tem temperado hornalla hornallas hor
 horn hr hrs bocas boca quemador quemadores zonas zona encendido enc ee electronico electronica automatico autom luz interna int lampara led timer
 reloj spiedo espiedo rotiss tapa tv mv ti comando lateral frontal superior limpia facil rejas hierro fundido grados niveles potencias
 potencia funciones funcion programas programa prog panel display digital dig tactil touch manual mecanico perilla perillas manija asas olla
 bivolt volt volts filtro carbon carb act activado aluminio alum m3 velocidades vel cubiertos servicios serv sets set pzs piezas pzas
 litros litro lts lt l ltrs kg w watts v hz cm cms negro ng neg negr ne blanco blanca bl bco bc gris gr gray silver sil plata plateado
 plateada nueva nuevo new full feria cal plato detalles blanc titanio tita tit marron bordo espejado espejada espej esp espe color frente
 puerta puertas mas incluye incluido incluida multifuncion convector conveccion convec llama ultra mega ahorro energia clase
 chimenea inclinada telescopica telesc tele retractil curva curvo recta recto plana plano piramidal isla vertical horizontal slim
 2en1 3en1 agarradera rejilla bandeja bandejas rej band comb simple doble dupla duplo interior exterior regulable temperatura
 minutos min bloqueo alarma max eco alto bajo rapida power tipo linea modo cuadruple
""".split()) - {"isla", "slim", "curva", "max", "full", "simple"}
# Dicen algo del producto, pero no alcanzan solas para saber el modelo
_GENERICAS = {"triple", "plus", "pro", "glass", "top", "grill", "airfryer", "premium", "turbo", "isla", "slim", "curva", "max", "full", "simple",
              "standard", "estandar", "deluxe", "inverter", "silenciosa", "lena", "pizza", "pizzero", "pizzas", "profesional", "freidora",
              "derecho", "derecha", "izquierdo", "izquierda", "der", "izq", "mini", "compacto", "compacta", "familiar", "smart", "chef",
              "doradora", "dorador", "vapor", "wifi", "eco", "hd", "dual", "duo"}
_MEDIDA = re.compile(r"\d+([.,]\d+)?(h|hb|hr|hrs|hor\w*|bocas?|q|qm|quemador\w*|zonas?|l|lt|lts|ltrs?|litros?|w|kw|watts?|v|hz|cm|cms|mm|mts?|m|m2|m3|m3h|"
                     r"vel|velocidades|min|kg|kgs|k|un|uni|pzas?|pzs?|pcs|c|lc|f|cubiertos|grados|niveles|potencias|pot|funciones|func|prog\w*|band\w*|rej\w*|"
                     r"pulg|en1|in1|en|g|ev|gas|ind\w*|infra\w*|vitro\w*|elec\w*|serv\w*|sets?|cub|p|r|agarrad\w*|rec|cc|tc|da|ra|to|era|gg|a|amp)"
                     r"|\d+x\d+(x\d+)?(cm)?|0\dh[a-z]*|h\d{1,2}|s\d|\d+")


# Partes de un código con guiones que son una medida y no el modelo ("60A15-3VEL"). "GW-35F" sí es un modelo.
_MEDIDA_CLARA = re.compile(r"\d+(hb|hr|hrs|horn\w*|lts?|ltrs|litros|kw|w|v|hz|cms?|vel|min|m3h?|grados|band\w*|en1)")
_CODIGO_INTERNO = re.compile(r"t\d{4}|a\d{6}")  # Central Shop: "... ODALISA 2HORN T3462"
PRECIO_PARECIDO = 1.7  # sin código en los dos, una diferencia mayor suele ser otra versión


@dataclass(frozen=True)
class Cocina:
    tipo: str
    marca: Optional[str]
    codigo: Optional[str]
    linea: frozenset[str]
    medida: Optional[int]        # hornallas, litros, cm o cubiertos, según el tipo
    energia: frozenset[str]
    encendido: bool
    texto_linea: str             # la línea en el orden del título, para el nombre

    @property
    def distintiva(self) -> bool:
        return bool(self.linea - _GENERICAS)


def _marca(t: str, marca: Optional[str]) -> Optional[str]:
    palabras = t.split()
    if "petrycoski" in palabras:  # "Cocina Atlas Petrycoski a leña": la fábrica es Petrycoski
        return "petrycoski"
    m = next((p for p in palabras if p in MARCAS_COCINA or (p in MARCAS and p not in _NO_MARCA)), None)
    if not m and marca:
        m = limpiar(marca)
        for pat, rep in _SINONIMOS:
            m = re.sub(pat, rep, m)
    return ALIAS_MARCA.get(m, m) if m else None


def _codigo(t: str, marca: Optional[str]) -> Optional[str]:
    codigo = None
    for tok in re.findall(r"(?<![a-z0-9])[a-z0-9]+(?:-[a-z0-9]+)*(?![a-z0-9])", t):
        partes = [p for p in tok.split("-") if not _MEDIDA_CLARA.fullmatch(p)]
        c = "".join(partes)
        if marca:
            c = re.sub(rf"^{re.escape(marca)}(?=.*\d)", "", c)
        if marca == "midas":
            c = re.sub(r"^md(?=[a-z])", "", c)  # "MD-MOG36LM" = "MOG36LM"
        if marca == "tokyo":
            c = re.sub(r"^(edt|co)(?=[a-z]*tok)", "", c)  # código interno de Nissei y Shopping China
        if len(c) < 4 or not re.search(r"\d", c) or not re.search(r"[a-z]", c) or _MEDIDA.fullmatch(c) \
                or _CODIGO_INTERNO.fullmatch(c):
            continue
        if re.fullmatch(r"\d+(h|hor\w*)[a-z]*|(por|de|con)\d+\w*", c):
            continue
        if codigo is None:
            codigo = c
        elif len(codigo) > 9 and len(c) > 9 and c[:2] == codigo[:2] and c != codigo:
            codigo = c  # Chacomer pega dos modelos ("EOEI24M5TSCRB INOX EOCC24T7MPQS"): el propio va al final
    return codigo.upper() if codigo else None


def _hornallas(t: str) -> Optional[int]:
    m = re.search(r"\b0?([1-9]) ?(h|hb|hr|hrs|horn\w*|hor|bocas?|q|quemador\w*|zonas?)\b|\b0([1-9])h", t)
    if m:
        n = int(m.group(1) or m.group(3))
        return n + 1 if re.search(r"gas (y )?1 ?electric", t) else n  # "3 hornallas a gas 1 eléctrico"
    partes = re.findall(r"\b([1-4]) ?(?:gas|vitro\w*|indu\w*|infra\w*|electric\w*)\b", t)
    return sum(map(int, partes)) if len(partes) > 1 else None


def _medida(t: str, tipo: str) -> Optional[int]:
    if tipo in ("Cocina", "Anafe"):
        return _hornallas(t)
    if tipo in ("Horno", "Microondas"):
        m = re.search(r"\b(\d{2,3})(?:\.\d)? ?(?:l|lt|lts|ltrs?|litros?)\b", t)
        return int(m.group(1)) if m else None
    if tipo == "Campana":
        m = re.search(r"\b(\d{2,3}) ?cms?\b", t) or re.search(r"\b(60|75|80|90|120)\b", t)
        return int(m.group(1)) if m else None
    m = re.search(r"\b(\d{1,2}) ?(?:cub\w*|serv\w*|sets?|pzs?|pzas?|piezas|juegos|personas)\b", t)
    return int(m.group(1)) if m else None


def _energia(t: str, tipo: str) -> frozenset[str]:
    e = set()
    if tipo == "Anafe":
        if re.search(r"\bgas\b|llama", t):
            e.add("gas")
        if re.search(r"\bindu", t):
            e.add("induccion")
        if re.search(r"\b(vitro|infra|ceramic)", t) and "vitro touch" not in t:
            e.add("vitro")
    elif tipo == "Cocina" and re.search(r"\b(combi|combinada|mixta)\b|horno electrico|gas (y|e) elec|\d ?gas.*elec|\de\b", t):
        e.add("combinada")
    return frozenset(e)


@lru_cache(maxsize=20_000)
def atributos_cocina(titulo: str, marca: Optional[str] = None) -> Cocina:
    t = limpiar(titulo)
    for pat, rep in _SINONIMOS:
        t = re.sub(pat, rep, t)
    t = re.sub(r"[®™°º*]|\.(?!\d)", " ", t)
    tipo = tipo_cocina(t)
    if tipo == "Cocina" and re.search(r"\bde mesa|\bportatil\b|\b(anafe|cooktop|vitro\w*|infrarroj\w*|induccion|espiral|placa)\b|"
                                      r"cocina electrica\b.*\b[12] ?h", t):
        tipo = "Anafe"  # sin horno: "cocina de mesa", "cocina infrarroja"
    m = _marca(t, marca)
    codigo = _codigo(t, m)
    encendido = bool(re.search(r"\b(c/|con )enc|\benc(end)?\b|encendido(?! m)|\bee\b", t)) and not re.search(r"\b(sin|s/) ?enc", t)
    tokens = []
    for p in re.split(r"[\s/\-]+", t):
        p = re.sub(r"^\.+|[^a-z0-9]+$", "", p)
        if len(p) < 2 or p in _RUIDO or p in COLORES or p == m or p in tokens or _MEDIDA.fullmatch(p) or re.search(r"\d", p):
            continue
        tokens.append(p)
    return Cocina(tipo, m, codigo, frozenset(tokens), _medida(t, tipo), _energia(t, tipo), encendido, " ".join(tokens[:4]))


def mismo_codigo(a: str, b: str) -> bool:
    corto, largo = sorted((a, b), key=len)
    if corto == largo:
        return True
    # "CTR264" y "CTR264KC01": el largo agrega la versión regional. Una sola letra de más es otra versión.
    return len(corto) >= 6 and largo.startswith(corto) and len(largo) - len(corto) >= 2 and not largo[len(corto)].isdigit()


def misma_linea(a: Cocina, b: Cocina) -> bool:
    """Sin comparar códigos: misma línea y medida, sin nada que los separe."""
    if not a.distintiva or a.linea != b.linea or a.encendido != b.encendido:
        return False
    if a.medida is None or b.medida is None or a.medida != b.medida:
        return False
    if a.tipo == "Cocina":
        return a.energia == b.energia
    return a.energia == b.energia or not a.energia or not b.energia


def unir_cocinas(indices: list[int], attrs: dict[int, Cocina], precios: dict[int, int], union) -> None:
    """Une las ofertas iguales. `union(i, j)` viene de match.agrupar."""
    def igual(i: int, j: int) -> bool:
        caro, barato = max(precios[i], precios[j]), min(precios[i], precios[j])
        return caro <= barato * PRECIO_PARECIDO and misma_linea(attrs[i], attrs[j])

    bloques = defaultdict(list)
    for i in indices:
        a = attrs[i]
        if a.marca:
            bloques[(a.marca, a.tipo)].append(i)
    for idx in bloques.values():
        con = [i for i in idx if attrs[i].codigo]
        sin = [i for i in idx if not attrs[i].codigo]
        for n, i in enumerate(con):
            for j in con[n + 1:]:
                if mismo_codigo(attrs[i].codigo, attrs[j].codigo):
                    union(i, j)
        for n, i in enumerate(sin):
            for j in sin[n + 1:]:
                if igual(i, j):
                    union(i, j)
        for i in sin:
            parecidos = [j for j in con if igual(i, j)]
            codigos = {attrs[j].codigo for j in parecidos}
            if parecidos and all(mismo_codigo(attrs[parecidos[0]].codigo, c) for c in codigos):
                union(i, parecidos[0])


_UNIDAD = {"Cocina": "hornallas", "Anafe": "hornallas", "Horno": "L", "Microondas": "L", "Campana": "cm", "Lavavajillas": "cubiertos"}


def nombre_cocina(miembros: list[Cocina]) -> Optional[str]:
    """Nombre para la web, o None si no alcanza (queda el título de la tienda)."""
    a = max(miembros, key=lambda x: (bool(x.codigo), x.distintiva, x.medida is not None))
    if not a.marca or not (a.codigo or a.distintiva):
        return None
    codigo = min((x.codigo for x in miembros if x.codigo), key=len, default="")
    # Con código, de la línea queda solo lo que dicen dos o más títulos ("Moderatto"); si no, entran restos ("Nex NEX189")
    veces = Counter(p for x in miembros for p in x.linea)
    largo = next((x.texto_linea for x in miembros if x.distintiva), "")
    linea = " ".join(p for p in largo.split() if not codigo or (veces[p] > 1 and len(p) > 2 and not codigo.lower().startswith(p)))
    medidas = [x.medida for x in miembros if x.medida]
    marca = {"lg": "LG", "ge": "GE", "ftx": "FTX", "fog": "FOG", "rdc": "RDC", "megastar": "Mega Star", "blackdecker": "Black+Decker",
             "maestrodobrasil": "Maestro do Brasil"}.get(a.marca, a.marca.title())
    medida = max(set(medidas), key=medidas.count) if medidas else None
    unidad = "hornalla" if medida == 1 and a.tipo in ("Cocina", "Anafe") else _UNIDAD[a.tipo]
    medida_txt = "" if not medida else f"{medida}L" if unidad == "L" else f"{medida} {unidad}"
    return " ".join(f"{a.tipo} {marca} {linea.title()} {codigo} {medida_txt}".split())
