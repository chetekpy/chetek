"""Filtros y orden de las listas (web/filtros.js), corridos con Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

FILTROS_JS = Path(__file__).resolve().parent.parent / "web" / "filtros.js"
CORRER = """
import fs from "fs";
const { js, l, e, reg } = JSON.parse(fs.readFileSync(0, "utf8"));
const F = await import("data:text/javascript;base64," + Buffer.from(js).toString("base64"));
const r = F.aplicar(l, e, reg);
// La barra y lo que trae cada lista al abrirla.
const hacer = (r) => { const b = F.barra(r, e, reg); return b + [...b.matchAll(/data-lista="(\\w+)"/g)].map((m) => F.opcionesDe(m[1])).join(""); };
console.log(JSON.stringify({ fichas: l.map((p) => F.ficha(p)), lista: r.lista.map((p) => p.nombre), opciones: r.opciones, alFinal: r.alFinal, html: hacer(r) }));
"""


def prod(nombre, categoria="televisores", cuota=None, unica=False, tiendas=3, ahorro=0, pct=0.1, desde=None, titulos=()):
    return dict(nombre=nombre, titulos=list(titulos), categoria=categoria, unica=unica, nConStock=1 if unica else tiendas, ahorro=ahorro, ahorroPct=pct, conStock=True, desde=desde,
                cuotaGancho=cuota and dict(n=18, monto=cuota))


def correr(lista, reg=False, **elegido):
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    datos = json.dumps({"js": FILTROS_JS.read_text(encoding="utf-8"), "l": lista, "e": elegido, "reg": reg})
    r = subprocess.run(["node", "--input-type=module", "-e", CORRER], input=datos, capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(r.stdout)


def test_marca_y_tamano_salen_del_nombre():
    casos = [
        ("televisores", 'TV Samsung 55" UN55U8000H', "Samsung", '55"'), ("televisores", 'TV Tokyo 32" HD Google', "Tokyo", '32"'),
        ("televisores", 'TV 32" FTX32HD4V2', "FTX", '32"'), ("celulares", "iPhone 17 PRO MAX 1024GB", "Apple (iPhone)", "1 TB"),
        ("celulares", "Xiaomi POCO C71 64GB", "Xiaomi", "64 GB"), ("heladeras", "Heladera Midas MDTHX350 350L", "Midas", "Más de 250 a 350 litros"),
        ("lavarropas", "Lavarropas Tokyo Cecilia Inverter 10,5 kg", "Tokyo", "Más de 10 a 13 kg"), ("aires", "Aire Midea Split 12000 BTU Inverter", "Midea", "12.000 BTU"),
        ("sommiers", "Sommier Parana Spring 140x190", "Paraná", "140 x 190"), ("pequenos", "Cafetera De'Longhi Dedica", "De'Longhi", None),
        ("cocinas", "Anafe Tokyo Maravilha 4 hornallas", "Tokyo", "4 hornallas"), ("heladeras", "Heladera HGKD002", "", None),
    ]
    fichas = correr([prod(n, c) for c, n, _, _ in casos])["fichas"]
    assert [(f["marca"], f["medida"] and f["medida"]["texto"]) for f in fichas] == [(m, t) for _, _, m, t in casos]


def test_lo_que_no_dice_el_nombre_sale_de_los_titulos():
    """Stefan, 1/1/2027: la Goodweather GW365 caía en "No lo dice el nombre" y tres tiendas decían 275 litros."""
    casos = [  # categoría, nombre, títulos de las tiendas, tamaño, número que se puede escribir
        ("heladeras", "Heladera Goodweather GW365", ["HELADERA GOODWEATHER GW-365W", "GW-365W 2 PUERTAS 275 litros", "GOODWEATHER 275L. GW-365W"], "Más de 250 a 350 litros", "275 litros"),
        ("heladeras", "Heladera Tcl P286TMN", ["TCL 350L P286TMN", "TCL 350L P286TMC", "TCL 360L. P286TM"], "Más de 250 a 350 litros", "350 litros"),
        ("heladeras", "Heladera Electrolux X", ["SIDE BY 440/473 ERS44", "ELECTROLUX 472 L", "ELECTROLUX 440L"], None, None),  # no se ponen de acuerdo
        ("heladeras", "Heladera Fama H999", ["HELADERA FAMA H-999 NEGRO", "HELADERA FAMA H-999"], None, None),  # un código no dice litros
        ("congeladores", "Congelador Midea MOD. 300", ["Freezer Midea Mod. 300 Inverter"], "Más de 250 a 350 litros", None),
        ("congeladores", "Congelador Midea MOD", ["FREEZER MIDEA MOD 120, 1 TAPA"], "Hasta 150 litros", None),
        ("lavarropas", "Lavarropa X", ["LAVADORA 14KG12PROG"], "Más de 13 a 16 kg", None), ("lavarropas", "Lavarropa Y", ["Lavasecarropas LG 22/16 KL"], "Más de 16 kg", None),
        ("celulares", "Xiaomi 12", ["Redmi Note 12 Pro+256/8GB Blue"], "256 GB", None), ("celulares", "Samsung A17", ["Galaxy A17 Negro / 4GB"], None, None),
        ("celulares", "iPhone 17", ["IPHONE 17 PRO MAX 1T ORANGE"], "1 TB", None), ("aires", "Aire Jam", ["AIRE JAM SPLIT 12.0000BTU"], "12.000 BTU", None),
        ("aires", "Ventilador Tokyo", ["Ventilador de Pie Tokyo 18 3 en 1"], '18"', None), ("aires", "Ventilador Mondial", ["VENTILADOR MESA 30CM SUPER POWER 30"], '12"', None),
        ("sommiers", "Colchon Impacto", ["Colchon Impacto 100x190x15 cm"], "100 x 190", None), ("sommiers", "Colchon Lunasoft", ["LUNASOFT 0.80X1.90X0.20"], "80 x 190", None),
        ("cocinas", "Anafe Midea", ["Anafe Midea a Gas 4 Hr. Inox"], "4 hornallas", None), ("pequenos", "Procesadora Tokyo", ["MULTIPROCESADOR 1.500 LITROS"], None, None),
    ]
    medidas = [f["medida"] or {} for f in correr([prod(n, c, titulos=t) for c, n, t, _, _ in casos])["fichas"]]
    assert [(m.get("texto"), m.get("exacta")) for m in medidas] == [(x, e) for *_, x, e in casos]
    # La marca también se busca en los títulos.
    f = correr([prod("Heladera Lg 300L", "heladeras"), prod("Lavarropa 7kg", "lavarropas", titulos=["LAVARROPAS CANDY 7KG"])])["fichas"]
    assert f[0]["medida"]["exacta"] == "300 litros" and f[1]["marca"] == "Candy"


def test_filtra_y_cuenta():
    l = [prod('TV Samsung 55" A'), prod('TV Samsung 43" B'), prod('TV LG 55" C'), prod('TV 55" D', unica=True)]
    r = correr(l, marca="samsung", tam="55")
    assert r["lista"] == ['TV Samsung 55" A']
    # Cada filtro cuenta con los demás puestos.
    assert {o["clave"]: o["n"] for o in r["opciones"]["marca"]} == {"samsung": 1, "lg": 1, "sin": 1}
    assert {o["clave"]: o["n"] for o in r["opciones"]["tam"]} == {"43": 1, "55": 1}
    assert correr(l, varias="1")["lista"] == [p["nombre"] for p in l[:3]]


def test_lo_de_una_sola_tienda_entra_con_su_cuota():
    # Stefan, 2/1/2027: se tapa la tienda, no la cuota.
    l = [prod("TV A", cuota=300000), prod("TV B", cuota=90000, unica=True), prod("TV C", cuota=100000), prod("TV D", cuota=10, unica=True)]
    assert correr(l, orden="barato")["lista"] == ["TV D", "TV B", "TV C", "TV A"]
    assert correr(l, orden="caro")["lista"] == ["TV A", "TV C", "TV B", "TV D"]
    r = correr(l, precio="c100000")
    assert r["lista"] == ["TV B", "TV C", "TV D"]
    assert {o["clave"]: o["n"] for o in r["opciones"]["precio"]} == {"c50000": 1, "c100000": 3, "c300000": 4}


def test_no_usa_la_tienda():
    js = FILTROS_JS.read_text(encoding="utf-8")
    assert not any(x in js for x in (".ofertas", "mejorContado", "peorContado", "dondeContado", ".fotos", "tiendaNombre"))


def test_el_contado_pide_registro():
    l = [prod("TV A", desde=900000, cuota=90000), prod("TV B", desde=200000, cuota=95000), prod("TV C", desde=100000, cuota=10, unica=True)]
    sin = correr(l)
    # Ni con un enlace compartido: sale igual que sin elegir nada, con candado y sin contar cuántos hay.
    for e in (dict(orden="contado"), dict(precio="k250000"), dict(orden="contado", precio="k250000")):
        assert correr(l, **e) == sin
    assert sin["lista"] == ["TV A", "TV B", "TV C"]
    assert sin["html"].count("🔒") == 2 and not any(o["clave"][0] == "k" for o in sin["opciones"]["precio"])
    con = correr(l, reg=True, orden="contado")
    assert con["lista"] == ["TV C", "TV B", "TV A"] and "🔒" not in con["html"]
    assert correr(l, reg=True, precio="k250000")["lista"] == ["TV B", "TV C"]
    assert correr(l, reg=True, orden="barato")["lista"] == ["TV C", "TV A", "TV B"]


def test_mayor_diferencia_deja_afuera_los_precios_dudosos():
    l = [prod("TV A", ahorro=100), prod("TV B", ahorro=9000, pct=0.84), prod("TV C", ahorro=500), prod("TV D", ahorro=800, tiendas=1)]
    assert correr(l, orden="diferencia")["lista"] == ["TV C", "TV A", "TV B", "TV D"]


def test_cocinas_pide_el_tipo_antes_del_tamano():
    l = [prod("Anafe Tokyo X 4 hornallas", "cocinas"), prod("Anafe Midea Y 2 hornallas", "cocinas"), prod("Horno Midea Z 45L", "cocinas")]
    assert correr(l)["opciones"]["tam"] == []
    r = correr(l, tipo="anafe")
    assert [o["texto"] for o in r["opciones"]["tam"]] == ["2 hornallas", "4 hornallas"]
    assert "Hornallas" in r["html"]


def test_pulgadas_sin_la_unidad():
    from chetek.normalize import atributos
    casos = {"TV SAMSUNG 32´´ SMART HD (LH32) LH32BETBLGKXZP": 32, "TV SAMSUNG 55 QN55S85HAEXPR OLED 4K": 55, "TV LG 43» FHD SMART (43LM)": 43,
             "TELEVISOR HISENSE 32 32A4K": 32, "HOME DALLAS 1.6 FLEX P/ TV HASTA 65": None, 'TV Smart Hisense 110UX 4K Microled Google TV': None}
    assert {t: atributos(t, categoria_tienda="televisores").pulgadas for t in casos} == casos


def test_las_listas_son_propias_y_marcan_lo_elegido():
    """La lista del iPhone queda abierta al elegir (Stefan, 1/1/2027): cada filtro abre una nuestra."""
    l = [prod('TV Samsung 55" A'), prod('TV LG 43" B'), prod('TV LG 55" C')]
    h = correr(l, tam="55")["html"]
    assert "<select" not in h and "<option" not in h
    assert 'data-v="55" aria-selected="true"' in h and 'data-v="43" aria-selected="false"' in h
    assert h.count('aria-selected="true"') == 4  # una por lista: marca, pulgadas, precio y orden
    assert "<small>Pulgadas</small><span>55&quot;</span>" in h


def test_anda_en_iphone_viejos():
    """La búsqueda hacia atrás en una expresión regular deja sin filtros a los iOS anteriores a 16.4."""
    codigo = [x for x in FILTROS_JS.read_text(encoding="utf-8").splitlines() if not x.startswith("//")]
    assert not any("(?<" in x for x in codigo)


def test_litros_de_la_ficha_y_de_otra_ficha_del_mismo_modelo():
    """Stefan, 1/1/2027: "su capacidad no esta ya en su nombre". La Fama H-300 es de 212 litros según la ficha de Inverfin."""
    l = [prod("Heladera Fama H300", "heladeras", titulos=["HELADERA FAMA H-300"]), prod("Heladera Electrolux ERS44F6Y5AI", "heladeras", titulos=["472 L - ERS44F6Y5AI", "440L ERS44F6Y5AI"]),
         prod("Heladera QTFRI75", "heladeras", titulos=["FRIGOBAR QUANTA QTFRI75"]), prod("Heladera QTFRI75 75L", "heladeras", titulos=["QUANTA 75L QTFRI75"]),
         # el mismo código con litros distintos, y el mismo código en otra marca: no se completa
         prod("Heladera Lg GX12345", "heladeras", titulos=[]), prod("Heladera Lg GX12345 300L", "heladeras"), prod("Heladera Lg GX12345 500L", "heladeras"),
         prod("Heladera Midea ZZ777", "heladeras"), prod("Heladera Jam ZZ777 300L", "heladeras")]
    assert [(f["medida"] or {}).get("exacta") for f in correr(l)["fichas"]] == ["212 litros", "440 litros", "75 litros", "75 litros", None, "300 litros", "500 litros", None, "300 litros"]
    # Un celular viene en varias memorias: no se completa.
    c = [prod("Celular Tcl T522A", "celulares"), prod("Celular Tcl T522A 128GB", "celulares")]
    assert correr(c)["fichas"][0]["medida"] is None


def test_en_litros_kilos_y_memoria_mandan_las_tiendas():
    """Nuestro nombre tenía los kilos del secado, un pedazo del código o el número de una sola tienda."""
    casos = [
        ("lavarropas", "Lavarropa Samsung WD22T 13kg", ["SAMSUNG 22KG SECADO 13KG", "Samsung 22/13 kg WD22T"], "22 kg"),
        ("lavarropas", "Lavarropa Tcl P610FL 10kg", ["TCL 10,5kg P610FL", "TCL 10.5KG P610FL"], "10,5 kg"),
        ("lavarropas", "Lavarropa James 10kg", ["JAMES 10KG", "JAMES 12KG"], "10 kg"),  # empate: queda el nombre
        ("heladeras", "Heladera Electrolux IT70S 580L", ["508LTS IT70S", "508L IT70S", "IT70S 580 LITROS"], "508 litros"),
        ("heladeras", "Heladera Ecosilkon RF052 300L", ["REFRIGERADOR CARNICERO RF-052, 1.300L"], "1300 litros"),
        ("pequenos", "Hervidora Speed SJE15L 1,5L", ["SPEED 1.5L SJE1.5L", "Speed SJE1.5LII-BC 1.5 L"], "1,5 litros"),
    ]
    f = correr([prod(n, c, titulos=t) for c, n, t, _ in casos])["fichas"]
    assert [x["medida"]["exacta"] for x in f] == [e for *_, e in casos]
    f = correr([prod("Tcl K70 POWER 16GB", "celulares", titulos=["TCL K70 POWER 256 ROM 16GB RAM"])])["fichas"]
    assert f[0]["medida"]["texto"] == "256 GB"


def test_climatizacion_cada_cosa_con_su_medida():
    """Stefan, 1/1/2027: "173 me parece mucho". El aire va en BTU, el ventilador en pulgadas y el climatizador en litros."""
    casos = [("Ventilador Britania", ["BRITANIA VENTILADOR DE PIE 40CM"], "Ventilador de pie", '16"'),
             ("Ventilador de techo Tokyo", ["VENTILADOR DE TECHO TOKYO 56-7VEL CAJA METAL"], "Ventilador de techo", '56"'),
             ("Ventilador Tokyo", ["VENTILADOR DE PIE TOKYO 16-3 ASPAS T3420"], "Ventilador de pie", '16"'),
             ('Ventilador de pie Enxuta Altura Diametro 55"', ["VENTILADOR DE PIE ENXUTA 140 CM DE ALTURA CON 40 CM DE DIAMETRO NEGRO"], "Ventilador de pie", '16"'),
             ("WAHSON VENTILADOR DE TECHO M/P", ["WAHSON VENTILADOR DE TECHO M/P"], "Ventilador de techo", '56"'),  # de la ficha
             ("Climatizador Vankool", ["Climatizador de Aire Vankool VAB025-DC 85 W 220v - 13 L"], "Climatizador", "Más de 10 a 40 litros"),
             ("Aire Heiko", ["AIRE ACONDICIONADO INVERTER HEIKO HKI-1822060 220V"], "Aire acondicionado", "18.000 BTU"),
             ("Ventilador tipo torre Hausberg", ["Ventilador tipo torre 84 cm. Hausberg"], "Ventilador de torre", None),
             ("Ventilador Airboss AB42", ["VENTILADOR AXIAL INDUSTRIAL AB-42 AIR BOSS"], "Otro ventilador", None)]  # un código no es una medida
    l = [prod(n, "aires", titulos=t) for n, t, *_ in casos]
    f = correr(l)["fichas"]
    assert [(x["tipo"], (x["medida"] or {}).get("texto")) for x in f] == [(t, m) for *_, t, m in casos]
    assert not correr(l)["opciones"]["tam"]  # primero el tipo
    assert not correr(l, tipo="ventilador de torre")["opciones"]["tam"]


def test_el_tipo_sale_de_los_titulos_de_las_tiendas():
    casos = [("heladeras", "VINERA TERMOELECTRICA NAPPO 8 BOTELLAS", "Vinera"), ("heladeras", "FRIGOBAR NAPPO 50L", "Frigobar"), ("heladeras", "VISICOOLER MIDEA 300 LTS", "Exhibidora"),
             ("heladeras", "HELADERA SIDE BY SIDE LG 600L", "Side by side y 3 o 4 puertas"), ("heladeras", "HELADERA MIDEA 300L 2 PUERTAS", "Heladera"),
             ("lavarropas", "SAMSUNG LAVASECARROPAS 22/13 KG", "Lavasecarropas"), ("lavarropas", "LAVARROPAS SEMIAUTOMATICO 10KG", "Semiautomático"), ("lavarropas", "LAVARROPAS 8KG C/FRONTAL", "Carga frontal"),
             ("congeladores", "CONGELADOR HORIZONTAL 200L", "Horizontal"), ("motos", "TRICICLO MOTOCARGA 200CC", "Motocarga")]
    f = correr([prod("X", c, titulos=[t]) for c, t, _ in casos])["fichas"]
    assert [x["tipo"] for x in f] == [e for *_, e in casos]


def test_una_vinera_sin_litros_no_es_un_dato_que_falte():
    l = [prod("Heladera Midea 300L", "heladeras", titulos=["HELADERA MIDEA 300L"]), prod("Heladera LG 400L", "heladeras", titulos=["HELADERA LG 400L"]), prod("Vinera", "heladeras", titulos=["VINERA NAPPO 8 BOTELLAS"])]
    assert "sin" not in [o["clave"] for o in correr(l)["opciones"]["tam"]]
