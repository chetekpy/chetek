"""El enlace de Electroban abre el WhatsApp de ventas solo si está prendido y el producto está en la lista (29/12/2026)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"
PRUEBA = """
import { PRODUCTOS, deVentas, chat } from "./web/electroban.js";
const lista = { 20693: ["Teléfono Celular Xiaomi 8/256GB & funda", "ABC-1"] }, u = "https://www.electroban.com.py/producto/";
const v = deVentas(u + "20693/telefono", lista);
console.log(JSON.stringify({ lista: Object.entries(PRODUCTOS), v, otros: [u + "2069/x", u + "206930/x", "https://otra.test/producto/20693/x", "", null].map((x) => deVentas(x, lista)),
  con: new URL(chat("595900000000", v, "12")).searchParams.get("text"), sin: new URL(chat("595900000000", v)).searchParams.get("text") }));
"""


def test_enlace_de_ventas():
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    d = json.loads(subprocess.run(["node", "--input-type=module", "-e", PRUEBA], cwd=WEB.parent, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert d["otros"] == [None] * 5
    assert d["con"] == "Hola, vengo de Chetek. Me interesa Teléfono Celular Xiaomi 8/256GB & funda (ABC-1), en 12 cuotas"
    assert d["sin"] == "Hola, vengo de Chetek. Me interesa Teléfono Celular Xiaomi 8/256GB & funda (ABC-1)"
    for id_, (nombre, codigo) in d["lista"]:
        assert id_.isdigit() and nombre.strip() == nombre and nombre and str(codigo).strip(), id_


def test_el_numero_esta_vacio_o_completo():
    numero = re.search(r'ELECTROBAN_WSP: "(.*?)"', (WEB / "config.js").read_text(encoding="utf-8")).group(1)
    assert re.fullmatch(r"(595\d{9})?", numero)
