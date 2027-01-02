"""Normalización de títulos: marca, modelo, capacidad, RAM, pulgadas, categoría."""
from __future__ import annotations

import html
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
    # línea blanca
    "electrolux", "whirlpool", "consul", "brastemp", "midea", "mueller", "continental", "bgh", "tokyo",
    "electra", "enxuta", "mabe", "frigidaire", "gplus", "goldstar", "prae", "kenwood", "atlas", "colormaq",
    "suggar", "britania", "esmaltec", "beko", "hitachi", "speed", "comfee", "daewoo", "haier", "ge",
    "fama", "ugur", "fricon", "briket", "gelopar", "consumer", "oster", "rdc",  # congeladores (16/12/2026)
    # aires
    "carrier", "gree", "springer", "york", "trane", "fujitsu", "daikin", "hyundai", "sanyo", "philco", "elgin",
    "westinghouse", "goodweather", "olimpo", "airwell", "surrey", "electra", "nakamura", "visivo", "jet", "vcp",
    "vivion", "hdplay",
    # motos
    "kenton", "yamaha", "honda", "suzuki", "leopard", "star", "taiga", "motomel", "kawasaki", "bajaj",
    "tvs", "zanella", "mondial", "keller", "buler", "kymco", "royal", "benelli", "cfmoto", "hero", "vince",
    "voge", "morbidelli", "smartfy", "biemme", "motostar", "maruti", "qjmotor",
    # sommiers
    "koala", "suenolar", "parana", "inducol", "simmons", "king koil", "piero", "gani", "nogal", "probel",
    "ortobom", "castor", "cannon", "dormilona", "dreams", "superspuma",
    # muebles
    "guararapes", "henn", "politorno", "bechara", "kappesberg", "madesa", "artely", "movelmax", "nobile", "colibri",
    "tecnomobili", "poliman", "notavel", "lukaliam", "mobilarte", "deymar",
    # audio (08/12/2026)
    "jbl", "bose", "edifier", "soundcore", "anker", "skullcandy", "beats", "sennheiser", "hyperx", "logitech",
    "redragon", "havit", "lenovo", "marshall", "harman", "klipsch", "pioneer", "kolke", "noga", "xtech", "sonos",
    "xion", "cafini", "hp", "kingston", "dyson", "shokz", "qcy", "oraimo",
]
ALIAS_MARCA = {"iphone": "apple", "redmi": "xiaomi", "poco": "xiaomi", "motostar": "star", "anker": "soundcore"}

# Audio (08/12/2026): parlantes, minicomponentes, barras de sonido, home theater y auriculares de marca.
AUDIO_RE = (r"\b(parlantes?|altavoz|altavoces|speaker|torre de sonido|torre de audio|mini ?componentes?|"
            r"micro ?sistema|barra de sonido|soundbar|home theat(er|re))\b|"
            r"\bjbl (flip|charge|go|clip|boombox|partybox|xtreme|pulse|encore)\b|\bpartybox\b|\bxboom\b|"
            r"\bsrs[ -]?x[a-z]?\d|\bmhc[ -]?[a-z]*\d")
AURICULAR_RE = r"\b(auricular(es)?|audifonos?|headset|headphones?|earbuds|buds|airpods)\b"
# Auriculares: solo de marca conocida (los genéricos "TWS" son muchos, baratos y no se pueden comparar)
MARCAS_AURICULAR = {"jbl", "sony", "samsung", "apple", "xiaomi", "redmi", "huawei", "motorola", "philips", "panasonic",
                    "lg", "skullcandy", "beats", "bose", "sennheiser", "edifier", "soundcore", "anker", "hyperx",
                    "logitech", "redragon", "havit", "lenovo", "honor", "realme", "oppo", "marshall", "aiwa", "hp",
                    "kingston", "dyson", "shokz", "qcy", "oraimo"}
NO_AUDIO_RE = (r"^baterias?\b|\b(microfonos?|para auto|automotriz|autoradio|auto radio|estereo para|soporte|cables?|fundas?|"
               r"estuche|repuesto|adaptador)\b")
# Combos que empiezan con otro producto ("TV ... + barra de sonido de regalo") son de ese producto
OTRO_PRODUCTO_RE = r"(tv|televisor|smart tv|celular|smartphone|notebook|heladera|lavarropas?)\b"

# Palabras de mueble (living, dormitorio, comedor, oficina). 30/11/2026.
MUEBLE_RE = (r"living|sofas?|sofa cama|sillon(es)?|poltronas?|puff|mesas?|mesitas?|sillas?|comedor|aparador|racks?|"
             r"roperos?|placard|guardarropas?|escritorios?|comodas?|cama|camas|cabeceras?|biblioteca|estantes?|estanteria|"
             r"bahiut|modular|banqueta|taburetes?|baul|chaise|esquinero|cristalero|cristalera|botinero|zapateros?|zapateras?|vajillero|"
             r"armarios?|gaveteros?|cajoneros?|archivador(?:es)?|"
             r"muebles?|cajonera|cuna|futon|recibidor|butacas?|mecedora|divan|camarote|cucheta|repisa|alacena|"
             r"panel|bajo mesada|tocador|chiffonier|chifonier|jgo|juego de (?:comedor|living|dormitorio)")
