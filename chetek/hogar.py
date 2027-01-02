"""Ventiladores (con los aires, en "Climatización"), aspiradoras y planchas (con los pequeños). 18/12/2026.

Acá están los tipos y qué entra. La comparación es la de pequenos.py (código de modelo o, si falta,
misma línea y misma medida). En los ventiladores la medida son las pulgadas: 40 cm y 16" son lo mismo.
"""
from __future__ import annotations

import re
from typing import Optional

TIPOS_VENTILADOR = (
    ("Climatizador", r"climatizador(es)?( de aire)?|enfriador(es)? de aire|aire evaporativo"),
    ("Ventilador de techo", r"ventilador(es)?(?=.*\btecho\b)"),
    ("Ventilador de pie", r"ventilador(es)?(?=.*\b(de |con )?(pie|pedestal|columna)\b)"),
    ("Ventilador de pared", r"ventilador(es)?(?=.*\bpared\b)"),
    ("Ventilador de mesa", r"ventilador(es)?(?=.*\bmesa\b)"),
    ("Ventilador de torre", r"ventilador(es)?(?=.*\btorre\b)"),
    ("Ventilador", r"ventilador(es)?|turbo ?-?(circulador|ventilador)|circulador(es)?( de aire)?"),
)
TIPOS_LIMPIEZA = (
    ("Aspiradora robot", r"aspirador(a|as|es)? robot|robots? (\S+ ){0,2}?aspirador(a|as|es)?"),
    ("Aspiradora", r"aspirador(a|as|es)?|aspirapolvo"),
    ("Limpiador a vapor", r"(limpiador|limpiadora|mopa|trapeador)( \S+)? (a|de) vapor"),
    ("Vaporizador de ropa", r"vaporizador(a|as|es)?|planchas? (\S+ )?(vertical(es)?|de mano)"),
    ("Plancha", r"planchas?"),
)
TIPOS_HOGAR = {n for n, _ in TIPOS_VENTILADOR + TIPOS_LIMPIEZA}
_INICIO = r"(\S+ ){0,2}?"
VENTILADOR_RE = re.compile(_INICIO + "(" + "|".join(p for _, p in TIPOS_VENTILADOR) + r")\b")
LIMPIEZA_RE = re.compile(_INICIO + "(" + "|".join(p for _, p in TIPOS_LIMPIEZA) + r")\b")
_PARTES = (r"^(kit|juego|jgo|conjunto|combo|set|repuestos?|accesorios?|soporte|funda|motor|control|aspas?|paletas?|rejilla|capacitor|base|filtros?|"
           r"bolsas?|manguera|cepillo|boquilla|tubo|bateria|cargador|mesas?|tablas?|tabua|mesada|mueble|silla|lampara|notebook|pc|placa|procesador|"
           r"gabinete|cooler|disipador|fuente|aire|acondicionador|estufa|calefactor|caloventor|hidrolavadora|libro|juguete|horno|cocina|anafe|campana|"
           r"parrilla|freidora|licuadora|heladera|limpia|jabon|agua|perfume|spray|sopladora?)\b")
NO_VENTILADOR_RE = re.compile(
    _PARTES + r"|\b(para|p/) (pc|cpu|gabinete|notebook|celular|moto|auto|radiador|ventilador(es)?|carrito)\b|"
    r"\b(termo ?ventilador|calo ?ventilador|calefactor|estufa|rgb|argb|gabinete|cooler|disipador|cpu|pwm|radiador|repuesto|juguete|infantil|"
    r"automotriz|deepcool|redragon|corsair|80 ?mm|92 ?mm|120 ?mm|140 ?mm|usb|extractor)\b")
