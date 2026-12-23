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
    assert list(filas[0])[-3:] == ["imagen", "en_stock", "aviso"]
    assert filas[0]["imagen"] == "https://a/1.jpg"
    assert filas[0]["en_stock"] == "1"


def test_csv_sin_stock_es_0(tmp_path):
    escribir_csv([_grupo(en_stock=False)], tmp_path / "c.csv")
    assert _leer(tmp_path / "c.csv")[0]["en_stock"] == "0"


def test_csv_stock_desconocido_queda_vacio(tmp_path):
    escribir_csv([_grupo()], tmp_path / "c.csv")
    assert _leer(tmp_path / "c.csv")[0]["en_stock"] == ""


def test_no_reconocidos_lista_lo_que_falta(tmp_path):
    from chetek.report import escribir_no_reconocidos

    def of(sku, titulo, marca=None):
        return Oferta(tienda="olier", sku_tienda=sku, titulo=titulo, url=f"https://a/{sku}", precio_contado=1000, marca=marca)

    ofertas = [of("1", "AIRE ACONDICIONADO SPLIT ELECTROLUX 12000 BTU INVERTER"),  # completo
               of("2", "Aire Acondicionado Split Electrolux Inverter"),            # sin BTU
               of("3", "Freidora de aire Mondial 4L")]                             # otra categoría
    ruta = tmp_path / "nr.csv"
    assert escribir_no_reconocidos(ofertas, ruta) == 1
    filas = _leer(ruta)
    assert filas[0]["categoria"] == "aires" and filas[0]["falta"] == "capacidad (BTU)"