# Lo que lleva esas palabras pero no es un mueble
NO_MUEBLE_RE = (r"^panel de control\b|\b(de|para) (planchar|pesas)\b|\bsilla (de|para) (auto|comer|bebe)\b|\bcama elastica\b|"
                r"\b(anafe|horno|hornito|cocina|ventilador|lampara|velador|parrilla|reloj) de mesa\b|"
                r"\bjuego de mesa\b(?!.*(silla|\dsil|\bsil\b))|"
                r"\bmesa (de )?(ping|pool|billar)|\bkit de cocina\b|\bpara (living|comedor|mesa)\b|"
                r"\b(manteles|mantel|camino|individual|fundas?|cubre|sabanas?|acolchados?|cobertor(es)?|colchas?|mantas?)\b|"
                r"\b(mascotas?|perros?|gatos?|sanitaria|panel (led|digital|tactil))\b|"
                r"^(bebedero|freidora|ventilador|cafetera|licuadora|horno|microondas|estufa|anafe|lampara)\b|"
                r"^(jgo|juego)\.? (de )?(asados?|fuentes?|ollas?|cubiertos)\b|"
                r"\b(para|p/) mascotas?\b")

COLORES = {
    "negro", "blanco", "gris", "azul", "rojo", "verde", "violeta", "lila", "rosa", "dorado", "plateado",
    "plata", "celeste", "amarillo", "naranja", "grafito", "black", "white", "blue", "green", "gray",
    "grey", "silver", "gold", "purple", "pink", "red", "titanium", "titanio", "natural", "midnight",
    "starlight", "lavanda", "lavender", "mint", "cream", "graphite", "navy", "ocean", "icyblue",
    "cloud", "sky", "light", "dark", "oscuro", "claro", "morado", "cyan", "coral", "aqua", "jade",
    "obsidian", "glacier", "aurora", "ice", "sand", "beige", "marron", "cobre",
    "burgundy", "glaciar", "mist", "olive", "pistacho", "purpura", "ultramar", "cielo", "night",  # 29/12/2026 (TecnoStore)
    "blanca", "negra", "roja", "amarilla", "plateada", "dorada", "rojo/negro", "gris/verde",
}
RUIDO = {
    "celular", "smartphone", "telefono", "movil", "dual", "sim", "chip", "ds", "duos", "4g", "lte",
    "tv", "televisor", "smart", "led", "con", "de", "y", "el", "la", "pulgadas", "pulg", "hd",
    "nfc", "ram", "pantalla", "android", "soporte", "full", "uhd", "fhd", "4k", "ultra hd", "google", "vidaa", "webos", "tizen", "roku", "unica", "compra", "nuevo",
}
TIPOS_MOTO = {"rutera", "utilitaria", "trail", "cub", "motoneta", "scooter", "street", "naked", "deportiva",
              "enduro", "cross", "motard", "custom", "chopper", "cargo", "moto", "motocicleta"}
# Palabras que diferencian versiones: deben coincidir para considerar el mismo producto.
VARIANTES = {"pro", "max", "plus", "ultra", "lite", "fe", "mini", "5g", "neo", "prime", "edge", "power",
             "play", "note", "air", "e", "s", "x", "t", "c"}


