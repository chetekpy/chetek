"""Armado de productos de la web (web/datos.js), corrido con Node: qué oferta gana y qué diferencia se muestra."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

DATOS_JS = Path(__file__).resolve().parent.parent / "web" / "datos.js"
COLUMNAS = ["grupo", "categoria", "producto", "tienda", "titulo_tienda", "contado", "precio_lista", "plan_cuota_mas_baja",
            "total_financiado", "recargo_pct", "planes", "url", "tipo_cuotas", "bancos_cuotas", "imagen", "en_stock", "aviso"]
CORRER = """
const vm = require("vm"), fs = require("fs");
const { js, csv } = JSON.parse(fs.readFileSync(0, "utf8"));
const window = {}, r = (t, tipo) => ({ ok: true, headers: { get: () => tipo }, text: async () => t, json: async () => ({}) });
vm.runInNewContext(js, { window, performance, MessageChannel, fetch: async (u) => u.endsWith("comparacion.csv") ? r(csv, "text/plain") : r("", "application/json") });
window.ChetekDatos.cargar().then(({ prods }) => console.log(JSON.stringify({
  ofertas: window.ChetekDatos.mejoresOfertas(prods).map((p) => p.nombre),
  prods: Object.fromEntries(prods.map((p) => [p.nombre, { gana: p.mejorContado.tienda, donde: p.dondeContado, visible: p.visible, desde: p.desde,
    ahorro: p.ahorro, cuotas: p.mejorCuotas && p.mejorCuotas.tienda, orden: p.ofertas.map((o) => o.tienda), conStock: p.conStock,
    gancho: p.cuotaGancho && [p.cuotaGancho.n, p.cuotaGancho.monto, p.cuotaGancho.total] }])) })));