NO_LIMPIEZA_RE = re.compile(
    _PARTES + r"|\b(cabello|pelo|alisador\w*|rizador\w*|babyliss|planchitas?|onduladora?|ceramica de pelo|hamburguesas?|carne|asar|asado|bifera|"
    r"bifes?|grill|panini|sandwich\w*|panquequ\w*|crep\w*|teppan\w*|churrasc\w*|chapa|chapas|hierro fundido|fundicion|aluminio fundido|antiadherente (de|para) cocina|"
    r"electrica de cocina|cocinar|a gas|industrial gas|sublima\w*|estampar|estampado|remeras?|gorras?|transfer|termofijadora|termica|tazas|"
    r"compactadora|vibratoria|gomaespuma|telgopor|madera|acrilico|yeso|mdf|melamina|zinc|nasal|mocos?|de leche|uterino|quirurgico|facial|"
    r"de hojas|hojas|sopladora|piscina|pileta|acuario|polvo de una|unas|odontologic\w*|juguete|infantil|repuesto|encuadernar|"
    r"ga\.?ma|airlisse|kera ?\w*|hierro curado|venancio|"
    r"insectos|mosquitos|hornillo|inhalador|nebulizador|aroma\w*|humidificador|soldar|soldadora|corte|para (aspiradora|planchar|plancha))\b")
# "Plancha grill", "plancha churrasquera", la Ariete Party Time: son para cocinar, no para la ropa (2/1/2027)
PLANCHA_DE_COCINA_RE = re.compile(r"\bplanchas?\b.*\b(grill|churrasquera|party time)\b|\b(grill|churrasquera|parrilla)\b.*\bplanchas?\b")
# "Plancha ... + vaporizador de regalo" es un combo: el precio es de dos productos
_COMBO = re.compile(r"\+ ?(1 )?(ventilador|aspirador|plancha|licuadora|hidrolavadora|parlante|aire|split|estufa|tabla|mesa|batidora|hervidor|cafetera|freidora)\w*")


def _tipo(t: str, tipos) -> Optional[str]:
    mejor = None
    for orden, (nombre, p) in enumerate(tipos):
        m = re.match(rf"(?P<ini>{_INICIO})(?:{p})(?!\w)", t)
        if m and (mejor is None or (len(m.group("ini")), orden) < mejor[:2]):
            mejor = (len(m.group("ini")), orden, nombre)
    return mejor[2] if mejor else None


def tipo_hogar(t: str) -> Optional[str]:
    if PLANCHA_DE_COCINA_RE.search(t):
        return None
    return _tipo(t, TIPOS_VENTILADOR) or _tipo(t, TIPOS_LIMPIEZA)


def categoria_hogar(tt: str, crudo: str) -> Optional[str]:
    """"aires" (ventiladores), "pequenos" (aspiradoras y planchas) o None. crudo: en minúsculas, todavía con los "+"."""
    if _COMBO.search(crudo):
        return None
    if VENTILADOR_RE.match(tt) and not NO_VENTILADOR_RE.search(tt):
        return "aires"
    if LIMPIEZA_RE.match(tt) and not NO_LIMPIEZA_RE.search(tt):
        return "pequenos"
    return None


def es_ventilador(titulo: str) -> bool:
    """Un producto de "aires" que es ventilador o climatizador: se compara por modelo y pulgadas, no por BTU."""
    from .normalize import limpiar, sin_acentos
    return categoria_hogar(limpiar(titulo), sin_acentos(titulo.lower())) == "aires"


def pulgadas(t: str, marca: Optional[str] = None) -> Optional[int]:
    """Pulgadas de un ventilador: 20", 20 pulgadas, 50 cm o, sin unidad, un número que solo puede ser eso."""
    m = re.search(r"(?<![\d.])(\d{1,2}) ?(?:pulg\w*|plg|in)\b", t)
    if m and 6 <= int(m.group(1)) <= 72:
        return int(m.group(1))
    m = re.search(r"(?<![\d.])(\d{2,3}) ?cms?\b", t)
    if m and 15 <= int(m.group(1)) <= 180:
        return {30: 12, 40: 16, 45: 18, 50: 20, 60: 24, 65: 26, 75: 30}.get(int(m.group(1)), round(int(m.group(1)) / 2.54))
    m = re.search(r"(?<![\d.,/-])(16|18|20|24|26|30|42|48|52|56|60)(?![\d.,/-]| ?(w|v|hz|mm|vel\w*|cm|l|lts?|litros?|aspas|horas?|h)\b)", t)
    n = int(m.group(1)) if m else None
    if n == 30 and (marca in {"mondial", "britania", "arno", "cadence"} or re.search(r"\bmesa\b", t)):
        return 12  # "Super Power 30" son 30 cm: no hay ventiladores de mesa de 30"
    return n
