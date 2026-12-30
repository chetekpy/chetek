"""Outlet y últimas unidades (21/12/2026): se muestran con su aviso, pero nunca ganan."""
import csv
import sqlite3
import sys
from pathlib import Path

from chetek import db
from chetek.collectors import centralshop, fenicio
from chetek.match import Grupo
from chetek.models import Oferta
from chetek.normalize import atributos, detectar_categoria
from chetek.report import escribir_csv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "herramientas"))
from paginas_producto import generar_paginas  # noqa: E402

FX = Path(__file__).parent / "fixtures"


def _of(sku, precio, titulo="Celular X", tienda="olier", **kw):
    return Oferta(tienda=tienda, sku_tienda=sku, titulo=titulo, url="https://a/" + sku, precio_contado=precio, **kw)


def test_bristol_usa_la_marca_del_producto_no_la_de_los_relacionados():
    pagina = (FX / "bristol_producto.html").read_text(encoding="utf-8")
    assert "outlet" in pagina and fenicio.parsear_articulo(pagina, "bristol", "u").aviso is None
    i = pagina.index('{"sku":{"fen"')
    en_outlet = pagina[:i] + pagina[i:].replace('"outlet":false', '"outlet":true', 1)
    assert fenicio.parsear_articulo(en_outlet, "bristol", "u").aviso == "outlet"


def test_central_shop_ultimas_unidades():
    pagina = (FX / "centralshop_producto.html").read_text(encoding="utf-8")
    assert centralshop.parsear_producto(pagina, "centralshop", "u").aviso == "ultimas"
    assert centralshop.parsear_producto(pagina.replace("Últimas unidades", ""), "centralshop", "u").aviso is None


def test_aviso_en_el_nombre():
    assert _of("1", 1, "SILLA FIJA RIO (VR00) OUTLET").aviso == "outlet"
    assert _of("1", 1, "SILLA PLEGABLE ULTIMAS UNIDADES!").aviso == "ultimas"
    assert _of("1", 1, "Silla fija Rio").aviso is None
    assert _of("1", 1, "CAFETERA NAPPO NEC-183 NEGRO CON DETALLES").aviso == "detalles"
    assert _of("1", 1, "CELULAR XIAOMI POCO C71 NEGRO CON DETALLES 104814-8").aviso == "detalles"
    assert _of("1", 1, "ESCRITORIO ECLIPSIO MARRÓN CON DETALLES BLANCOS").aviso is None


def test_la_bateria_y_la_resistencia_al_agua_no_son_el_parlante():
    bateria = "Batería JBL Battery 600 con USB-C para PartyBox 520, PartyBox 720 y Boombox 4 - Negro"
    assert detectar_categoria(bateria, None) != "audio"
    assert detectar_categoria("Parlante JBL PartyBox 520 con batería", None) == "audio"
    flip = atributos("Parlante JBL Flip 7 Bluetooth IP68 - Negro")
    charge = atributos("Parlante JBL Charge 6 Bluetooth IP68 - Negro")
    assert flip.codigo_modelo is None and charge.codigo_modelo is None and flip.modelo_tokens != charge.modelo_tokens


def test_la_tienda_queda_con_su_oferta_comun():
    g = Grupo("g", "celulares", "Celular X", [_of("1", 80, aviso="outlet"), _of("2", 100), _of("3", 50, en_stock=False)])
    assert g.mejor_por_tienda()["olier"].sku_tienda == "2"


def test_se_guarda_y_llega_al_csv(tmp_path):
    con = db.conectar(str(tmp_path / "a.db"))
    db.guardar(con, [_of("1", 80, aviso="outlet"), _of("2", 90)])
    db.guardar(con, [_of("1", 80)])  # salió del outlet: el aviso se borra
    db.guardar(con, [_of("2", 90, aviso="ultimas")])
    ofs = {o.sku_tienda: o.aviso for o in db.cargar(con)}
    assert ofs == {"1": None, "2": "ultimas"}
    escribir_csv([Grupo("g", "celulares", "X", [_of("2", 90, aviso="ultimas")])], tmp_path / "c.csv")
    assert next(csv.DictReader(open(tmp_path / "c.csv", encoding="utf-8")))["aviso"] == "ultimas"


def test_base_guardada_antes_del_cambio(tmp_path):
    vieja = sqlite3.connect(tmp_path / "v.db")
    vieja.executescript(db.ESQUEMA.replace("    aviso TEXT,\n", ""))
    vieja.execute("INSERT INTO ofertas VALUES ('olier','1','Silla OUTLET','u',NULL,NULL,NULL,NULL,1,80,NULL,'[]',NULL,'x')")
    vieja.commit()
    vieja.close()
    con = db.conectar(str(tmp_path / "v.db"))
    assert db.cargar(con)[0].aviso == "outlet"
    db.guardar(con, [_of("2", 90, aviso="ultimas")])


def test_la_pagina_del_producto_no_anuncia_el_outlet(tmp_path):
    base = dict(planes=[], en_stock=True)
    (tmp_path / "reporte").mkdir()
    grupo = Grupo("g", "celulares", "Celular X", [_of("1", 1000000, tienda="bristol", aviso="outlet", **base), _of("2", 1500000, **base)])
    solo = Grupo("h", "celulares", "Celular Y", [_of("3", 900000, tienda="bristol", aviso="outlet", **base)])
    escribir_csv([grupo, solo], tmp_path / "reporte" / "comparacion.csv")
    generar_paginas(tmp_path)
    x = (tmp_path / "p" / "celular-x" / "index.html").read_text(encoding="utf-8")
    assert "1.500.000" in x and "1.000.000" not in x
    assert "900.000" in (tmp_path / "p" / "celular-y" / "index.html").read_text(encoding="utf-8")