def sin_acentos(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def limpiar(t: str) -> str:
    t = sin_acentos(html.unescape(t).lower())  # Nissei: "Tokyo 32&quot;"
    t = t.replace('"', " pulg ").replace("”", " pulg ").replace("″", " pulg ").replace("''", " pulg ")
    t = re.sub(r"\b(pro|max|ultra|note)\+", r"\1 plus", t)  # "Pro+" es otra versión
    t = re.sub(r"\b(s\d{1,2})\+(?!\d)", r"\1 plus", t)  # "Galaxy S26+" no es el S26
    t = re.sub(r"(?<=\d),(?=\d)", ".", t)  # 1,40 -> 1.40
    t = re.sub(r"[()\[\],;:+|]", " ", t)
    t = re.sub(r"\bsuper\s*spuma\b", "superspuma", t)  # "Super Spuma" y "SUPERSPUMA" son la misma marca
    t = re.sub(r"\bhd\s*play\b", "hdplay", t)  # marca de aires "HD Play"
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
    capacidad: Optional[int] = None  # litros (heladeras), kg (lavarropas), cc (motos)
    medida: Optional[str] = None     # sommiers: "140x190" en cm
    tipo: Optional[str] = None       # audio: "Parlante", "Minicomponente", "Barra de sonido", "Home theater", "Auricular"

    @property
    def variantes(self) -> frozenset[str]:
        return frozenset(t for t in self.modelo_tokens if t in VARIANTES)


def _memoria(t: str) -> tuple[Optional[int], Optional[int]]:
    """Devuelve (almacenamiento, ram). Soporta '4gb/128gb', '128gb 4gb', '4/128gb', '4/128', '4+128', '256gb', '1tb'."""
    t = re.sub(r"(\d+)\s*tb\b", lambda m: f"{int(m.group(1)) * 1024}gb", t)
    m = re.search(r"\b(\d{1,2})\s*(?:gb)?\s*/\s*(\d{2,4})\s*gb\b", t) or re.search(r"\b(\d{2,4})\s*gb\s*/\s*(\d{1,2})\s*gb\b", t)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return max(a, b), min(a, b)
    # "128/4GB" (Bristol: "Honor X5C 128/4GB"): el almacenamiento primero y el "gb" solo en la RAM
    m = re.search(r"\b(32|64|128|256|512)\s*/\s*([1-9]|1[0-9]|2[0-4])\s*gb\b", t)
    if m:
        return int(m.group(1)), int(m.group(2))
    # Sin "gb" al final: "4/128", "6gb/128", "4+128" (RAM hasta 24 y almacenamiento de los tamaños comunes)
    m = re.search(r"\b([1-9]|1[0-9]|2[0-4])\s*(?:gb)?\s*[/+]\s*(32|64|128|256|512)\b(?!\s*(?:mb|mp|mah|hz|w)\b)", t)
    if m:
        return int(m.group(2)), int(m.group(1))
    gbs = [int(x) for x in re.findall(r"\b(\d{1,4})\s*gb\b", t)]
    if not gbs:
        return None, None
    alm = max(gbs)
    ram = min((g for g in gbs if g <= 24 and g != alm), default=None)
    m = re.search(r"\b(\d{1,2})\s*\+\s*(\d{1,2})\s*gb\s*ram\b|\bram\s*(\d{1,2})\s*gb", t)
    if m and not ram:
        ram = int(next(g for g in m.groups() if g))
    return (alm if alm >= 16 else None), ram


TAMANOS_TV = {24, 32, 40, 42, 43, 48, 50, 55, 58, 60, 65, 70, 75, 77, 82, 83, 85, 86, 98, 100, 110, 115}


def _pulgadas(t: str) -> Optional[int]:
    m = re.search(r"\b(\d{2,3})(?:[.,]\d)?\s*pulg", t) or re.search(r"\b(?:led|tv|smart|qled|oled|uhd)\s+(\d{2,3})\b", t) \
        or re.search(r"\b(\d{2,3})\s*(?:hd|fhd|uhd|4k|full|qled|led|smart)\b", t)
    if m:
        n = int(m.group(1))
        if 19 <= n <= 115:
            return n
    # Sin la unidad ("TV SAMSUNG 55 QN55S85HAEXPR", "32´´", "43»"): un número suelto que solo puede ser el tamaño, y uno solo.
    # Los muebles "para TV hasta 65" no son de esa medida.
    if re.search(r"\b(hasta|para|p|home|rack|panel|bancada|mueble|soporte|receptor)\b", t):
        return None
    sueltos = {int(x) for x in re.findall(r"(?<![\w.,/-])(\d{2,3})(?![\w.,/-])", t)} & TAMANOS_TV
    return sueltos.pop() if len(sueltos) == 1 else None


_MEDIDAS_NOMBRE = {"1 plaza": "080x190", "plaza y media": "100x190", "1 1/2 plaza": "100x190",
                   "2 plazas": "140x190", "queen": "160x200", "king": "200x200", "super king": "200x200"}


def _medida(t: str) -> Optional[str]:
    """'140x190', '1,40 x 1,90', '160cm x 200cm', '1.58x1.98' -> '140x190' (cm, redondeado a 10)."""
    m = re.search(r"\b(\d(?:[.,]\d{1,2})|\d{2,3})\s*(?:cm|mts?|m)?\s*x\s*(\d(?:[.,]\d{1,2})|\d{2,3})(?:\s*(?:cm|mts?|m))?\b", t)
    if m:
        def cm(x):
            v = float(x.replace(",", "."))
            return v * 100 if v < 10 else v
        a, b = sorted((cm(m.group(1)), cm(m.group(2))))
        if 70 <= a <= 210 and 170 <= b <= 210:
            return f"{int(round(a / 10) * 10):03d}x{int(round(b / 10) * 10)}"
    for k, v in _MEDIDAS_NOMBRE.items():
        if re.search(rf"\b{k}\b", t):
            return v
    return None


def _capacidad(t: str, cat: str) -> Optional[int]:
    litros = r"\b(\d{2,3})\s*(?:l|lt|lts|litros?)\b"
    pats = {"heladeras": litros, "congeladores": litros,
            "lavarropas": r"\b(\d{1,2}(?:[.,]\d)?)\s*(?:kg|kilos?|kgs|kls|k)\b",  # "6K.1000RPM", "7 KLS"
            "motos": r"\b(\d{2,4})\s*(?:cc)?\b"}
    if cat not in pats:
        return None
    if cat == "motos":
        for x in re.findall(r"\b(\d{2,4})\s*cc\b", t) or re.findall(r"\b(50|100|110|125|135|150|160|180|200|250|300|400|500|650|700|900)\b", t):
            return int(x)
        # otra cilindrada suelta (ej. "Hunter 230"), sin confundir con años
        for x in re.findall(r"\b(\d{2,4})\b", t):
            if 50 <= int(x) <= 1300:
                return int(x)
        return None
    m = re.search(pats[cat], t)
    return int(float(m.group(1).replace(",", "."))) if m else None


# Aires acondicionados (03/12/2026). Sin freidoras "de aire", purificadores, cortinas de aire, climatizadores
# evaporativos, colchones inflables ni kits de instalación.
# "Acondicionador" solo puede ser de pelo: hace falta "de aire" o los BTU.
AIRE_RE = (r"\b(aires? acondicionados?|acondicionador(es)? de aire|acond\.? (de )?aire|split)\b|"
           r"\b(aire|aa|a\.a\.?|acondicionador|acond)(?!\w).*\d\s*btu")
# Título que empieza como aire: ahí "sin kit de instalación", "gas ecológico" o "+ soporte" no lo descartan.
EMPIEZA_AIRE_RE = r"(aires? acondicionados?|acondicionador(es)? de aire|acond\.? (de )?aire|split|aa|a\.a\.?)(?!\w)"
NO_AIRE_RE = r"\b(freidora|purificador|cortina|compresor|colchon|inflable|climatizador|deshumidificador|ventilador)\b"
NO_AIRE_SUELTO_RE = r"\b(kit|instalacion|canerias?|canos?|gas|limpiador|cobertor|funda|soporte)\b"
TIPOS_AIRE = (("piso-techo", r"piso\s*/?\s*techo|\bp\s*/\s*t\b"), ("cassette", r"\bcas+et+e?\b"), ("ducto", r"\bductos?\b"),
              ("portatil", r"\bportatil\b"), ("ventana", r"\bventana\b"), ("multi-split", r"\bmulti\s*-?\s*split\b"))


def _btu(t: str) -> Optional[int]:
    m = re.search(r"(?<![\d.])(\d{1,3})[.]?(\d{3})\s*btu", t)
    if not m:  # "Haustec 60.000 Cassette": miles redondos sin decir BTU
        m = re.search(r"(?<![\d.])(\d{1,3})[.]?(000)(?![\d.])", t)
    n = int(m.group(1) + m.group(2)) if m else 0
    return n if 5_000 <= n <= 200_000 else None


def _aire_de_casa(tt: str) -> str:
    """Solo aires de casa (03/12): los compactos comerciales de 120.000 BTU y 380 V quedaban primeros en la
    portada (40 a 55 millones, "15 millones de diferencia") y no le sirven a quien busca un aire."""
    btu = _btu(tt)
    if re.search(r"\b(compacto|rooftop|chiller|trifasico|380\s*v?|380-415\s*v?)\b", tt) or (btu and btu > 60_000):
        return "otros"
    return "aires"


# Lo que el título no dice y el código sí (22/12): Pits escribe "GW-12INVS" o "GW-36PTGM2" sin decir inverter ni piso techo.
TIPOS_AIRE_CODIGO = (("piso-techo", r"\b(gw|af)-?\d{2}pt"), ("cassette", r"\b(gw|af)-?\d{2}ca"),
                     ("dusb", r"\bgw-?(\d{2})?dusb"))  # DUSB: línea de Goodweather que vale el doble que el split; va aparte
INVERTER_AIRE_RE = (r"\binver+ter\b|\binv\.|\d{2}[a-z]{0,4}inv[a-z]{0,2}\b|"  # "AF-12AAINV", "GW-24CAINVSM"
                    r"\bv[a-z]\d{3}h\d|"        # LG: VM, VR y VX son inverter; los On/Off son "CO122H1"
                    r"\bar[47]0f\d{2}|\bar\d{2}bse|\bwind-?\s?free\b")  # Samsung


def _clase_aire(t: str) -> str:
    """'split-inverter', 'portatil-on-off', ... Sin decir inverter (en el título o en el código) se toma como on/off."""
    tipo = next((nombre for nombre, pat in TIPOS_AIRE + TIPOS_AIRE_CODIGO if re.search(pat, t)), "split")
    if tipo == "split" and re.search(r"\bartcool\b|\bvr\d{3}h\d", t):
        tipo = "split-artcool"  # LG Artcool (frente espejado): otra línea, bastante más cara que el split común
    if tipo == "split" and re.search(r"\bwind-?\s?free\b|\bar\d{2}bse", t):
        tipo = "split-windfree"  # Samsung WindFree: ídem
    return f"{tipo}-{'inverter' if re.search(INVERTER_AIRE_RE, t) else 'on-off'}"


def _es_audio(tt: str) -> bool:
    if re.match(OTRO_PRODUCTO_RE, tt) or re.search(NO_AUDIO_RE, tt):
        return False
    if re.search(AUDIO_RE, tt):
        return True
    return bool(re.search(AURICULAR_RE, tt)) and any(tok in MARCAS_AURICULAR for tok in tt.split())


# "Home theater" es también como las tiendas llaman al mueble para la tele (Notável, Abba, HB). Con una marca o una palabra
# de sonido es un equipo; sin ninguna, es el mueble (Stefan, 1/1/2027).
SUENA_RE = (r"\b(parlantes?|speakers?|sound\w*|sonido|barra|bluetooth|canales|subwoofer|dvd|blu ?-?ray|hdmi|rms|watts?|\d+ ?w|[2579] ?[. ] ?[124]|"
            r"sony|samsung|lg|jbl|philips|panasonic|bose|harman|yamaha|pioneer|aiwa|kolke|klipsch|sonos|edifier|logitech|xion|polk|denon|onkyo|tcl|hisense|xiaomi)\b")


def categoria_para_mostrar(categoria: str, titulos: list[str]) -> str:
    """En qué categoría se muestra. Lo demás (nombre, modelo y con quién se compara) no cambia: de eso salen los enlaces."""
    ts = [limpiar(t) for t in titulos]
    if categoria == "audio" and all(re.search(r"\bhome theat(er|re)\b", t) for t in ts) and not any(re.search(SUENA_RE, t) for t in ts):
        return "muebles"
    if categoria == "televisores" and all(re.match(r"combo\b.*(\bpara tv\b|\bsofa\b)", t) for t in ts):
        return "muebles"
    if categoria == "cocinas" and all(re.search(r"\bkit (de )?cocina\b|\bmueble de cocina\b|^maximuebles\b", t) for t in ts):
        return "muebles"
    if categoria == "lavarropas" and all(re.match(r"lava ?vajillas\b", t) for t in ts):
        return "cocinas"
    return categoria


def nombre_para_mostrar(categoria: str, nombre: str) -> str:
    """El mismo cambio que hace `visible` en web/datos.js."""
    if categoria != "muebles" or not re.search(r"\bhome theat(er|re)\b", nombre, re.I):
        return nombre
    resto = re.sub(r"\bhome theat(er|re)\b|\bestante\b|\+?\s*\baspiradora\b( de)?( regalo)?", " ", nombre, flags=re.I)
    return re.sub(r"\b(\S+) \1\b", r"\1", " ".join(f"Mueble para TV {resto}".split()))


def tipo_audio(t: str) -> str:
    """Tipo de equipo de audio, para el nombre del producto."""
    if re.search(AURICULAR_RE, t) and not re.search(r"\b(parlantes?|speaker|altavoz)\b", t):
        return "Auricular"
    if re.search(r"\bhome theat(er|re)\b", t):
        return "Home theater"
    if re.search(r"\b(barra de sonido|soundbar)\b", t):
        return "Barra de sonido"
    if re.search(r"\b(mini ?componentes?|micro ?sistema)\b|\bmhc[ -]?[a-z]*\d", t):
        return "Minicomponente"
    return "Parlante"


# Congeladores de casa (16/12/2026). Sin los comerciales para helados (tapa de vidrio curvo), cámaras,
# repuestos ni combos con heladera. El nombre puede empezar con la marca ("Hisense Congelador ...").
CONGELADOR_RE = r"(\S+ )?(congelador|freezer)(es)?\b"
NO_CONGELADOR_RE = (r"^(bolsas?|bandejas?|para|p/|repuesto|combo|con|termometro|exhibidora?)\b|"
                    r"\b(heladera|refrigerador|helados?|p/ ?hela|mini camara|baldes|exhibidora?|tcon[hp]\d+r?)\b")


def _es_congelador(tt: str) -> bool:
    return bool(re.match(CONGELADOR_RE, tt)) and not re.search(NO_CONGELADOR_RE, tt)


# Cocinas y hornos (18/12/2026): cocinas, anafes, hornos, microondas, campanas y lavavajillas de casa.
# Sin muebles de cocina, utensilios, repuestos, combos ni equipos industriales.
TIPOS_COCINA = (("Lavavajillas", r"lava ?vajillas?|lavaplatos"), ("Microondas", r"(horno )?micro ?-?ondas?"),
                ("Campana", r"campanas?|extractor (de (aire|cocina)|para cocina)|depurador(a|es)?|purificador(?=.*\b(cocina|extractor|[5-9]0 ?cms?)\b)"),
                ("Horno", r"hornos?|hornitos?"),
                ("Anafe", r"anafes?|encimeras?|cooktop|placas?(?=.*\b(gas|\d ?h|hornallas?|indu\w*|infra\w*|vitro\w*|coccion)\b)|"
                          r"cocinas? (anafe|cooktop|encimera)"),
                ("Cocina", r"cocinas?|cocinillas?|coc gas"))
COCINA_RE = r"(\S+ ){0,2}?(" + "|".join(p for _, p in TIPOS_COCINA) + r")\b"
NO_COCINA_RE = (r"^(robots?|kit|juego|jgo|conjunto|combo|mueble|modulo|torre|balanza|mesa|mesada|soporte|repuesto|guantes?|platos?|tapa|para|p/|funda|set|"
                r"accesorios?|bandejas?|mezcladora|griferia|grifo|canilla|bateria|utensilios?|reloj|silla|alfombra|detergente|bacha|pileta|"
                r"organizador|estante|escurridor|termometro|rejilla|parrilla|piedra|timer|cuchillos?|olla|sarten|perilla|quemador|bajo|panel|"
                r"lampara|carro|carrito|base|filtro|manguera|regulador|ducto|cano|tubo|freidora|air ?fryer|licuadora|ventilador|estufa|"
                r"gabinete|armarios?|porta|alacena|aereo|aparador|rack|freezer|heladera|pastillas?|limpiador|abrillantador|sal)\b|"
                r"\b(industrial(es)?|mdf|mdp|modulada|modular|compacta|gabinetes?|juguete|infantil|vivenda|nicho|painel|aereo\d+|balcon\d+|mdl\d+|muneca|didactica|detergente|capsulas|"
                r"salamandra|cajones|cajon|aereos?|alacena|bajo ?mesada|\d+ (puertas|modulos)|cocina .*piezas|hornos? .*a lena|"
                r"\d+ ?p \d+ ?c|tatakua|para pan|panadero|pastelero|rotativo|sin motor|camping|portagarrafa)\b")


# "Horno 42L + licuadora", "placa + ondulador", "horno + anafe": son combos, no se comparan con el producto suelto
COMBO_COCINA_RE = (r"\+\s*(ondulador|licuadora|anafe|horno|microondas|campana|freidora|batidora|cafetera|plancha|parlante|"
                   r"heladera|cocina|multiprocesador\w*|ollas tramontina|juego|set)\b")


def _es_cocina(tt: str, titulo: str = "") -> bool:
    if re.search(COMBO_COCINA_RE, sin_acentos(titulo.lower())):
        return False
    return bool(re.match(COCINA_RE, tt)) and not re.search(NO_COCINA_RE, tt)


def tipo_cocina(t: str) -> str:
    return next((n for n, p in TIPOS_COCINA if re.match(rf"(\S+ ){{0,2}}?({p})\b", t)), "Cocina")


def detectar_categoria(titulo: str, categoria_tienda: Optional[str]) -> str:
    t = limpiar(f"{titulo} {categoria_tienda or ''}")
    tt = limpiar(titulo)
    # "Celular ... + auricular de regalo": lo que viene después del "+" es el regalo
    if _es_audio(limpiar(titulo.split("+")[0])):
        return "audio"
    if _es_congelador(tt):  # antes que accesorios: "congelador ... tapa de vidrio"
        return "congeladores"
    if _es_cocina(tt, titulo):  # antes que accesorios y muebles: "cocina ... tapa de vidrio", "horno de mesa"
        return "cocinas"
    from .pequenos import es_pequeno
    if es_pequeno(tt, titulo):  # antes que accesorios: "licuadora ... vaso de vidrio"
        return "pequenos"
    from .hogar import categoria_hogar
    if h := categoria_hogar(tt, sin_acentos(titulo.lower())):  # ventiladores -> aires; aspiradoras y planchas -> pequenos
        return h
    # 2/1/2027: láminas para iPhone, controles "Split Pad" de consola, porta TV, el kit para apilar lavarropas y colchones inflables
    if re.match(r"(lamina|maleta|control|porta ?tv|kit de apilamiento)\b", tt) or re.match(r"colchon(eta)?\b.*\binflable", tt) \
            or re.search(r"\b(magic (mouse|keyboard)|tv stick|music frame|baby call|microfono)\b", tt):
        return "accesorios"
    # "Cama sommier ..." (Tupi) es un sommier, no un mueble
    if re.match(r"(cama |juego (de )?)?(sommier|somier)\b", tt):
        return "sommiers"
    # "Aire acondicionado ... sin kit", "Split TCL ... +soporte": es el aire, no un accesorio
    if re.match(EMPIEZA_AIRE_RE, tt) and re.search(AIRE_RE, tt) and not re.search(NO_AIRE_RE, tt) \
            and not re.match(r"split(er)?\s+(de|para|hdmi|usb)\b", tt):
        return _aire_de_casa(tt)
    # "Evaporador + Panel ..." (Nissei): es media máquina, no se compara con el aire completo
    if re.match(r"(evaporador|condensador)\b", tt) and not re.search(r"evaporador.*condensador|condensador.*evaporador", tt):
        return "accesorios"
    # Muebles que empiezan con la palabra del mueble (ej. "Rack TV Clásico", "Cabecera tapizada"): antes que accesorios
    es_mueble = re.search(rf"\b({MUEBLE_RE})\b", tt) and not re.search(NO_MUEBLE_RE, tt)
    if es_mueble and re.match(rf"({MUEBLE_RE})\b", tt):
        return "muebles"
    # "Sommier ... Base+Colchón+Cabecera": la cabecera viene en el juego, no es un accesorio
    if re.match(r"(juego (de )?)?(sommier|somier)\b", tt) or re.search(r"\b(combo|conjunto)\b.*\b(sommier|somier)\b", tt):
        return "sommiers"
    # "TV ... SIN SOPORTE" (Tupi) es un televisor sin soporte de pared, no un accesorio
    if re.search(r"\b(funda|cargador|cable|protector|vidrio|soporte|auricular|reloj|smartwatch|tablet|case|rack|"
                 r"cubre|almohada|respaldo|cabecera|repuesto|casco|cubierta|filtro|manguera|bateria|control remoto)\b", re.sub(r"\bsin soporte\b", "", tt)):
        return "accesorios"
    # Hidrolavadoras (lavadoras de alta presión, marca WAP): "hidrolavadora" contiene "lavado" y caía en lavarropas
    if re.search(r"hidro\s*lav|\bhidrol\b|\bwap\b|alta presion|\d+\s*bar\b", tt):
        return "otros"
    if re.search(r"\b(motosierra|motobomba|motoguadana|bicicleta)", tt) or re.search(r"\bmoto\b.*\b(a bateria|infantil|juguete)\b", tt):
        return "otros"
    if re.search(AIRE_RE, tt) and not re.search(NO_AIRE_RE, tt) and not re.search(NO_AIRE_SUELTO_RE, tt):
        return _aire_de_casa(tt)
    if re.search(r"\b(heladera|refrigerador|heladeras)\b", tt):
        return "heladeras"
    if re.search(r"\b(lavarropas?|lavasecarropas?|lavadora|lava y seca)\b", tt):
        return "lavarropas"
    if re.search(r"\b(sommier|somier|colchon|colchones|sommiers)\b", tt) or re.match(r"base\b(?! (de|para) )", tt):
        return "sommiers"
    if re.search(r"\b(celular|smartphone|iphone)\b", tt) or re.search(r"\bmotorola\b", tt):
        return "celulares"
    if re.search(r"\b(moto|motocicleta|scooter|cuatriciclo|motoneta)\b", tt):
        return "motos"
    if re.search(r"\b(celular|smartphone|iphone|galaxy [asz]\d+|redmi|celulares)\b", t):
        return "celulares"
    # "Bancada Lis para TV de 65", "Movelmax Panel de TV Bento", "Home Denver p/ TV hasta 60": el mueble, no la tele
    if re.match(r"(?!tv |televisor|smart )(\w+ )?(home|bancada|panel)\b(?! theat)", tt) and re.search(r"\btv\b", tt):
        return "muebles"
    if re.search(r"\b(tv|televisor|televisores|smart tv)\b", tt):
        return "televisores"
    if es_mueble:
        return "muebles"
    if re.search(r"\b(tv|televisor|televisores|smart tv)\b", t):
        return "televisores"
    # Sin palabra clave en el título: usar la categoría de la tienda
    for cat, pat in (("heladeras", r"heladera"), ("lavarropas", r"lavarropa|lavado"), ("sommiers", r"sommier|colchon"),
                     ("motos", r"\bmotos?\b|motocicleta")):
        if re.search(pat, t):
            return cat
    return "otros"


def _sin_codigo_samsung(t: str) -> str:
    """"a07 sm-a075m/ds" -> "a07": el código repite el modelo. Solo se saca si el nombre comercial también está en el
    título y coincide (A07 con A075, S25 con S938); si no, es el único dato del modelo y se deja.
    Los códigos terminados en 6 son la versión 5G (A17 = A175, A17 5G = A176): si el título no lo dice, se agrega."""
    def sacar(m):
        if not re.search(rf"\b{m.group(1)}(?![a-z0-9])", t):
            return m.group(0)
        return " 5g " if m.group(2) == "6" and not re.search(r"\b5g\b", t) else " "
    nuevo = re.sub(r"\b(?:sm[- ])?([aefm]\d{2})(\d)[a-z]{1,2}(?:/ds)?\b", sacar, t)
    if re.search(r"\bs2\d\b", nuevo):
        nuevo = re.sub(r"\b(?:sm[- ])?s[79]\d{2}[a-z]{1,2}(?:/ds)?\b", " ", nuevo)
    return nuevo


IPHONE = "IPHONE"  # el título dice qué iPhone es: se compara exacto (ver iphones.py)


def atributos(titulo: str, marca: Optional[str] = None, categoria_tienda: Optional[str] = None) -> Atributos:
    # "4+128" (RAM+almacenamiento) -> "4/128" antes de limpiar, que borra el "+"
    t = limpiar(re.sub(r"\b([1-9]|1[0-6])\s*\+\s*(32|64|128|256|512)\b", r"\1/\2", titulo))
    cat = detectar_categoria(titulo, categoria_tienda)
    if cat == "congeladores":
        # "CHB 42A" -> "chb42a", "TOCON350DF" = "TCON350DF", "0513MDRC280FZ" (código interno de Midea) = "MDRC280FZ"
        t = re.sub(r"\btocon", "tcon", t)
        t = re.sub(r"\b\d{4}(?=mdrc)", "", t)
        if "inverter" in t:  # Tokyo: "TCON160DF INVERTER" es el TCON160DFI
            t = re.sub(r"\b(tcon\d{3}df)\b", r"\1i", t)
        t = re.sub(r"\b(cha|chb|cvg|gw|hi|h|hl|cf|fr|ft|tcon|jams|udd|mdrc)[ -](?=\d{2})", r"\1", t)
    if cat == "motos":
        # "TL150-13S" -> "TL 150-13S" (así se lee la cilindrada); sin la velocidad máxima ("115 km/h")
        t = re.sub(r"\b([a-z]{1,10})(\d{3})(?=-|\b)", r"\1 \2", t)
        t = re.sub(r"\b\d{2,3}\s*km\s*/?\s*h\b", " ", t)
    if cat == "cocinas":
        from .cocinas import atributos_cocina
        c = atributos_cocina(titulo, marca)
        return Atributos(cat, c.marca, None, None, None, tuple(sorted(c.linea)), c.codigo, c.medida, None, c.tipo)
    from .hogar import es_ventilador
    if cat == "pequenos" or cat == "aires" and es_ventilador(titulo):
        from .pequenos import atributos_pequeno
        p = atributos_pequeno(titulo, marca)
        return Atributos(cat, p.marca, None, None, None, tuple(sorted(p.linea)), p.codigo, None, None, p.tipo)
    alm, ram = _memoria(t)
    pulg = _pulgadas(t) if cat == "televisores" else None
    cap = _capacidad(t, cat)
    med = _medida(t) if cat == "sommiers" else None
    if cat == "aires":
        cap, med = _btu(t), _clase_aire(t)
    if med and re.search(r"\bcolch", t) and not re.search(r"\b(sommier|somier|juego|base)\b", t):
        med += "-solo-colchon"  # un colchón solo no es lo mismo que el juego base + colchón
    elif med and re.match(r"base\b", t) and not re.search(r"(?<!para )\bcolch", t):  # "base más colchón" es el juego
        med += "-solo-base"  # la base sola tampoco

    m = limpiar(marca) if marca else None
    tokens = t.split()
    if not m or m not in MARCAS:
        m = next((tok for tok in tokens if tok in MARCAS), m)
    if cat == "aires":  # la marca del título manda sobre la que cargó la tienda (Alemania Cell: un Midas como Carrier)
        m = next((tok for tok in tokens if tok in MARCAS), m)
    m = ALIAS_MARCA.get(m, m) if m else None

    # Tokens de modelo: sin marca, ruido, colores, memoria ni pulgadas
    quitar = (set(RUIDO) | COLORES | set(MARCAS) | {"galaxy"}) - {"redmi", "poco", "note"}
    quitar |= {"juego", "base", "lts", "lt", "litros", "kg", "cc", "puertas", "puerta", "p", "frio", "humedo", "seco",
               "no", "frost", "inox", "inoxidable", "carga", "frontal", "superior", "automatico", "automatica",
               "x", "cm", "mts", "y", "medio", "plaza", "plazas", "queen", "king", "unica", "motocicleta", "inverter",
               "heladera", "refrigerador", "congelador", "freezer", "horizontal", "tapa", "tapas", "ciega", "lavarropas", "lavarropa", "lavasecarropas", "moto", "sommier",
               "somier", "colchon", "colhon", "sommiers", "combo", "para", "motoneta", "electrica", "colchones", "cub", "abs"}
    if cat == "sommiers":
        # "B+C+C" (base + colchón + cabecera), abreviaturas de color y "completo" no cambian el modelo
        quitar |= {"floreado", "bordo", "cm", "completo", "b", "c", "cab", "cabecera", "bei", "cel", "rs", "ng", "az",
                   "brd", "gr", "mr", "beige", "cama", "mas", "resortes", "bonell", "alm", "2alm", "almohadas",
                   "por", "separado"}  # juegos armados de Koala: "(base + colchón, por separado)"
        t = re.sub(r"(?<=[a-z])\.", " ", t)  # "BEI." -> "bei"
        t = re.sub(r"\bpillow ?top\b", "pt", t)
        t = re.sub(r"\bpremiun\b", "premium", t)
        t = re.sub(r"\bs\s*/\s*pt\b|\bsin pt\b", " ", t)  # "S/PT" = sin pillow top (el modelo común)
        if re.search(r"\b(premium|top plus)\b", t):
            t = re.sub(r"\bpt\b", " ", t)  # Koala Premium y Top Plus siempre son pillow top
    if cat == "audio":
        # "FLIP6" -> "flip 6", "520 BT" -> "520bt"; sin canales ("2.1", "5.1") ni palabras del tipo de equipo
        t = re.sub(r"\b(flip|charge|go|clip|pulse|xtreme|encore|boombox)(\d)\b", r"\1 \2", t)
        t = re.sub(r"\b(\d{3})\s+bt\b", r"\1bt", t)
        t = re.sub(r"\b\d\.\d(\.\d)?\b", " ", t)
        quitar |= {"parlante", "parlantes", "portatil", "bluetooth", "inalambrico", "inalambricos", "barra", "de", "sonido",
                   "soundbar", "auricular", "auriculares", "audifono", "audifonos", "minicomponente", "mini", "componente",
                   "torre", "home", "theater", "theatre", "speaker", "con", "sistema", "micro", "headphones", "headset",
                   "over", "ear", "in", "on", "tws", "true", "wireless", "zp", "zs", "zl"}
    if cat == "televisores":
        # Lo que unas tiendas dicen y otras no ("Frameless", "C/Chromecast incluido"): no es el modelo
        quitar |= {"frameless", "chromecast", "cromecast", "incluido", "integrado", "wifi", "bluetooth", "hdmi", "usb",
                   "c", "in", "mod", "5.0", str(pulg)}
    quitar |= {str(y) for y in range(2018, 2031)}
    if cat == "celulares":
        # La memoria sin "gb" ("4/128", "6gb/128") y el código de Samsung ("SM-A075M/DS", "A075M" = A07) no son el modelo
        t = re.sub(r"\b([1-9]|1[0-9]|2[0-4])\s*(?:gb)?\s*/\s*(32|64|128|256|512)\b(?!\s*gb)", " ", t)
        if m == "samsung":
            t = _sin_codigo_samsung(t)
        if m == "apple":
            if not alm and (tb := re.search(r"\b([12])\s*t\b", t)):  # "17 PRO MAX 1T"
                alm = int(tb.group(1)) * 1024
            from .iphones import identificar
            if equipo := identificar(titulo):
                return Atributos(cat, m, alm, ram, None, tuple(" ".join(equipo).split()), IPHONE, None, None, None)
    t2 = re.sub(r"\b\d+\s*(gb|tb)\b|\b\d+\s*/\s*\d+\s*gb\b|\b\d{2,3}\s*pulg\b|/", " ", t)
    # medidas primero ("160 x 200cm", "1,40 x 1,90"), después las unidades sueltas
    t2 = re.sub(r"\b\d(?:[.,]\d{1,2})?\s*(?:cm|mts?|m)?\s*x\s*\d(?:[.,]\d{1,2})?(?:\s*(?:cm|mts?|m))?\b|"
                r"\b\d{2,3}\s*(?:cm)?\s*x\s*\d{2,3}(?:\s*x\s*\d{1,2})?(?:\s*cm)?\b", " ", t2)
    t2 = re.sub(r"\b\d+(?:[.,]\d+)?\s*(?:l|lt|lts|litros?|kg|kgs|kilos?|cc|cm|mts?|m)\b", " ", t2)
    if cat != "motos":  # en motos "TL200-XPERT" son dos palabras
        t2 = re.sub(r"(?<=[a-z])-(?=\d)|(?<=\d)-(?=[a-z])", "", t2)  # DC-44 -> dc44
    if cat == "audio":  # potencia, pulgadas del parlante y "BT"/"RMS" no son el modelo ("200W RMS", '6.5"')
        t2 = re.sub(r"\b\d+(?:[.,]\d+)?\s*(?:w|watts?|\")(?=\s|$)|\b(bt|rms|fm|usb)\b", " ", t2)
    modelo = tuple(tok for tok in t2.replace("-", " ").split() if tok not in quitar)
    if cat == "motos":
        # "Full" es otra versión (Free vs Free Full); el tipo de moto (rutera, trail...) cada tienda lo escribe distinto
        modelo = tuple(tok for tok in re.sub(r"[.*]", " ", t2).replace("-", " ").split()
                       if tok not in quitar - {"full", "x"} and tok not in TIPOS_MOTO)
        # sin cilindrada ni códigos internos largos (ej. 5901383an)
        modelo = tuple(tok for tok in modelo if tok != str(cap) and not re.fullmatch(r"\d{6,}[a-z]*", tok))

    # Código de modelo (ej. UN55DU7000, 43S5400A, L32M6-6ARG): letras+números, 5+ caracteres
    codigo = None
    for tok in re.findall(r"\b[a-z0-9]+(?:-[a-z0-9]+)*\b", t):
        compacto = tok.replace("-", "")
        minimo = 6 if cat in ("televisores", "celulares") else 4
        if len(compacto) >= minimo and re.search(r"[a-z]", compacto) and re.search(r"\d{2}", compacto) \
                and not re.fullmatch(r"\d+(gb|tb|mah|mp|hz|w|l|lt|lts|kg|cc|cm|btu|v|rpm)", compacto) \
                and compacto not in ("4k", "5g") \
                and not re.fullmatch(r"ip[x\d]\d", compacto) \
                and not re.fullmatch(r"r\d{2,3}a?|\d+btu\w*", compacto):  # gas refrigerante (R410A, R32)
            codigo = compacto.upper()
            break
    if cat in ("sommiers", "motos"):
        codigo = None
    return Atributos(cat, m, alm, ram, pulg, modelo, codigo, cap, med, tipo_audio(t) if cat == "audio" else None)
