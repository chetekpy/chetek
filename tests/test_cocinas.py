"""Cocinas y hornos (18/12/2026). Los títulos son reales, leídos ese día en las tiendas."""
from chetek.cocinas import atributos_cocina
from chetek.collectors.base import SLUG_CATEGORIAS
from chetek.match import agrupar
from chetek.models import Oferta
from chetek.normalize import atributos, detectar_categoria

SI = ["COCINA JAM COLISEUM ESTANDAR 4H.NEGRO", "COC GAS MUELLER MODERATTO BLANCO 4H", "Horno de mesa Tokyo 46 Lts", "PLACA TOKYO DUAL VITRO INFRA COTOK2",
      "Samsung Microondas 23L C/ Grill", "BEL523MS0 MICROONDAS EMPO 20LTS", "Lavavajillas Bosch SMS25AI05E 12 Pzs Inox",
      "Purificador Midea 60cm Inox", "Cocina a Leña Petrycoski Nº 0 - Blanco", "PLACA INDUCCION TOKYO + OLLA 2000W TOKPINDB",
      "COCINA TOKYO BRAVO PLUS 4H MESA INOX TAPA DE VIDRIO"]
NO = ["KIT DE COCINA AMARA POLITORNO 6 PUERTAS 3 CAJONES BLANCO", "MUEBLE PARA ANAFE ALCERIM 1P 1 CAJON", "BALANZA DE COCINA NAPPO NEB-090",
      "BANDEJAS DE VIDRIO PARA HORNO (2 PCS)", "COCINA INDUSTRIAL A GAS HAUSTEC ROBUSTA 4 HORNALLAS", "MEZCLADORA JAMES P/COCINA",
      "COMBO HORNO ELECTRICO JAM 42L+LICUADORA JAM 1.5L", "PLACA INFRARROJA QTCEI220 + ONDULADOR QUANTA QTOC320",
      "Purificador de Aire Electrolux para dormitorio", "FREIDORA HORNO 12L", "ARMARIO MICROONDAS VOLLARE FIO FREIJO/OFF WHITE",
      "COCINA VIVENDA BALCON800 2P BLNG", "PORTA MICROONDAS CBC TOKYO", "CONJUNTO COCINA PRINCESA NESHER FREIJO", "Cocina Compacta Madesa 5 piezas"]


def test_deteccion():
    for t in SI:
        assert detectar_categoria(t, None) == "cocinas", t
    for t in NO:
        assert detectar_categoria(t, "cocinas") != "cocinas", t
    assert detectar_categoria("Mesa de cocina con 4 sillas", None) == "muebles"


def test_slug():
    p = SLUG_CATEGORIAS["cocinas"]
    for s in ("cocina-dako-4h-amazonas", "horno-electrico-jam", "samsung-microondas-23l", "campana-extractora-x", "lavavajillas-lg", "microondas"):
        assert p.search(s), s
    for s in ("kit-cocina-x", "mesa-de-cocina", "mueble-microondas-x", "cocinero-x", "olla-cocina"):
        assert not p.search(s), s


def test_atributos():
    a = atributos("Cocina a Gas Mueller Fratello Vetro MFV4BB 4 Hornallas - Blanco 48L")
    assert (a.marca, a.tipo, a.codigo_modelo, a.capacidad) == ("mueller", "Cocina", "MFV4BB", 4)
    assert atributos_cocina("MD-MOG36LM MICROONDAS 36L NG", "Midas").codigo == "MOG36LM"
    assert atributos_cocina("ANAFE INDUCCION TOKYO MOD ODALISA 2HORN T3462").codigo is None
    assert atributos_cocina("COCINA DE MESA MIDAS 4H NEGRO").tipo == "Anafe"
    assert atributos_cocina("ANAFE TOKYO ANKA INOX 3 HORNALLAS A GAS 1 ELECTRICO").medida == 4
    assert atributos_cocina("COCINA MEGA STAR INFRARROJA ER582").marca == "megastar"


def _grupos(*xs):
    ofs = [Oferta(tienda=t, sku_tienda=n, titulo=n, url="https://x/" + t, precio_contado=p) for t, n, p in xs]
    return sorted(sorted(o.tienda for o in g.ofertas) for g in agrupar(ofs))


