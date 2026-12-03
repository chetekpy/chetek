import csv

from chetek.match import Grupo
from chetek.models import Oferta
from chetek.report import escribir_csv


def _leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _grupo(**kw):
    o = Oferta(tienda="olier", sku_tienda="1", titulo="Celular X", url="https://a/1", precio_contado=1000, **kw)
    return Grupo(clave="g1", categoria="celulares", nombre="Celular X", ofertas=[o])


def test_csv_termina_con_imagen_y_stock(tmp_path):
    escribir_csv([_grupo(imagen="https://a/1.jpg", en_stock=True)], tmp_path / "c.csv")
    filas = _leer(tmp_path / "c.csv")
    assert list(filas[0])[-2:] == ["imagen", "en_stock"]
    assert filas[0]["imagen"] == "https://a/1.jpg"
    assert filas[0]["en_stock"] == "1"


def test_csv_sin_stock_es_0(tmp_path):
    escribir_csv([_grupo(en_stock=False)], tmp_path / "c.csv")
    assert _leer(tmp_path / "c.csv")[0]["en_stock"] == "0"


def test_csv_stock_desconocido_queda_vacio(tmp_path):
    escribir_csv([_grupo()], tmp_path / "c.csv")
    assert _leer(tmp_path / "c.csv")[0]["en_stock"] == ""
