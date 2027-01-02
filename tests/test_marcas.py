"""La más barata de cada marca (web/marcas.js), corrida con Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"
CORRER = """
import fs from "fs";
const { js, l, e, reg } = JSON.parse(fs.readFileSync(0, "utf8"));
const M = await import("data:text/javascript;base64," + Buffer.from(js).toString("base64"));
const ficha = (p) => ({ marca: p.marca }), ayudas = { cat: "televisores", tam: "32", ficha, gs: (n) => "Gs. " + n, enlace: (p) => "/p/" + p.id, dibujo: () => "/dibujo.svg", enTiendas: (p) => `en ${p.ofertas.length} tiendas` };
console.log(JSON.stringify({ tabla: M.porMarca(l, reg, ficha).map((t) => ({ ...t, filas: t.filas.map((f) => [f.marca, f.monto]) })), html: M.panel(l, e, reg, ayudas),
  sirve: [["televisores", { tam: "32" }], ["televisores", { tam: "sin" }], ["televisores", { tam: "32", marca: "lg" }], ["televisores", {}], ["heladeras", { tam: "250" }]].map(([c, f]) => M.sirve(c, f)) }));
"""


def oferta(tienda, planes="", contado=900_000, stock=True, tarjeta=False, titulo="Smart TV 32 HD"):
    return dict(tienda=tienda, titulo=titulo, planes=planes, contado=contado, vale=stock, valeCuota=stock, conTarjeta=tarjeta, imagen=f"https://{tienda}/f.jpg")


def prod(marca, *ofertas):
    return dict(id=marca.lower(), marca=marca, conStock=any(o["vale"] for o in ofertas), unica=len(ofertas) == 1, ofertas=ofertas,
                fotos=[o["imagen"] for o in ofertas], imagenReg=ofertas[0]["imagen"])


def correr(l, reg=False, **e):
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    datos = json.dumps({"js": (WEB / "marcas.js").read_text(encoding="utf-8"), "l": l, "e": e, "reg": reg})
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


def test_sin_registro_no_da_contado_ni_tienda_ni_lo_de_una_sola_tienda():
    for n in (18, 12):
        r = correr(LISTA, n=n)
        for dato in ("911111", "922222", "933333", "944444", "777777", "655555", "61234", "https://c/", "https://d/"):
            assert dato not in r["html"]
    html = correr(LISTA, n=18)["html"]
    assert "https://b/f.jpg" in html and html.count("https://a/f.jpg") == 1   # la foto es de la otra tienda, no de la que da la cuota
    assert correr(LISTA)["tabla"][2]["filas"] == []


def test_el_boton_dice_las_marcas_que_se_suman_de_verdad():
    r = correr(LISTA, n=18)
    assert r["tabla"][0]["suma"] == ["Jet"] and "1 marca más en 18 cuotas" in r["html"]
    con = correr(LISTA, reg=True)["tabla"]
    for x, y in zip(r["tabla"], con):
        assert len(x["filas"]) + len(x["suma"]) == len(y["filas"])
    doce = correr(LISTA, n=12)["html"]   # en 12 no suma ninguna: invita al contado
    assert "en 12 cuotas, gratis" not in doce and "Comparar 4 marcas al contado" in doce
    assert "data-registro" not in correr(LISTA, reg=True)["html"]


def test_una_sola_marca_no_se_compara():
    assert correr(LISTA[:1])["html"] == "" and correr(LISTA[:1], reg=True)["html"] == ""
    # Una pestaña con una sola marca tampoco sale.
    html = correr([LISTA[0], prod("LG", oferta("a", "12x88000"), oferta("b", "12x99000"))])["html"]
    assert 'data-plazo="12"' in html and 'data-plazo="18"' not in html


def test_sin_stock_con_tarjeta_y_reacondicionadas_no_entran():
    l = LISTA + [prod("Sony", oferta("a", "18x1000", stock=False), oferta("b", "18x1000", stock=False)), prod("BAK", oferta("a", "18x2000", tarjeta=True), oferta("b", "18x99000")),
                 prod("Win", oferta("a", "18x3000", titulo="TV reacondicionada"), oferta("b", "18x3000", titulo="TV reacondicionada"))]
    filas = correr(l, reg=True)["tabla"][0]["filas"]
    assert ["BAK", 99000] in filas and not {"Sony", "Win"} & {m for m, _ in filas}


def test_solo_televisores_con_pulgadas_y_sin_marca_elegida():
    assert correr(LISTA)["sirve"] == [True, False, False, False, False]
