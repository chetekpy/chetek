"""Una tienda que no se pudo leer entra con su última lectura buena (Wilmar, 18/12/2026)."""
import importlib.util
import shutil
from pathlib import Path

from chetek import db
from chetek.models import Oferta

_spec = importlib.util.spec_from_file_location("completar", Path(__file__).parent.parent / "herramientas" / "completar_tiendas.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)


def _base(ruta, tienda, n):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    con = db.conectar(str(ruta))
    db.guardar(con, [Oferta(tienda=tienda, sku_tienda=str(i), titulo=f"Licuadora {i}", url=f"https://x/{i}", precio_contado=100000) for i in range(n)])
    con.close()


def _correr(tmp, hoy, viejas):
    data, previas = tmp / "data", tmp / "previas"
    if hoy is not None:
        _base(data / "wilmar.db", "wilmar", hoy)
    data.mkdir(parents=True, exist_ok=True)
    for i, n in enumerate(viejas):
        _base(tmp / f"v{i}.db", "wilmar", n)

    def bajar(a, t, carpeta):
        return Path(shutil.copy(tmp / f"v{a['id']}.db", carpeta / f"{a['id']}.db"))
    lista = [{"id": i, "created_at": f"2026-12-{18 - i:02d}T10:00:00Z"} for i in range(len(viejas))]
    return m.completar(data, previas, ["wilmar"], lambda t: lista, bajar), data, previas


def test_vacia_usa_la_anterior_buena(tmp_path):
    usadas, data, previas = _correr(tmp_path, 0, [0, 0, 61])  # la primera es la lectura de hoy
    assert usadas == {"wilmar": "2026-12-16"}
    assert m.contar(previas / "wilmar.db") == 61 and not (data / "wilmar.db").exists()
    assert "2026-12-16" in (previas / "atrasadas.json").read_text()


def test_sin_archivo_o_casi_vacia(tmp_path):
    assert _correr(tmp_path / "a", None, [61])[0] == {"wilmar": "2026-12-18"}
    assert _correr(tmp_path / "b", 5, [5, 61])[0] == {"wilmar": "2026-12-17"}


def test_lectura_normal_no_se_toca(tmp_path):
    usadas, data, previas = _correr(tmp_path, 50, [50, 61])
    assert usadas == {} and m.contar(data / "wilmar.db") == 50 and not previas.exists()


def test_error_no_frena(tmp_path):
    def falla(t):
        raise RuntimeError("sin red")
    (tmp_path / "data").mkdir()
    assert m.completar(tmp_path / "data", tmp_path / "previas", ["wilmar"], falla) == {}


def test_artefactos_va_de_la_lectura_mas_nueva_a_la_mas_vieja(monkeypatch):
    import json
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from herramientas import completar_tiendas as c
    hora = lambda h: (datetime.now(timezone.utc) - timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    lista = [{"id": 9, "expired": False, "created_at": hora(3)}, {"id": 5, "expired": False, "created_at": hora(1)}]
    monkeypatch.setattr(c.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=json.dumps({"artifacts": lista})))
    assert [a["id"] for a in c.artefactos("claro")] == [5, 9]
