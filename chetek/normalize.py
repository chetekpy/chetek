"""Normalización de títulos: marca, modelo, capacidad, RAM, pulgadas, categoría."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Optional

MARCAS = [
    "samsung", "apple", "iphone", "xiaomi", "redmi", "poco", "motorola", "honor", "realme", "infinix",
    "tecno", "oukitel", "hotwav", "zte", "nokia", "huawei", "oppo", "vivo", "tcl", "lg", "sony",
    "philips", "aiwa", "jvc", "hisense", "midas", "zeven", "electrostar", "win", "tokyo", "sansei",
    "panasonic", "jam", "haustec", "blu", "ulefone", "doogee", "umidigi", "cubot", "itel", "google",
    "james", "microsonic", "kalley", "smartlife", "mondial", "toshiba", "roku",
]
ALIAS_MARCA = {"iphone": "apple", "redmi": "xiaomi", "poco": "xiaomi"}

COLORES = {
    "negro", "blanco", "gris", "azul", "rojo", "verde", "violeta", "lila", "rosa", "dorado", "plateado",
    "plata", "celeste", "amarillo", "naranja", "grafito", "black", "white", "blue", "green", "gray",
    "grey", "silver", "gold", "purple", "pink", "red", "titanium", "titanio", "natural", "midnight",
    "starlight", "lavanda", "lavender", "mint", "cream", "graphite", "navy", "ocean", "icyblue",
    "cloud", "sky", "light", "dark", "oscuro", "claro", "morado", "cyan", "coral", "aqua", "jade",
    "obsidian", "glacier", "aurora", "ice", "sand", "beige", "marron", "cobre",
}
RUIDO = {
    "celular", "smartphone", "telefono", "movil", "dual", "sim", "chip", "ds", "duos", "4g", "lte",
    "tv", "televisor", "smart", "led", "con", "de", "y", "el", "la", "pulgadas", "pulg", "hd",
    "nfc", "ram", "pantalla", "android", "soporte", "full", "uhd", "fhd", "4k", "ultra hd", "google", "vidaa", "webos", "tizen", "roku", "unica", "compra", "nuevo",
}
# Palabras que diferencian versiones: deben coincidir para considerar el mismo producto.
VARIANTES = {"pro", "max", "plus", "ultra", "lite", "fe", "mini", "5g", "neo", "prime", "edge", "power",
             "play", "note", "air", "e", "s", "x", "t", "c"}


def sin_acentos(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def limpiar(t: str) -> str:
    t = sin_acentos(t.lower())
    t = t.replace('"', " pulg ").replace("”", " pulg ").replace("''", " pulg ")
    t = re.sub(r"\b(pro|max|ultra|note)\+", r"\1 plus", t)  # "Pro+" es otra versión
    t = re.sub(r"[()\[\],;:+|]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


@dataclass
class Atributos:
    categoria: str
    marca: Optional[str]
    almacenamiento_gb: Optional[int]
    ram_gb: Optional[int]
    pulgadas: Optional[int]
    modelo_tokens: tuple[str, ...]
    codigo_modelo: Optional[str]

    @property
    def variantes(self) -> frozenset[str]:
        return frozenset(t for t in self.modelo_tokens if t in VARIANTES)


def _memoria(t: str) -> tuple[Optional[int], Optional[int]]:
    """Devuelve (almacenamiento, ram). Soporta '4gb/128gb', '128gb 4gb', '4/128gb', '256gb', '1tb'."""
    t = re.sub(r"(\d+)\s*tb\b", lambda m: f"{int(m.group(1)) * 1024}gb", t)
    m = re.search(r"\b(\d{1,2})\s*(?:gb)?\s*/\s*(\d{2,4})\s*gb\b", t) or re.search(r"\b(\d{2,4})\s*gb\s*/\s*(\d{1,2})\s*gb\b", t)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return max(a, b), min(a, b)
    gbs = [int(x) for x in re.findall(r"\b(\d{1,4})\s*gb\b", t)]
    if not gbs:
        return None, None
    alm = max(gbs)
    ram = min((g for g in gbs if g <= 24 and g != alm), default=None)
    m = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\s*gb\s*ram\b|\bram\s*(\d{1,2})\s*gb", t)
    if m and not ram:
        ram = int(next(g for g in m.groups() if g))
    return (alm if alm >= 16 else None), ram


def _pulgadas(t: str) -> Optional[int]:
    m = re.search(r"\b(\d{2,3})(?:[.,]\d)?\s*pulg", t) or re.search(r"\b(?:led|tv|smart|qled|oled|uhd)\s+(\d{2,3})\b", t) \
        or re.search(r"\b(\d{2,3})\s*(?:hd|fhd|uhd|4k|full|qled|led|smart)\b", t)
    if m:
        n = int(m.group(1))
        if 19 <= n <= 100:
            return n
    return None


def detectar_categoria(titulo: str, categoria_tienda: Optional[str]) -> str:
    t = limpiar(f"{titulo} {categoria_tienda or ''}")
    if re.search(r"\b(funda|cargador|cable|protector|vidrio|soporte para|auricular|reloj|smartwatch|tablet|case)\b", limpiar(titulo)):
        return "accesorios"
    if re.search(r"\b(celular|smartphone|iphone|galaxy [asz]\d+|redmi|celulares)\b", t):
        return "celulares"
    if re.search(r"\b(tv|televisor|televisores|smart tv)\b", t):
        return "televisores"
    return "otros"


def atributos(titulo: str, marca: Optional[str] = None, categoria_tienda: Optional[str] = None) -> Atributos:
    t = limpiar(titulo)
    cat = detectar_categoria(titulo, categoria_tienda)
    alm, ram = _memoria(t)
    pulg = _pulgadas(t) if cat == "televisores" else None

    m = limpiar(marca) if marca else None
    tokens = t.split()
    if not m or m not in MARCAS:
        m = next((tok for tok in tokens if tok in MARCAS), m)
    m = ALIAS_MARCA.get(m, m) if m else None

    # Tokens de modelo: sin marca, ruido, colores, memoria ni pulgadas
    quitar = (set(RUIDO) | COLORES | set(MARCAS) | {"galaxy"}) - {"redmi", "poco", "note"}
    t2 = re.sub(r"\b\d+\s*(gb|tb)\b|\b\d+\s*/\s*\d+\s*gb\b|\b\d{2,3}\s*pulg\b|/", " ", t)
    modelo = tuple(tok for tok in t2.replace("-", " ").split() if tok not in quitar)

    # Código de modelo (ej. UN55DU7000, 43S5400A, L32M6-6ARG): letras+números, 5+ caracteres
    codigo = None
    for tok in re.findall(r"\b[a-z0-9]+(?:-[a-z0-9]+)*\b", t):
        compacto = tok.replace("-", "")
        if len(compacto) >= 6 and re.search(r"[a-z]", compacto) and re.search(r"\d{2}", compacto) \
                and not re.fullmatch(r"\d+(gb|tb|mah|mp|hz|w)", compacto):
            codigo = compacto.upper()
            break
    return Atributos(cat, m, alm, ram, pulg, modelo, codigo)
