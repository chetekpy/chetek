"""Mega Electrónicos (23/12/2026): listados y fichas reales recortados."""
import importlib.util
from datetime import date
from pathlib import Path

import pytest

from chetek.collectors import megaelectronicos as m, tupi
from chetek.http import BloqueadoError
from chetek.models import Oferta
from chetek.report import bancos_cuota_minima

F = Path(__file__).parent / "fixtures"
LISTADO = (F / "megaelectronicos_listado.html").read_text(encoding="utf-8")
FICHA = (F / "megaelectronicos_ficha.html").read_text(encoding="utf-8")
B = "https://megaelectronicos.com.py"


def test_listado_precio_tachado_y_lo_que_no_entra():
    ofertas = {o.sku_tienda: o for o in m.parsear_listado(LISTADO)}
    assert len(ofertas) == 2  # afuera: reacondicionado (CPO), caja fea y 127 V
    o = ofertas["1557572"]
    assert (o.titulo, o.precio_contado, o.precio_lista, o.en_stock) == ("Celular realme C85 Dual SIM 256GB/8GB RAM", 1666750, 1695938, True)
    assert o.url.startswith(f"{B}/producto/1557572/") and o.imagen.startswith("https://resource.megaeletronicos.com/uploads/Product/")
    assert o.planes == []  # el listado no trae cuotas: salen de la ficha


def test_cuotas_de_banco_como_las_publica():
    o = m.parsear_ficha(FICHA)
    assert [(p.n_cuotas, p.monto_cuota, p.tipo) for p in o.planes] == [
        (12, 75797, "tarjeta"), (18, 50531, "tarjeta"), (24, 37898, "tarjeta")]
    assert o.nota_cuotas == "Sin intereses con tarjeta: 24 cuotas (Continental); 18 cuotas (Basa, Interfisa); 12 cuotas (Atlas, GNB)"
    assert bancos_cuota_minima(o) == "Continental"
    # se lee lo publicado, aunque no dé la división; y con intereses no entra como "sin intereses"
    assert m.parsear_ficha(FICHA.replace("37.898", "40.000")).planes[-1].monto_cuota == 40000
    assert m.parsear_ficha(FICHA.replace("Sin intereses (Dinelco)", "Con intereses")).planes[-1].n_cuotas == 18
    assert m.parsear_ficha(FICHA.replace("Sin intereses", "Con intereses")).nota_cuotas is None


def test_ficha_usa_el_precio_por_unidad():
    o = m.parsear_ficha(FICHA)
    assert (o.sku_tienda, o.titulo, o.precio_contado, o.marca, o.en_stock) == (
        "1711127", "Speaker JBL Charge 6 45 watts RMS con Bluetooth - Azul Claro", 909563, "Jbl", True)
    assert m.parsear_ficha(FICHA.replace("NewCondition", "RefurbishedCondition")) is None
    assert m.parsear_ficha(FICHA.replace('"PYG"', '"USD"')) is None
    assert m.parsear_ficha("<p>nada</p>") is None


def test_exclusivo_para_compra_en_tienda_tiene_stock():
    stock = lambda x: m.parsear_ficha(FICHA.replace("schema.org/InStock", "schema.org/" + x)).en_stock
    assert stock("InStoreOnly") is True and stock("OutOfStock") is False


@pytest.mark.parametrize("original, limpio", [
    ('Celular Samsung Galaxy A17 SM-A175F NFC Dual SIM de 256GB/8GB RAM de 6.7" 50+5+2MP/13MP - Light Blue',
     "Celular Samsung Galaxy A17 Dual SIM 256GB/8GB RAM"),
    ('Apple iPhone 18 Pro A3714 Nano + eSIM 256GB/12GB RAM de 6.3" 48+48+48MP/18MP - Silver', "Apple iPhone 18 Pro 256GB/12GB RAM"),
    ("Freidora Eléctrica Electrobras EBAF-37 1.400 watts 3.7 Litros 220-240V ~ 50/60Hz - Negra",
     "Freidora Eléctrica Electrobras EBAF-37 1.400 watts 3.7 Litros - Negra"),
])
def test_titulo_limpio(original, limpio):
    assert m.limpiar_titulo(original) == limpio


def test_solo_110_no_entra_pero_bivolt_si():
    assert m.solo_110("Cafetera Mondial 800 watts 127V ~ 60Hz")
    assert not m.solo_110("Plancha Mondial 110-127V / 220V") and not m.solo_110("Batidora Bivolt") and not m.solo_110("Batidora 220V")


def _mapa(*nombres):
    return "".join(f"<loc>{B}/producto/{i}/{n}</loc>" for i, n in enumerate(nombres, 1))


