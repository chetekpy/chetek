"""Pequeños electrodomésticos de cocina (18/12/2026): licuadoras, mixers, batidoras, procesadoras, freidoras de
aire, cafeteras, hervidoras, tostadoras, sandwicheras, ollas eléctricas, exprimidores y similares.

Se comparan como las cocinas (ver cocinas.py), dentro de la misma marca:
1. Con código de modelo en los dos: manda el código, aunque una tienda diga "mixer" y otra "licuadora de mano".
2. Sin código: mismo tipo, misma línea ("Chef XL") y los mismos litros, tazas o watts. Si no hay medida, no se une.
3. Uno con código y otro sin: igual que 2, y solo si un único código coincide.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

from .cocinas import MARCAS_COCINA, _MEDIDA_CLARA, _NO_MARCA, _SINONIMOS, mismo_codigo
from .hogar import PLANCHA_DE_COCINA_RE, TIPOS_HOGAR, pulgadas, tipo_hogar
from .normalize import ALIAS_MARCA, COLORES, MARCAS, limpiar, sin_acentos

# El orden importa: "licuadora de mano" es un mixer y "batidora planetaria" una batidora.
TIPOS = (
    ("Mixer", r"mixers?|mini ?-?pimer|minipimer|licuadora (de mano|de inmersion|mixer)|batidora de inmersion|batidora mixer"),
    ("Freidora", r"freidoras?|air ?-?fr[iy]er|airfryer|horno freidora|horno air ?-?fryer"),
    ("Cafetera", r"cafeteras?|maquina de cafe|maquina (de )?espresso"),
    ("Molinillo de café", r"(molinillo|molino|moledor|moledora|molinillos)( electrico)?( (de|para|p/) ?(cafe|granos))"),
    ("Espumador", r"espumador(a)?( de leche)?"),
    ("Hervidora", r"hervidor(a|as|es)?|pavas? (\S+ ){0,3}?electricas?|jarras? (\S+ ){0,3}?(electrica|hervidora)s?"),
    ("Exprimidor", r"exprimidor(a|as|es)?"),
    ("Juguera", r"jugueras?|extractor(a)? (\S+ )?(de )?(jugos?|frutas|citricos)|centrifuga(?=.*(jugo|fruta))"),
    ("Tostadora", r"tostador(a|as|es)?"),
    ("Waflera", r"waff?leras?|maquina (de|para) (waffles?|wafles?)"),
    ("Sandwichera", r"sandwicheras?|sandwichera|mixteras?|grill|multigrill|parrilla electrica|panini"),
    ("Robot de cocina", r"robots? (de )?cocina"),
    ("Vaporera", r"vaporeras?(?=.*(electric|\d ?w\b))"),
    ("Olla eléctrica", r"(olla|ollas) (.{0,25} )?(electrica|arrocera|multifuncion|multicooker|de coccion lenta)s?|arroceras?|multicooker|"
                       r"olla electrica|vaporera electrica"),
    ("Batidora", r"batidoras?|amasadoras?"),
    ("Procesadora", r"(mini ?)?(multi ?-?)?procesador(a|as|es)?(?! (intel|amd|ryzen|cpu|core))|picador(a|as|es)?|picatodo"),
    ("Licuadora", r"(mini ?)?licuadoras?|liquidificador(a)?"),
    ("Panificadora", r"panificadoras?|maquina (de|para) (hacer )?pan"),
    ("Pochoclera", r"pochocleras?|pipoquer(a|as|o)|maquina (de|para) (hacer )?(pochoclos?|palomitas.*|popcorn|pororo)"),
    ("Yogurtera", r"yogurteras?|maquina (de|para) (hacer )?yogurt?h?"),
    ("Omeletera", r"omeleteras?|crepera(s)?|panquequera(s)?|maquina (de|para) (crepes?|panqueques?|donas|cupcakes?)"),
)
_INICIO = r"(\S+ ){0,2}?"
PEQUENO_RE = re.compile(_INICIO + "(" + "|".join(p for _, p in TIPOS) + r")\b")
# Lo que no es el aparato: repuestos, utensilios manuales, equipos de local, sonido y computación
NO_PEQUENO_RE = re.compile(
    r"^(kit|juego|jgo|conjunto|combo|set|vasos?|filtros?|tapa|repuestos?|accesorios?|soporte|funda|molde|papel|bandeja|canasta|"
    r"cuchillas?|aspas?|bowl|bol|espatula|limpiador|descalcificador|capsulas?|cafe|mueble|gabinete|armario|mesa|porta|rejilla|ventilador|cooler|"
    r"notebook|pc|computadora|mother|consola|parlante|microondas|horno(?! (freidora|air))|cocina|anafe|campana|heladera|silla|libro|recetario|base|carrito)\b|"
    r"\b(manual|manuales|industrial(es)?|semi ?-?industrial|comercial|gastronomic[oa]|juguete|infantil|didactic[oa]|muneca|dj|canales|audio|usb mixer|"
    r"italiana|moka|volturno|prensa francesa|embolo|french press|silbador|silbadora|silbato|enlozad[oa]|a pila|"
    r"intel|amd|ryzen|xeon|lga ?\d*|threadripper|cemento|hormigon|concreto|pintura|taladro|forraj\w*|granja|ganado|pasto|ramas|residuos|"
    r"papas? manual|antiadherente para|silicona|de repuesto|cilindrada|a gas|de piso|gastro|panaderia|churros?|algodon|chocolate fondue|"
    r"cobb|metvisa|spolu|paniz|skymsen|italux|metalcubas|gastromaq|sirman|"
    r"de hielo|de vino|de huevos? manual|profesional de mesa \d+ ?kg|\d{2,3} ?kg)\b|"
    r"\b(vaso|jarra|filtro|cuchilla|aspas?|repuesto|tapa|motor|adaptador|bolsas?|papel|molde) (para|p/|de) (licuadora|cafetera|batidora|freidora|air|procesadora|mixer)")
COMBO_RE = re.compile(r"\+ ?(1 )?(hervidor|jarra electrica|plancha|tostador|sandwich|cafetera|licuadora|freidora|horno|anafe|microondas|batidora|"
                      r"ventilador|parlante|aspiradora|olla|exprimidor|set|juego|kit|vajilla)\w*")

_SIN_PEQ = ((r"\bdanny home\b", "dannyhome"), (r"\bair boss\b", "airboss"), (r"\bcat(?= |$)", "caterpillar"), (r"\bberlinger haus\b", "berlingerhaus"), (r"\bair ?-?fr[iy]er\b", "airfryer"), (r"\bb ?& ?d\b", "blackdecker"), (r"\bkitchen aid\b", "kitchenaid"),
            (r"\bhamilton beach\b", "hamilton"), (r"\bhamilton beac?h?\b", "hamilton"), (r"\bdolce ?gusto\b", "dolcegusto"), (r"\bnutri ?bullet\b", "nutribullet"),
            (r"\bespress?o\b|\bexpress?o?\b", "espresso"))
MARCAS_PEQ = MARCAS_COCINA | {
    "oster", "nespresso", "delonghi", "krups", "nutribullet", "magefesa", "sunbeam", "imaco", "taurus", "britania", "wap", "kalley", "lenoxx",
    "agratto", "dellar", "cuori", "coffeemax", "breville", "gaggia", "saeco", "rowenta", "tefal", "proctor", "bella", "princess", "ultracomb", "yelmo",
    "winco", "suono", "telefunken", "liliana", "kanji", "smartlife", "gadnic", "duraband", "nex", "aiwa", "hyundai", "braun", "kenwood", "russell",
    "mondial", "britaniamix", "amoi", "mideia", "bialetti", "flama", "vitamix", "instant", "cosori", "tristar", "orbegozo", "jata", "solac",
    "electrostar", "jam", "midas", "goodweather", "speed", "fama", "prosper", "sokany", "sonifer", "raf", "silvercrest", "dsp", "haeger", "lacor",
    "rebel", "prizm", "satellite", "ecopower", "coby", "roadstar", "consumer", "xtreme", "punktal", "enxuta", "microsonic", "blanik", "everest",
    "caterpillar", "argo", "wahson", "ventos", "emtop", "yato", "deerma", "fanttik", "mova", "tineco", "wasko", "interbras", "homeville", "willpex", "sthor", "prae",
    "singer", "gladiator", "intex", "jisulife", "hdplay", "stihl", "airboss", "italux", "karcher", "xiaomi", "roborock", "ecovacs", "dreame", "ezviz", "lusqtoff", "einhell", "stanley", "gamma", "kojima", "dyson", "rowenta", "level", "gol", "jota", "venti", "delta",
    "spirit", "wahl", "shark", "bissell", "irobot", "tcl", "hisense", "dewalt", "makita", "total", "ingco", "truper", "wadfow", "hoover", "loren", "lorensid", "solaster", "martau", "qualitas", "steamax",
    "consul", "brastemp", "melitta", "outin", "luxor", "krab", "lexical", "molimix", "dlux", "jadever", "onida", "atma", "berlingerhaus", "quick", "dannyhome", "kuvings", "severin", "walita", "fun", "nardelli", "century", "kolke", "tokyo", "dako", "elgin", "wonder"}
MARCAS_PEQ -= {"fun", "nex", "instant", "wonder", "everest", "century", "total"}

_RUIDO = set("""
 licuadora licuadoras batidora batidoras mixer mixers minipimer pimer procesadora procesador procesadores multiprocesadora multiprocesador multi
 alimentos alimento verduras picadora picador picatodo carne robot vaporera wafflera freidora freidoras horno aire airfryer cafetera cafeteras cafe maquina molinillo molino
 moledor hervidora hervidor pava electrica electrico electricas elect elec jarra exprimidor exprimidora juguera extractor jugo jugos frutas citricos
 tostadora tostador sandwichera sandwicheras mixtera grill multigrill parrilla waflera wafle waffle olla arrocera presion panificadora pan pochoclera
 pipoquera espumador leche amasadora planetaria pedestal mano inmersion mesa portatil personal
 a al de del la el en con sin c s y e o p para por un una n x m t i ii con/ cable agua aceite tazas taza jarras vaso vasos vidrio vidr vid plastico acero
 inox inoxidable acrilico cristal tritan litros litro lts lt l ltrs ml kg gr g w watts watt v hz cm velocidades velocidad vel veloc pulso pulsar turbo funcion
 funciones func programas prog potencia niveles digital dig manual tactil touch panel display led pantalla perilla timer temporizador automatica automatico
 automatic autom temperatura temp regulable control negro negra ng neg blanco blanca bl bco rojo roja gris gr silver plata plateado plateada azul verde
 rosa beige crema titanio cromado cromada color full new nueva nuevo mod modelo ref cod reg unica incluye accesorios accesorio acc bowl bol batidor batidores
 cuchillas cuchilla filtro permanente removible desmontable giratoria base antideslizante antiadherente placas placa panes ranuras rebanadas bandeja cesta canasta cesto
 en1 2en1 3en1 4en1 5en1 6en1 apto hielo bivolt profesional capacidad espejado tapa espresso capsulas capsula goteo filtros super max hd simple doble dual grande ceramica
 vertical facil tipo uso hogar domestico power potente rpm bar bares ventana visor inteligente ind industrial
