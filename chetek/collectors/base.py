"""Utilidades compartidas por los recolectores."""
from __future__ import annotations

import re
from typing import Iterable

# Patrones de URL (slug) para no descargar todo el catálogo en el prototipo.
# Los ventiladores van con los aires ("Climatización"); aspiradoras y planchas, con los pequeños (18/12/2026)
_VENTILADORES = (r"^(?!(kit|aspa|motor|control|soporte|base|rejilla|repuesto|combo|mini-ventilador-usb)s?-)([a-z0-9]+-){0,1}"
                               r"(ventilador(es)?|turbo-?circulador|circulador(es)?|climatizador(es)?|enfriador-de-aire)(-|$)")
_LIMPIEZA = (r"^(?!(kit|bolsa|filtro|manguera|cepillo|accesorio|repuesto|combo|set|mesa|tabla|soporte)s?-)(?!.*-(pelo|cabello|hojas|bifera|grill|asar|sublima\w*)(-|$))"
                           r"([a-z0-9]+-){0,2}(aspirador(a|as|es)?|planchas?|vaporizador(a|es)?|limpiador(a)?-a-vapor|mopa-a-vapor)(-|$)")
SLUG_CATEGORIAS = {
    "celulares": re.compile(r"^(telefono-)?(celular|smartphone|iphone)", re.I),
    "televisores": re.compile(r"^(tv|televisor|smart-tv)(-|$)", re.I),
    "heladeras": re.compile(r"^(heladera|refrigerador)", re.I),
    # Congeladores (16/12/2026): "congelador-...", "freezer-...", "hisense-congelador-..."
    "congeladores": re.compile(r"^(?!heladera|refrigerador|combo|bolsa|bandeja|para|repuesto)([a-z0-9]+-)?(congelador|freezer)(es)?(-|$)", re.I),
    "lavarropas": re.compile(r"^(lavarropa|lavasecarropa|lava-y-seca|lavadora)", re.I),
    "motos": re.compile(r"^(moto|motocicleta|motoneta|scooter|cuatriciclo)(-|$)", re.I),
    "sommiers": re.compile(r"^(sommier|somier|colchon|juego-de-somm?ier)", re.I),
    # Aires (03/12/2026): "aire-acondicionado-...", "split-haier-...", "aa-split-...", "aire-portatil-..."
    "aires": re.compile(_VENTILADORES + "|" + r"^(?!aire-libre)(aires?|aa|split|acondicionador(es)?-de-aire|acond-de-aire)(-|$)", re.I),
    # Muebles (Stefan, 30/11/2026): living, dormitorio, comedor, oficina. Sin "mesa de planchar", "banco de pesas",
    # "silla de auto" ni utensilios ("kit de cocina").
    "muebles": re.compile(
        r"^(?!mesa-(de|para)-planchar|banco-de-pesas|silla-(de|para)-auto|silla-(de|para)-comer|cama-elastica)"
        r"(living|sofa|sillon|poltrona|puff|mesa|mesita|silla|comedor|juego-de-comedor|juego-de-living|jgo-de-comedor|"
        r"aparador|rack|ropero|placard|guardarropa|escritorio|comoda|cama|cabecera|biblioteca|estante|estanteria|bahiut|"
        r"modular|banqueta|taburete|baul|chaise|esquinero|cristalero|cristalera|botinero|zapatero|zapatera|vajillero|armario|gavetero|cajonero|archivador|"
        r"panel-(?:de-|para-)?tv|mueble|cajonera|cuna|futon|recibidor|butaca|mecedora|divan|camarote|cucheta|repisa|"
        r"alacena|bajo-mesada|tocador|chiffonier|chifonier|banco)(-|$)", re.I),
    # Audio (08/12/2026): parlantes, minicomponentes, barras de sonido, home theater y auriculares
    # Cocinas y hornos (18/12/2026): cocinas, anafes, hornos, microondas, campanas y lavavajillas
    "cocinas": re.compile(
        r"^(?!(kit|juego|conjunto|combo|mueble|modulo|torre|balanza|mesa|soporte|repuesto|guante|plato|tapa|para|funda|set|accesorio)s?-)"
        r"((mini-?)?(cocinas?|cocinillas?|hornos?|hornitos?|anafes?|encimeras?|cooktop|microondas?|micro-ondas|campanas?|"
        r"extractor-de-(aire|cocina)|depurador(a|es)?|purificador-de-cocina|placa-(infrarroja|vitroceramica|de-induccion|a-induccion|electrica)|"
        r"lavavajillas?|lava-vajillas?|lavaplatos)|"
        r"[a-z0-9]+-(microondas?|lavavajillas?|anafes?|cooktop))(-|$)", re.I),
    # Pequeños electrodomésticos de cocina (18/12/2026)
    "pequenos": re.compile(_LIMPIEZA + "|" +
        r"^(?!(kit|juego|conjunto|combo|vaso|filtro|repuesto|accesorio|capsula|molde|tapa|soporte|set|jarra-(?!electrica|hervidora))s?-)"
        r"([a-z0-9]+-){0,1}(mini-?)?(licuadoras?|mixers?|minipimer|batidoras?|amasadoras?|(multi-?)?procesador(a|as|es)?|picador(a|as)?|picatodo|freidoras?|"
        r"air-?fr[iy]er|cafeteras?|maquina-de-cafe|molinillo|espumador(a)?|hervidor(a|as|es)?|pava-electrica|jarra-(electrica|hervidora)|tostador(a|as|es)?|"
        r"sandwicheras?|mixteras?|grill|multigrill|parrilla-electrica|waff?leras?|robot-de-cocina|ollas?-([a-z0-9]+-){0,3}(electrica|arrocera)|arroceras?|multicooker|"
        r"exprimidor(a|as|es)?|jugueras?|extractor-de-(jugo|jugos|frutas)|panificadoras?|pochocleras?|pipoquer(a|o)|yogurteras?|omeleteras?|creperas?)(-|$)", re.I),
    "audio": re.compile(r"^(parlantes?|altavoz|speaker|torre-de-(sonido|audio)|mini-?componentes?|micro-?sistema|"
                        r"barra-de-sonido|soundbar|home-theat(er|re)|auricular(es)?|audifonos?|headset|airpods|"
                        r"jbl|galaxy-buds)(-|$)", re.I),
}
TODAS = list(SLUG_CATEGORIAS)


def locs(sitemap_xml: str) -> list[str]:
    return [u.strip() for u in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", sitemap_xml)]


def filtrar_por_categoria(urls: Iterable[str], categorias: Iterable[str], parte_slug) -> list[str]:
    pats = [SLUG_CATEGORIAS[c] for c in categorias]
    out = []
    for u in urls:
        slug = parte_slug(u)
        if slug and any(p.search(slug) for p in pats):
            out.append(u)
    return out


def a_entero(texto) -> int | None:
    """'1.219.000' -> 1219000; 1037000.01 -> 1037000."""
    if texto is None:
        return None
    if isinstance(texto, (int, float)):
        return int(round(texto))
    digitos = re.sub(r"[^\d]", "", str(texto))
    return int(digitos) if digitos else None
