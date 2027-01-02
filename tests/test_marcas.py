"""La más barata de cada marca (web/marcas.js), corrida con Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"
CORRER = """
import fs from "fs";
const { js, l, e, reg, cat } = JSON.parse(fs.readFileSync(0, "utf8"));
const M = await import("data:text/javascript;base64," + Buffer.from(js).toString("base64"));
const ficha = (p) => ({ marca: p.marca, tipo: p.tipo || "", medida: p.medida || { u: "pulg", clave: "32", texto: '32"' } }), ayudas = { cat, ficha, gs: (n) => "Gs. " + n, enlace: (p) => "/p/" + p.id, dibujo: () => "/dibujo.svg", enTiendas: (p) => `en ${p.ofertas.length} tiendas` };
console.log(JSON.stringify({ tabla: M.porMarca(l, reg, ficha).map((t) => ({ ...t, filas: t.filas.map((f) => [f.marca, f.monto]) })), html: M.panel(l, e, reg, ayudas),
  parecidos: M.parecidos({ ...l[0], categoria: cat }, l, reg, ayudas), clases: M.porClase(l, cat, ficha).clases.map(([c, v]) => [c, v.length]), sin: M.porClase(l, cat, ficha).sin,
  sirve: [["televisores", { tam: "32" }], ["televisores", { tam: "sin" }], ["televisores", { tam: "32", marca: "lg" }], ["televisores", {}], ["muebles", { tam: "250" }]].map(([c, f]) => M.sirve(c, f)) }));
