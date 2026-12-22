"""Aviso cuando una tienda pierde de golpe una categoría o una marca (Electrojet sin Samsung, 22/12/2026)."""
import csv
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("bajas", Path(__file__).parent.parent / "herramientas" / "avisar_bajas.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

SAMSUNG = [("electrojet", f"Celular Samsung A{i} 4/128GB") for i in range(10, 27)]
OTROS = [("electrojet", f"Celular Honor X{i} 4/128GB") for i in range(10, 45)]


def _csv(ruta, filas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tienda", "titulo", "marca"])
        w.writerows([*x, ""] for x in filas)


def test_avisa_marca_perdida_aunque_la_categoria_baje_poco():
    b = m.bajas(m.contar(SAMSUNG + OTROS), m.contar(SAMSUNG[:5] + OTROS))
    assert b == ["electrojet: celulares samsung, de 17 a 5"]


def test_avisa_categoria_y_no_repite_sus_marcas():
    assert m.bajas(m.contar(SAMSUNG + OTROS), m.contar(OTROS[:20])) == ["electrojet: celulares, de 52 a 20"]


def test_avisa_tienda_entera():
    assert m.bajas(m.contar(SAMSUNG), m.contar([])) == ["electrojet: sin productos (la vez anterior, 17)"]


def test_baja_normal_no_avisa():
    assert m.bajas(m.contar(SAMSUNG + OTROS), m.contar(SAMSUNG[:12] + OTROS[:30])) == []
    assert m.bajas(m.contar(SAMSUNG[:9] + OTROS), m.contar(OTROS)) == []  # marca con pocos productos


def test_compara_con_la_fecha_anterior(tmp_path):
    _csv(tmp_path / "hist" / "2026-12-15.csv", SAMSUNG[:1])
    _csv(tmp_path / "hist" / "2026-12-18.csv", SAMSUNG + OTROS)
    _csv(tmp_path / "hist" / "2026-12-22.csv", OTROS)  # ya copiado a la rama datos: no es la anterior
    _csv(tmp_path / "hoy" / "2026-12-22.csv", OTROS)
    assert m.revisar(tmp_path / "hoy", tmp_path / "hist") == ["electrojet: celulares samsung, de 17 a 0"]
    assert m.revisar(tmp_path / "hoy", tmp_path / "vacia") == []
