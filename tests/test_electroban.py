"""El enlace de Electroban abre el WhatsApp de ventas solo si está prendido y el producto está en la lista (29/12/2026)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"
PRUEBA = """
import { PRODUCTOS, ENLACES, deVentas, chat } from "./web/electroban.js";
const u = "https://www.electroban.com.py/producto/", v = deVentas(u + "20693/telefono");
console.log(JSON.stringify({ PRODUCTOS, ENLACES, v, otros: [u + "2069/x", u + "206930/x", u + "19181/x", u + "constructor/x", "https://otra.test/producto/20693/x", "", null].map((x) => deVentas(x)),
  con: chat("595900000000", v, "12"), raro: new URL(chat("595900000000", { nombre: 'TV 50" & más + 1', codigo: "EB-1" })).searchParams.get("text") }));
"""


def test_enlace_de_ventas():
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    d = json.loads(subprocess.run(["node", "--input-type=module", "-e", PRUEBA], cwd=WEB.parent, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert d["otros"] == [None] * 7  # la 19181 está agotada
    assert d["con"] == ("https://wa.me/595900000000?text=Hola%2C%20vengo%20de%20Chetek.%20Me%20interesa%20TELEFONO%20CELULAR%20XIAOMI%20REDMI%2015C%208%2F256GB"
                        "%20(EB-23984)%20en%2012%20cuotas")
    assert d["raro"] == 'Hola, vengo de Chetek. Me interesa TV 50" & más + 1 (EB-1)'
    assert len(d["PRODUCTOS"]) == 229 and set(d["ENLACES"].values()) <= set(d["PRODUCTOS"])
    assert len(set(d["ENLACES"].values())) == len(d["ENLACES"])  # dos productos no comparten código
    for codigo, nombre in d["PRODUCTOS"].items():
        assert re.fullmatch(r"EB-\d+", codigo) and nombre == nombre.strip() and "&amp;" not in nombre, codigo


def test_el_numero_esta_vacio_o_completo():
    numero = re.search(r'ELECTROBAN_WSP: "(.*?)"', (WEB / "config.js").read_text(encoding="utf-8")).group(1)
    assert re.fullmatch(r"(595\d{9})?", numero)
