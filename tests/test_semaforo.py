"""Semáforo de precios: compara el mismo plazo y no pinta de rojo una diferencia mínima."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

DATOS = Path(__file__).resolve().parent.parent / "web" / "datos.js"


def _colores(ofertas, como="cuotas", n=18):
    codigo = """
const fs = require("fs"); global.window = {};
eval(fs.readFileSync(process.argv[1], "utf8"));
const [ofertas, como, n] = JSON.parse(process.argv[2]);
const s = window.ChetekDatos.semaforo({ ofertas, cuotaGancho: { n } }, como);
console.log(JSON.stringify(s && s.lista.map((x) => [x.monto, x.color])));
"""
    r = subprocess.run(["node", "-e", codigo, str(DATOS), json.dumps([ofertas, como, n])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _o(planes="", contado=1000000, vale=True, tarjeta=False):
    return {"planes": planes, "contado": contado, "vale": vale, "valeCuota": vale, "conTarjeta": tarjeta}


pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")


def test_bueno_medio_y_caro_en_el_mismo_plazo():
    assert _colores([_o("12x247000 | 18x189000"), _o("18x169000"), _o("18x215000"), _o("12x100000")]) == [
        [169000, "bueno"], [189000, "medio"], [215000, "caro"]]


def test_un_solo_precio_no_lleva_color():
    assert _colores([_o("18x169000"), _o("12x200000")]) is None


def test_casi_iguales_son_todos_buenos():
    assert _colores([_o("18x100000"), _o("18x100000"), _o("18x102000")]) == [[100000, "bueno"], [100000, "bueno"], [102000, "bueno"]]


def test_una_diferencia_minima_no_es_roja():
    assert _colores([_o("18x10000"), _o("18x12500")]) == [[10000, "bueno"], [12500, "medio"]]


def test_sin_stock_y_tarjeta_no_cuentan():
    assert _colores([_o("18x90000", vale=False), _o("18x80000", tarjeta=True), _o("18x100000"), _o("18x130000")]) == [[100000, "bueno"], [130000, "caro"]]


def test_contado():
    assert _colores([_o(contado=2000000), _o(contado=2500000)], "contado") == [[2000000, "bueno"], [2500000, "caro"]]


def test_sin_registro_no_se_pinta_el_contado():
    app = (DATOS.parent / "app.js").read_text(encoding="utf-8")
    panel = app[app.index("function panel(p)"):app.index("function tabla(p)")]
    assert "D.niveles(p)" in panel and "contado" not in panel and "tiendaNombre" not in panel
    datos = DATOS.read_text(encoding="utf-8")
    niveles = datos[datos.index("function niveles(p)"):datos.index("// Las mejores ofertas de la semana")]
    assert 'semaforo(p, "cuotas")' in niveles and "contado" not in niveles and "tiendaNombre" not in niveles


def test_en_la_tabla_nada_queda_sin_clasificar_y_sin_credito_propio_va_al_fondo():
    app = (DATOS.parent / "app.js").read_text(encoding="utf-8")
    tabla = app[app.index("function tabla(p)"):app.index("// Ventas de Electroban")]
    for motivo in ("sin stock", "solo contado", "otro plazo", "solo cuotas", "único precio"):
        assert motivo in tabla
    assert "has(o) ? 0 : porTarjeta(o) ? 2 : sinCredito(o) ? 3 : 1" in tabla and "Sin crédito propio" in tabla