"""


def oferta(tienda, planes="", contado=900_000, stock=True, tarjeta=False, titulo="Smart TV 32 HD"):
    return dict(tienda=tienda, titulo=titulo, planes=planes, contado=contado, vale=stock, valeCuota=stock, conTarjeta=tarjeta, imagen=f"https://{tienda}/f.jpg")


def prod(marca, *ofertas):
    return dict(id=marca.lower(), marca=marca, conStock=any(o["vale"] for o in ofertas), unica=len(ofertas) == 1, ofertas=ofertas, desde=min(o["contado"] for o in ofertas),
                fotos=[o["imagen"] for o in ofertas], imagenReg=ofertas[0]["imagen"], cuotaGancho={"n": 18})


def correr(l, reg=False, cat="televisores", **e):
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    datos = json.dumps({"js": (WEB / "marcas.js").read_text(encoding="utf-8"), "l": l, "e": e, "reg": reg, "cat": cat})
    r = subprocess.run(["node", "--input-type=module", "-e", CORRER], input=datos, capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(r.stdout)


LISTA = [
    prod("Tokyo", oferta("a", "12x90000 | 18x70000", 911_111), oferta("b", "12x95000", 922_222)),
    prod("LG", oferta("a", "12x88000", 933_333), oferta("b", "18x80000", 944_444)),
    prod("Jet", oferta("c", "18x61234", 777_777)),                                    # en una sola tienda
    prod("HYE", oferta("d", "", 655_555)),                                            # solo contado, una sola tienda
]


def test_cada_plazo_se_compara_solo_con_ese_plazo():
    t = {x["n"]: x for x in correr(LISTA, reg=True)["tabla"]}
    assert t[18]["filas"] == [["Jet", 61234], ["Tokyo", 70000], ["LG", 80000]] and t[18]["sin"] == ["HYE"]
    assert t[12]["filas"] == [["LG", 88000], ["Tokyo", 90000]] and t[12]["sin"] == ["HYE", "Jet"]
    assert t[0]["filas"][0] == ["HYE", 655555] and len(t[0]["filas"]) == 4


def test_sin_registro_no_da_contado_ni_tienda():
    for n in (18, 12):
        r = correr(LISTA, n=n)
        for dato in ("911111", "922222", "933333", "944444", "777777", "655555", "https://c/", "https://d/"):
            assert dato not in r["html"]
    html = correr(LISTA, n=18)["html"]
    assert "https://b/f.jpg" in html and html.count("https://a/f.jpg") == 1   # la foto es de la otra tienda, no de la que da la cuota
    assert correr(LISTA)["tabla"][2]["filas"] == []


def test_lo_de_una_sola_tienda_entra_con_su_cuota_y_sin_la_tienda():
    r = correr(LISTA, n=18)
    assert r["tabla"][0]["filas"][0] == ["Jet", 61234] and "en 1 tiendas" in r["html"] and "2 o más tiendas" not in r["html"]


def test_parecidos_de_lo_que_esta_en_una_sola_tienda():
    jet = [LISTA[2], *LISTA[:2], LISTA[3]]
    html = correr(jet)["parecidos"]   # solo da 18 cuotas: se compara ahí, con las otras marcas
    assert "Otras teles de 32&quot;" in html and "18 cuotas" in html and "Esta: <b>Gs. 61234</b>" in html
    assert "<b>Tokyo</b>" in html and "Gs. 8766 más" in html and "<b>LG</b>" in html and "<b>HYE</b>" not in html
    for dato in ("911111", "922222", "933333", "944444", "777777", "https://c/"):
        assert dato not in html
    assert "cat=televisores&amp;tam=32" in html
    # Sin otras marcas, de otro tamaño o sin saber la suya, no se inventa.
    assert correr(jet[:1])["parecidos"] == "" and correr([jet[0], LISTA[3]])["parecidos"] == ""
    assert correr([dict(LISTA[2], medida={"u": "pulg", "clave": "50", "texto": '50"'}), *LISTA[:2]])["parecidos"] == ""
    assert correr([dict(LISTA[2], marca="", id="x"), *LISTA[:2]])["parecidos"] == ""


def test_el_boton_dice_las_marcas_que_se_suman_de_verdad():
    jet = prod("Jet", oferta("c", "18x50000", 900_000))   # sin interés: su cuota por 18 diría el contado
    lista = [*LISTA[:2], jet, LISTA[3]]
    r = correr(lista, n=18)
    assert r["tabla"][0]["suma"] == ["Jet"] and "1 marca más en 18 cuotas" in r["html"]
    con = correr(lista, reg=True)["tabla"]
    for x, y in zip(r["tabla"], con):
        assert len(x["filas"]) + len(x["suma"]) == len(y["filas"])
    doce = correr(lista, n=12)["html"]   # en 12 no suma ninguna: invita al contado
    assert "en 12 cuotas, gratis" not in doce and "Comparar 4 marcas al contado" in doce
    assert "data-registro" not in correr(lista, reg=True)["html"]


def test_una_sola_marca_no_se_compara():
    assert correr(LISTA[:1])["html"] == "" and correr(LISTA[:1], reg=True)["html"] == ""
    # Una pestaña con una sola marca tampoco sale.
    html = correr([LISTA[0], prod("LG", oferta("a", "12x88000"), oferta("b", "12x99000"))])["html"]
    assert 'data-plazo="12"' in html and 'data-plazo="18"' not in html


def test_sin_stock_con_tarjeta_y_reacondicionadas_no_entran():
    l = LISTA + [prod("Sony", oferta("a", "18x1000", stock=False), oferta("b", "18x1000", stock=False)), prod("BAK", oferta("a", "18x2000", tarjeta=True), oferta("b", "18x99000")),
                 prod("Win", oferta("a", "18x3000", titulo="TV reacondicionada"), oferta("b", "18x3000", titulo="TV reacondicionada"))]
    r = correr(l, reg=True, n=18, todas=True)
    assert ["BAK", 99000] in r["tabla"][0]["filas"] and "<b>BAK</b>" in r["html"] and "<b>Sony</b>" not in r["html"] and "<b>Win</b>" not in r["html"]


def test_solo_con_tamano_y_sin_marca_elegida():
    assert correr(LISTA)["sirve"] == [True, False, False, False, False]


def clase(cat, titulo, tipo=""):
    r = correr([dict(prod("X", oferta("a", titulo=titulo)), tipo=tipo)], cat=cat)
    return r["clases"][0][0] if r["clases"] else "no se sabe" if r["sin"] else "afuera"


def test_se_compara_lo_mismo_con_lo_mismo():
    casos = [
        ("heladeras", "HELADERA LG 317L F/S GT29WPY", "Frío seco"), ("heladeras", "HELADERA MIDAS 350 LTS - 2P F/H", "Frío húmedo"),
        ("heladeras", "Heladera Beko Side by Side 541 Lts", "Side by side y 3 o 4 puertas"), ("heladeras", "GOODWEATHER HELADERA 2P 240L BCO", "no se sabe"),
        ("congeladores", "JAMES CONGELADOR 1P 410L HORIZ BCO", "Horizontales"), ("congeladores", "CONGELADOR MIDEA 220L INVERTER", "no se sabe"),
        ("lavarropas", "MUELLER LAVARROPA AUT. C/S 11K BCO", "Carga superior, automáticos"), ("lavarropas", "Lavarropas LG 9 kg Carga Frontal", "Carga frontal"),
        ("lavarropas", "LAVARROPA CONSUMER DOBLE TANQUE 10 KILOS", "Semiautomáticos"), ("lavarropas", "HISENSE LAVASECARROPAS C/F 12/8KG INV.", "no se sabe"),
        ("celulares", "Celular Samsung Galaxy A18 4/128GB", "4 GB de RAM"), ("celulares", "Celular Realme C71 128GB/6GB", "6 GB de RAM"),
        ("celulares", "CELULAR MOTOROLA G06 4GB 256GB", "4 GB de RAM"), ("celulares", "Apple iPhone 16 128 GB Azul", "no se sabe"),
        ("sommiers", "COLCHON DORMILON BORDO 140X190 CM", "Solo colchón"), ("sommiers", "BASE+COLCHON FA NEW COMFORT 160X200", "Sommier"),
        ("sommiers", "COMBO DORMITORIO SOMMIER ENJOY + AIRE JAM", "afuera"), ("motos", "MOTOCARGA KENTON TRANSPORTER 210", "afuera"), ("motos", "Moto Star XVR 150", "Motos"),
    ]
    assert [(c, t, clase(c, t)) for c, t, _ in casos] == casos
    assert clase("cocinas", "Cocina a Gas Jam Eva 5 Hornallas 86L", "Cocina") == "Con horno, a gas" and clase("cocinas", "Cocina a gas 4H de mesa", "Cocina") == "De mesa, a gas"
    assert clase("cocinas", "Anafe Tokyo 2 Inducción + 2 Infrarrojos", "Anafe") == "no se sabe"


def test_split_inverter_aparte():
    def aire(marca, titulo, monto):
        return dict(prod(marca, oferta("a", f"12x{monto}", titulo=titulo), oferta("b", f"12x{monto + 1}", titulo=titulo)), nombre="Aire " + marca, medida={"texto": "12.000 BTU"})
    l = [aire("Midea", "Aire split inverter 12000", 250000), aire("LG", "Aire split inv 12000", 300000), aire("Jam", "Aire split 12000", 150000), aire("Gree", "Aire split 12000", 160000)]
    r = correr(l, cat="aires", clase="Split inverter")["html"]
    assert "Midea" in r and "Jam" not in r and "Aires acondicionados de 12.000 BTU: el más barato de cada marca" in r
    assert "no dicen que sea inverter" in correr(l, cat="aires", clase="Split común")["html"]


def test_sin_registro_la_cuota_no_delata_el_contado():
    l = LISTA[:2] + [prod("Kenton", oferta("a", "18x50000", 900_000), oferta("b", "18x60000", 950_000))]   # 18 x 50.000 es justo el contado
    r = correr(l, n=18)
    assert "Kenton" in r["tabla"][0]["suma"] and "50000" not in r["html"]
    assert ["Kenton", 50000] in correr(l, reg=True)["tabla"][0]["filas"]