def test_une_el_mismo_producto():
    assert _grupos(("a", "COC GAS MUELLER MODERATTO BLANCO 4H", 899_000), ("b", "COCINA MUELLER MODERATTO MFI4BA – BLANCO 4H", 844_000),
                   ("c", "Cocina a Gas Mueller Moderatto  Convencional MFI4BA  4 Hornallas - Negro 48L", 923_000)) == [["a", "b", "c"]]
    assert _grupos(("a", "ANAFE SAMSUNG VITROCERAMICO 4H CTR264KC01/BG", 2_176_000),
                   ("b", "Cocina Anafe Eléctrico Samsung CTR264 4 Hornallas - Negro", 2_150_000)) == [["a", "b"]]
    assert _grupos(("a", "Horno Eléctrico Tokyo Listo Plus 46 Lts Negro", 650_000), ("b", "HORNO TOKYO ELECT. LISTO PLUS 46L NG/INOX", 854_000)) == [["a", "b"]]


def test_no_mezcla():
    assert _grupos(("a", "HORNO ELECTRICO GOODWEATHER 35 LTS GW-35S", 320_000), ("b", "Horno GOODWEATHER Eléctrico 35 Lts. GW-35F", 325_000)) == [["a"], ["b"]]
    assert _grupos(("a", "COCINA GAS MUELLER MODERATTO BLANCO 4H", 932_000), ("b", "COCINA GAS MUELLER MODERATTO BLANCO 5H", 1_469_000)) == [["a"], ["b"]]
    assert _grupos(("a", "Cocina Mueller Fratello 4 Hornallas", 1_300_000), ("b", "Cocina Mueller Fratello Vetro 4 Hornallas", 1_600_000)) == [["a"], ["b"]]
    assert _grupos(("a", "Horno Tokyo Listo Plus 46L", 650_000), ("b", "Horno Tokyo Listo Plus 56L", 700_000)) == [["a"], ["b"]]
    # sin modelo no se puede saber si es el mismo
    assert _grupos(("a", "Microondas Midea 20 Lts. Blanco Digital", 523_000), ("b", "Microondas Midea Digital - Negro 20L", 513_000)) == [["a"], ["b"]]
    # dos códigos posibles para el que no lo dice
    assert _grupos(("a", "Cocina Fama Aria F4A1 4H", 600_000), ("b", "Cocina Fama Aria F4B2 4H", 610_000), ("c", "Cocina Fama Aria 4H", 605_000)) == [["a"], ["b"], ["c"]]
    # sin código y con casi el doble de precio: otra versión
    assert _grupos(("a", "Cocina Tokyo 4H. Dallas BLANCO", 721_000), ("b", "COCINA TOKYO DALLAS 4H. M/INOX,T/VID.", 1_420_000)) == [["a"], ["b"]]


def test_sin_grill_no_dice_grill():
    a, b = ("MICROONDAS WHIRLPOOL WMS20BZIM 20L S/ GRILL BLANCO", "Microondas Whirlpool de 20Lts.WMS20BZIM s/ grill")
    (g,) = agrupar([Oferta("a", "1", a, "https://x/a", 698_000), Oferta("b", "2", b, "https://x/b", 705_000)])
    assert g.nombre == "Microondas Whirlpool WMS20BZIM 20L"


def test_nombre():
    (g,) = agrupar([Oferta("a", "1", "MICROONDAS DIGITAL NAPPO 20L NEX-189", "https://x/a", 495_000)])
    assert (g.categoria, g.nombre) == ("cocinas", "Microondas Nappo NEX189 20L")


def test_titulo_con_dos_modelos():
    a = atributos_cocina("HORNO ELECTROLUX EMPOTRADO 80 LITROS EOEI24M5TSCRB INOX EOCC24T7MPQS")
    assert a.codigo == "EOCC24T7MPQS"
    assert atributos_cocina("LAVAVAJILLAS SAMSUNG DW60A SMART THINGS BLACK DW60A8050FG/ZS").codigo == "DW60A"