"""


def armar(*filas, categoria="celulares"):
    """filas: (producto, tienda, contado, en_stock) o con (n, monto) de la cuota al final. en_stock "outlet" o "ultimas"
    es en stock con ese aviso."""
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    lineas = [",".join(COLUMNAS)]
    for producto, tienda, contado, stock, *plan in filas:
        n, monto = plan[0] if plan else (0, 0)
        f = dict(grupo=producto, categoria=categoria, producto=producto, tienda=tienda, titulo_tienda=producto, contado=contado,
                 en_stock="1" if stock in ("outlet", "ultimas", "detalles") else stock,
                 aviso=stock if stock in ("outlet", "ultimas", "detalles") else "",
                 url="https://x/" + tienda)
        if n:
            f |= dict(plan_cuota_mas_baja=f"{n} x Gs. {monto:,}".replace(",", "."), total_financiado=n * monto, tipo_cuotas="propia")
        lineas.append(",".join(str(f.get(c, "")) for c in COLUMNAS))
    r = subprocess.run(["node", "-e", CORRER], input=json.dumps({"js": DATOS_JS.read_text(encoding="utf-8"), "csv": "\n".join(lineas)}),
                       capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(r.stdout)


def test_sin_stock_no_gana_ni_agranda_la_diferencia():
    p = armar(("A", "alex", 80, "0"), ("A", "tupi", 100, "1"), ("A", "olier", 130, "1"), ("A", "inverfin", 900, "0"))["prods"]["A"]
    assert (p["gana"], p["donde"], p["desde"], p["ahorro"]) == ("tupi", "Tupi", 100, 30)
    assert p["orden"] == ["tupi", "olier", "alex", "inverfin"]  # las agotadas se siguen mostrando, al final


def test_stock_vacio_es_que_la_tienda_no_informa():
    p = armar(("A", "hogarfeliz", 80, ""), ("A", "tupi", 100, "1"))["prods"]["A"]
    assert (p["gana"], p["ahorro"]) == ("hogarfeliz", 20)


def test_sin_stock_en_ninguna_tienda():
    p = armar(("A", "alex", 80, "0"), ("A", "tupi", 100, "0"))["prods"]["A"]
    assert (p["gana"], p["conStock"], p["ahorro"], p["gancho"]) == ("alex", False, 0, None)


def test_las_cuotas_de_una_agotada_no_ganan():
    p = armar(("A", "alex", 80, "0", (10, 9)), ("A", "tupi", 100, "1", (10, 12)))["prods"]["A"]
    assert p["cuotas"] == "tupi" and p["gancho"] == [10, 12, 120]


def test_portada_cuenta_solo_tiendas_con_stock():
    r = armar(("Tres", "alex", 100, "1"), ("Tres", "tupi", 110, "1"), ("Tres", "olier", 120, "1"),
              ("Dos", "alex", 1000, "1"), ("Dos", "tupi", 1500, "1"), ("Dos", "inverfin", 1900, "0"),
              ("Una", "alex", 1000, "1"), ("Una", "tupi", 1900, "0"))
    assert r["ofertas"] == ["Tres", "Dos"]


def test_outlet_y_ultimas_unidades_no_ganan():
    p = armar(("A", "bristol", 80, "outlet", (18, 5)), ("A", "centralshop", 90, "ultimas", (18, 6)),
              ("A", "tupi", 100, "1", (15, 8)), ("A", "olier", 130, "1"), ("A", "alex", 70, "0"))["prods"]["A"]
    assert (p["gana"], p["ahorro"], p["cuotas"], p["gancho"]) == ("tupi", 30, "tupi", [15, 8, 120])
    assert p["orden"] == ["tupi", "olier", "bristol", "centralshop", "alex"]  # se siguen mostrando, con su cartel


def test_con_detalles_no_gana():
    p = armar(("A", "tupi", 80, "detalles"), ("A", "alex", 100, "1"), ("A", "olier", 130, "1"))["prods"]["A"]
    assert (p["gana"], p["ahorro"], p["orden"]) == ("alex", 30, ["alex", "olier", "tupi"])


def test_si_solo_hay_outlet_se_muestra_igual():
    p = armar(("A", "bristol", 80, "outlet"), ("A", "tupi", 70, "0"))["prods"]["A"]
    assert (p["gana"], p["conStock"]) == ("bristol", True)


def test_sin_contado_va_al_final_y_solo_compite_por_la_cuota():
    p = armar(("A", "tigo", "", "1", (24, 1)), ("A", "tupi", 100, "1", (18, 8)), ("A", "olier", 130, "1", (18, 9)))["prods"]["A"]
    assert (p["gana"], p["desde"], p["ahorro"], p["gancho"][1]) == ("tupi", 100, 30, 1)
    assert p["orden"][-1] == "tigo"


def test_nombre_visible_de_televisores_no_cambia_el_nombre():
    """El nombre limpio es solo para mostrar: los productos siguen separados y con el nombre con el que se arman los enlaces."""
    feo, otro = 'TV Jet 32" je32 sop.', 'TV Win 32" 1366 768 2 vga e isdb'
    filas = [('"' + n.replace('"', '""') + '"', "alex", 900_000, "1") for n in (feo, otro)]  # como va en un CSV
    prods = armar(*filas, categoria="televisores")["prods"]
    assert set(prods) == {feo, otro}
    for nombre, p in prods.items():
        assert p["visible"].startswith("TV ") and p["visible"] != nombre and "sop" not in p["visible"] and "vga" not in p["visible"]
    cel = armar(("Samsung Galaxy A17 128GB", "alex", 900_000, "1"))["prods"]
    assert cel["Samsung Galaxy A17 128GB"]["visible"] == "Samsung Galaxy A17 128GB"


def test_una_imagen_repetida_en_otra_categoria_no_es_la_foto():
    """La tarjeta del aire Tokyo salía en blanco: Universo le pone la misma imagen vacía a un aire y a un iPhone (1/1/2027)."""
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    filas = [("g1", "aires", "Aire Tokyo", "olier", 100, "a.jpg"), ("g1", "aires", "Aire Tokyo", "universo", 110, "vacia.png"), ("g1", "aires", "Aire Tokyo", "alex", 120, "buena.jpg"),
             ("g2", "celulares", "iPhone 16", "olier", 100, "b.jpg"), ("g2", "celulares", "iPhone 16", "universo", 110, "vacia.png"),
             ("g3", "aires", "Aire Jam", "olier", 100, "c.jpg"), ("g3", "aires", "Aire Jam", "universo", 110, "https://www.universo.com.py/storage/images/x.png")]
    csv = "\n".join([",".join(COLUMNAS)] + [",".join(str({"grupo": g, "categoria": c, "producto": n, "tienda": t, "titulo_tienda": n, "contado": p, "imagen": i, "en_stock": "1"}.get(k, "")) for k in COLUMNAS)
                                              for g, c, n, t, p, i in filas])
    js = CORRER.split("window.ChetekDatos.cargar()")[0] + "window.ChetekDatos.cargar().then(({ prods }) => console.log(JSON.stringify(prods.map((p) => [p.nombre, p.imagen]))));"
    r = subprocess.run(["node", "-e", js], input=json.dumps({"js": DATOS_JS.read_text(encoding="utf-8"), "csv": csv}), capture_output=True, text=True, encoding="utf-8", check=True)
    # Nunca la de la más barata (olier): la delataría.
    assert dict(json.loads(r.stdout)) == {"Aire Tokyo": "buena.jpg", "iPhone 16": "", "Aire Jam": ""}


def test_el_producto_se_abre_en_el_plazo_que_se_comparaba():
    """La TV Tokyo 65 (Stefan, 2/1/2027): en la lista de 18 cuotas a 259.000, al abrirla decía 255.000 en 24."""
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    prog = """
import fs from "fs";
globalThis.window = {}; (0, eval)(fs.readFileSync(0, "utf8"));
const o = (tienda, cuota, planes, mas = {}) => ({ tienda, cuota, planes, contado: 3689000, vale: true, valeCuota: true, imagen: tienda + ".jpg", ...mas });
const a = o("bristol", "18 x Gs. 259.000", "18x259000"), b = o("universo", "24 x Gs. 255.000", "24x255000"), t = o("nissei", "18 x Gs. 244.833", "18x244833", { conTarjeta: true }), s = o("x", "18 x Gs. 100.000", "18x100000", { valeCuota: false });
const p = { ofertas: [a, b, t, s], fotos: ["bristol.jpg", "universo.jpg"], cuotaGancho: { n: 24, monto: 255000, total: 6120000, oferta: b } };
const D = window.ChetekDatos, v = D.aPlazo(p, 18), g = v.cuotaGancho;
console.log(JSON.stringify([g.n, g.monto, g.total, g.oferta.tienda, v.fotos, v.base === p, D.aPlazo(p, 24) === p, D.aPlazo(p, 7) === p, D.aPlazo(p, 0) === p, D.aPlazo(v, 24) === p]));
"""
    js = (Path(__file__).resolve().parent.parent / "web" / "datos.js").read_text(encoding="utf-8")
    r = subprocess.run(["node", "--input-type=module", "-e", prog], input=js, capture_output=True, text=True, encoding="utf-8", check=True)
    assert json.loads(r.stdout) == [18, 259000, 4662000, "bristol", ["universo.jpg"], True, True, True, True, True]