def test_fichas_solo_lo_que_comparamos():
    mapa = _mapa("speaker-jbl-charge-6-45-watts", "perfume-unisex-lattafa", "soporte-para-tv-de-55", "smart-tv-led-55-samsung-4k",
                 "parlante-para-auto-de-65-pioneer", "ventilador-hye-75-watts-127v-60hz", "aire-acondicionado-gree-12000-btus-220v",
                 "smart-tv-led-32-aiwa-refurbished") + f"<loc>{B}/producto/categoria/speaker/10608</loc>"
    urls = m.fichas(mapa, {"audio", "televisores", "aires"}, vistos={"4"})
    assert [u.split("/")[4] for u in urls] == ["1", "7"]


class _Tienda:
    """Un listado de una página por sección, un sitemap y una ficha."""
    def __init__(self, bloquea=None, falla=False):
        self.bloquea, self.falla, self.pedidos = bloquea, falla, []

    def _get_raw(self, url, headers=None):
        self.pedidos.append(url)
        if self.bloquea and self.bloquea in url:
            raise BloqueadoError(url)
        if "sitemap" in url:
            return _mapa("speaker-jbl-charge-6-45-watts").encode()
        if "/producto/" in url:
            if "1557572" in url:
                if self.falla:
                    raise OSError("se cortó")
                return FICHA.replace("1711127", "1557572").replace("Speaker JBL Charge 6 45 watts RMS con Bluetooth", "Celular realme C85 256GB").encode()
            return FICHA.encode()
        return LISTADO.replace("?page=2", "").encode() if "celular" in url else b""


def test_lee_listados_y_fichas_y_si_bloquea_corta():
    t = _Tienda()
    assert [o.sku_tienda for o in m.recolectar_sitio(t, "megaelectronicos", B, {"celulares", "audio"})] == ["1557572", "1711127"]
    assert not any("/producto/categoria/" in u or u.rstrip("/") == B for u in t.pedidos)
    with pytest.raises(BloqueadoError):
        list(m.recolectar_sitio(_Tienda("/producto/"), "megaelectronicos", B, {"celulares", "audio"}))


def test_lo_del_listado_toma_las_cuotas_de_su_ficha():
    leer = lambda t: next(m.recolectar_sitio(t, "megaelectronicos", B, {"celulares"}))
    o = leer(_Tienda())
    assert (o.titulo, o.precio_contado, o.precio_lista, len(o.planes)) == ("Celular realme C85 Dual SIM 256GB/8GB RAM", 909563, 1695938, 3)
    o = leer(_Tienda(falla=True))  # sin la ficha queda el contado del listado
    assert (o.precio_contado, o.precio_lista, o.planes) == (1666750, 1695938, [])


def test_ida_y_vuelta_por_el_archivo_y_vence(monkeypatch):
    ofertas = m.parsear_listado(LISTADO) + [m.parsear_ficha(FICHA)]
    texto = m.a_texto(ofertas, date(2026, 12, 24))
    assert m.desde_texto(texto, "megaelectronicos", date(2026, 12, 28)) == ofertas
    assert m.desde_texto(texto, "megaelectronicos", date(2026, 12, 29)) == []
    assert m.desde_texto("", "megaelectronicos") == []


def test_la_pc_sube_cada_tienda_aparte_y_manda_tupi(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("tupi_pc", Path(__file__).parent.parent / "herramientas" / "tupi_pc.py")
    pc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pc)
    (tmp_path / "data").mkdir()
    subidas = []
    monkeypatch.setattr(pc, "RAIZ", tmp_path)
    monkeypatch.setattr(pc, "LOG", tmp_path / "data" / "l.log")
    monkeypatch.setattr(pc, "subir", lambda texto, n, destino, nombre: subidas.append((destino, n)))
    monkeypatch.setattr("sys.argv", ["tupi_pc.py"])
    una = [Oferta("x", "1", "Celular A", "https://x/1", 1000)]

    def bloqueada(*a):
        yield una[0]
        raise BloqueadoError("403")
    monkeypatch.setattr(tupi, "recolectar_sitio", lambda *a: iter(una))
    monkeypatch.setattr(m, "recolectar_sitio", bloqueada)
    assert pc.main() == 0 and subidas == [("tupi/precios.csv", 1)]  # lectura a medias de Mega: no se sube
    subidas.clear()
    monkeypatch.setattr(m, "recolectar_sitio", lambda *a: iter(una))
    monkeypatch.setattr(tupi, "recolectar_sitio", bloqueada)
    assert pc.main() == 1 and subidas == [("megaelectronicos/precios.csv", 1)]
