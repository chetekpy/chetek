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


def prod(nombre, categoria="televisores", cuota=None, unica=False, tiendas=3, ahorro=0, pct=0.1, desde=None):
    return dict(nombre=nombre, categoria=categoria, unica=unica, nConStock=1 if unica else tiendas, ahorro=ahorro, ahorroPct=pct, conStock=True, desde=desde,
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


def test_filtra_y_cuenta():
    l = [prod('TV Samsung 55" A'), prod('TV Samsung 43" B'), prod('TV LG 55" C'), prod('TV 55" D', unica=True)]
    r = correr(l, marca="samsung", tam="55")
    assert r["lista"] == ['TV Samsung 55" A']
    # Cada filtro cuenta con los demás puestos.
    assert {o["clave"]: o["n"] for o in r["opciones"]["marca"]} == {"samsung": 1, "lg": 1, "sin": 1}
    assert {o["clave"]: o["n"] for o in r["opciones"]["tam"]} == {"43": 1, "55": 1}
    assert correr(l, varias="1")["lista"] == [p["nombre"] for p in l[:3]]


def test_lo_de_una_sola_tienda_no_da_pistas_de_su_precio():
    l = [prod("TV A", cuota=300000), prod("TV B", cuota=90000, unica=True), prod("TV C", cuota=100000), prod("TV D", cuota=10, unica=True)]
    assert correr(l, orden="barato")["lista"] == ["TV C", "TV A", "TV B", "TV D"]
    assert correr(l, orden="caro")["lista"] == ["TV A", "TV C", "TV B", "TV D"]
    r = correr(l, precio="c100000")
    assert r["lista"] == ["TV C"]
    assert {o["clave"]: o["n"] for o in r["opciones"]["precio"]} == {"c100000": 1, "c300000": 2}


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