""".split()) - {"max", "simple", "dual", "super", "turbo"}
# Solo para ventiladores, aspiradoras y planchas (hogar.py)
_RUIDO_HOGAR = _RUIDO | set("""
 ventilador ventiladores climatizador circulador techo pared piso pie pedestal columna torre oscilante aspas aspa palas pala helice helices pulg pulgadas plg
 aspiradora aspiradoras aspirador polvo liquido liquidos solido solidos seco humedo bateria recargable inalambrica inalambrico sin bolsa hepa deposito tanque
 plancha planchas ropa vaporizador vaporizadora seca suela golpe robot trapeador limpiador limpieza
""".split())
_GENERICAS = {"plus", "pro", "max", "simple", "dual", "super", "turbo", "mini", "premium", "deluxe", "smart", "chef", "compact", "compacta", "compacto",
              "inverter", "wifi", "retro", "classic", "clasica", "familiar", "duo", "xl", "xxl", "slim", "eco", "gourmet", "style", "home", "kitchen",
              "ultra", "total", "practica", "practic", "bebe", "barista", "walita", "serie", "vapor", "mecanica", "semiautomatica", "sandwich", "fruta", "cooker", "fry", "oven"}
_GENERICAS_HOGAR = _GENERICAS | {"pesado", "liviano", "industrial", "residencial", "luz", "electronico", "clean", "steam", "glide", "easy", "power", "air", "cyclone", "ciclonica"}
_MEDIDA = re.compile(r"\d+([.,]\d+)?(l|lt|lts|ltrs?|litros?|ml|cc|w|kw|watts?|v|hz|cm|cms|mm|kg|kgs|g|gr|grs|vel|veloc\w*|velocidad\w*|min|tazas?|tz|bar|bares|pzs?|pcs|"
                     r"panes|rebanadas|func?|funciones|prog\w*|en1|in1|en|x|niveles|rpm|c|oz|un|uni|hs?|acc|ac|cuch\w*|bat\w*|jarras?|vasos?|s|p|r|t|n|cup|cups|pot\w*)"
                     r"|\d+(pulg|pa|mah|aspas?|palas?)|(pie|techo|pared|mesa)\d+|\d+/\d+v?|\d+([.,]\d+)?|\d+x\d+(x\d+)?(cm)?|\d+v?-\d+v?|\d+w\d+v|\d+l\d+w|\d+[.,]\d+l\w*")
_INTERNO = re.compile(r"t\d{4}|a\d{6}|[a-z]\d{3}")


@dataclass(frozen=True)
class Pequeno:
    tipo: str
    marca: Optional[str]
    codigo: Optional[str]
    linea: frozenset[str]
    medida: Optional[float]   # litros o tazas
    watts: Optional[int]
    texto_linea: str

    @property
    def distintiva(self) -> bool:
        return bool(self.linea - (_GENERICAS_HOGAR if self.tipo in TIPOS_HOGAR else _GENERICAS))


def tipo_pequeno(t: str) -> Optional[str]:
    """El tipo que aparece primero en el título ("batidora mixer 3 en 1 con picadora" es un mixer)."""
    mejor = None
    for orden, (nombre, p) in enumerate(TIPOS):
        m = re.match(rf"(?P<ini>{_INICIO})(?:{p})\b", t)
        if m and (mejor is None or (len(m.group("ini")), orden) < mejor[:2]):
            mejor = (len(m.group("ini")), orden, nombre)
    return mejor[2] if mejor else None


def es_pequeno(tt: str, titulo: str = "") -> bool:
    crudo = sin_acentos(titulo.lower()) if titulo else tt
    return bool(PEQUENO_RE.match(tt)) and not NO_PEQUENO_RE.search(tt) \
        and not COMBO_RE.search(re.sub(r"(procesador\w*( de alimentos)?|picadora\b.{0,20}) ?\+ ?licuadora", "procesadora", crudo))


def _marca(t: str, marca: Optional[str]) -> Optional[str]:
    palabras = re.findall(r"[a-z0-9]+", t)
    m = next((p for p in palabras if p in MARCAS_PEQ or (p in MARCAS and p not in _NO_MARCA)), None)
    if not m and marca:
        m = limpiar(marca)
        for pat, rep in _SINONIMOS + _SIN_PEQ:
            m = re.sub(pat, rep, m)
        m = m.split()[0] if m.split() else None
    return ALIAS_MARCA.get(m, m) if m else None


def _codigo(t: str, marca: Optional[str]) -> Optional[str]:
    if marca == "karcher" and (n := re.search(r"\b(wd|vcl|vc|sc|bv|nt|se|ds|t|fc|rcv|puzzi) ?-?(\d{1,2}(?:/\d)?)( (?:plus|premium|classic|deluxe|easyfix|cyclonic|compact|s|p|v)\b)?", t)):
        return re.sub(r"[ /]", "", n.group()).replace("-", "").upper()
    if marca == "ariete" and (n := re.search(r"\b(9\d{2}) ?[-/] ?(\d{3})\b", t)):  # "929-764" y "929/764"
        return f"{n.group(1)}-{n.group(2)}"
    codigo = None
    for tok in re.findall(r"(?<![a-z0-9.,])[a-z0-9]+(?:-[a-z0-9]+)*(?![a-z0-9])", t):
        partes = [p for p in tok.split("-") if not _MEDIDA_CLARA.fullmatch(p)]
        c = "".join(partes)
        if marca:
            c = re.sub(rf"^{re.escape(marca)}(?=.*\d)", "", c)
        if marca == "midas":
            c = re.sub(r"^md(?=[a-z])", "", c)
        if marca and re.fullmatch(r"(?!pie)[a-z]{1,3}-\d{2,3}", tok):  # Mondial "E-10", "S-07"
            return c.upper()
        if len(c) < 4 or not re.search(r"\d", c) or not re.search(r"[a-z]", c) or _MEDIDA.fullmatch(c) or _INTERNO.fullmatch(c):
            continue
        if re.fullmatch(r"(por|de|con|c|x)\d+\w*|\d+(vel|w|v|l|lts|taz|en1)\w{0,8}", c):
            continue
        if codigo is None:
            codigo = c
        elif (n := re.match(r"[a-z]{4,}", codigo)) and c.startswith(n.group()) and c != codigo:
            codigo = c  # "HAAIRF-10SDN 5.5 LITROS HAAIRF-5SMN": el nombre de otro modelo quedó pegado; el propio va al final
    return codigo.upper() if codigo else None


@lru_cache(maxsize=20_000)
def atributos_pequeno(titulo: str, marca: Optional[str] = None) -> Pequeno:
    t = limpiar(titulo)
    hogar = tipo_hogar(t)
    tipo = hogar or tipo_pequeno(t) or ("Sandwichera" if PLANCHA_DE_COCINA_RE.search(t) else "Electrodoméstico")
    ruido = _RUIDO_HOGAR if hogar else _RUIDO
    ventilador = tipo.startswith(("Ventilador", "Climatizador"))
    for pat, rep in _SINONIMOS + _SIN_PEQ:
        t = re.sub(pat, rep, t)
    t = re.sub(r"[®™°º*]|\.(?!\d)", " ", t)
    m = _marca(t, marca)
    lit = re.search(r"(?<![\d.,a-z])(\d{1,2}(?:[.,]\d{1,2})?) ?(?:l|lt|lts|ltrs?|litros?)\b", t)
    ml = re.search(r"\b(\d{3,4}) ?(?:ml|cc)\b", t)
    taz = re.search(r"\b(\d{1,2}) ?(?:tazas?|tz|cups?)\b", t)
    medida = float(lit.group(1).replace(",", ".")) if lit else int(ml.group(1)) / 1000 if ml else 100 + int(taz.group(1)) if taz else None  # tazas: 112 son 12 tazas
    if ventilador:
        medida = 200 + p if (p := pulgadas(t, m)) else None  # 220 son 20 pulgadas
    w = re.search(r"\b(\d{2,4} |\d{2,4})w(?:atts?)?\b" if ventilador else r"\b(\d{3,4}) ?w(?:atts?)?\b", t)
    tokens = []
    for p in re.split(r"[\s/\-]+", t):
        p = re.sub(r"^\.+|[^a-z0-9]+$", "", p)
        if len(p) < 2 or p in ruido or p in COLORES or p == m or p in tokens or re.search(r"\d", p):
            continue
        tokens.append(p)
    codigo = _codigo(re.sub(r"\b([a-z]{2,}\d)\.(\d)", r"\1\2", t), m)
    if codigo and not hogar:  # "Plancha grill Jam KJ-229" es la misma sandwichera
        tokens = [p for p in tokens if p != "plancha"]
    return Pequeno(tipo, m, codigo, frozenset(tokens), medida, int(w.group(1)) if w else None, " ".join(tokens[:4]))


def misma_linea(a: Pequeno, b: Pequeno) -> bool:
    if a.tipo != b.tipo or not a.distintiva or a.linea != b.linea:
        return False
    if a.medida and b.medida and a.medida != b.medida or a.watts and b.watts and a.watts != b.watts:
        return False
    return bool(a.medida and a.medida == b.medida or a.watts and a.watts == b.watts)


PRECIO_PARECIDO = 1.6


def unir_pequenos(indices: list[int], attrs: dict[int, Pequeno], precios: dict[int, int], union) -> None:
    def igual(i: int, j: int) -> bool:
        return max(precios[i], precios[j]) <= min(precios[i], precios[j]) * PRECIO_PARECIDO and misma_linea(attrs[i], attrs[j])

    bloques = defaultdict(list)
    for i in indices:
        if attrs[i].marca:
            bloques[attrs[i].marca].append(i)
    for idx in bloques.values():
        con = [i for i in idx if attrs[i].codigo]
        sin = [i for i in idx if not attrs[i].codigo]
        for n, i in enumerate(con):
            for j in con[n + 1:]:
                a, b = attrs[i], attrs[j]
                # con el código entero, los litros mal escritos no separan; si uno es prefijo del otro, sí
                if a.codigo == b.codigo or mismo_codigo(a.codigo, b.codigo) and (not a.medida or not b.medida or a.medida == b.medida):
                    union(i, j)
        for n, i in enumerate(sin):
            for j in sin[n + 1:]:
                if igual(i, j):
                    union(i, j)
        for i in sin:
            parecidos = [j for j in con if igual(i, j)]
            if parecidos and all(mismo_codigo(attrs[parecidos[0]].codigo, attrs[j].codigo) for j in parecidos):
                union(i, parecidos[0])


_NOMBRE_MARCA = {"lg": "LG", "ge": "GE", "ftx": "FTX", "blackdecker": "Black+Decker", "kitchenaid": "KitchenAid", "megastar": "Mega Star",
                 "hamilton": "Hamilton Beach", "delonghi": "De'Longhi", "nutribullet": "NutriBullet", "jbl": "JBL", "wap": "WAP"}


def nombre_pequeno(miembros: list[Pequeno]) -> Optional[str]:
    a = max(miembros, key=lambda x: (bool(x.codigo), x.distintiva, x.medida is not None))
    if not a.marca or not (a.codigo or a.distintiva):
        return None
    codigo = min((x.codigo for x in miembros if x.codigo), key=len, default="")
    veces = Counter(p for x in miembros for p in x.linea)
    largo = next((x.texto_linea for x in miembros if x.distintiva), "")
    linea = " ".join(p for p in largo.split() if not codigo or (veces[p] > 1 and len(p) > 2 and p not in codigo.lower()))
    tipo = Counter(x.tipo for x in miembros).most_common(1)[0][0]
    medidas = Counter(x.medida for x in miembros if x.medida)
    medida = medidas.most_common(1)[0][0] if medidas else None
    txt = "" if not medida else f'{medida - 200:g}"' if medida > 200 else "" if 100 < medida < 104 else f"{medida - 100:g} tazas" if medida > 100 else f"{medida:g}L".replace(".", ",")
    marca = _NOMBRE_MARCA.get(a.marca, a.marca.title())
    return " ".join(f"{tipo} {marca} {linea.title()} {codigo} {txt}".split())
