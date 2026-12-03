from chetek.juegos import PREFIJO, armar_juegos
from chetek.match import agrupar
from chetek.models import Oferta
from chetek.report import exclusivas


def _k(titulo, precio, tienda="koala"):
    return Oferta(tienda, titulo[:12], titulo, "u-" + titulo[:12], precio, marca="Koala", en_stock=True)


def test_suma_base_colchon_y_cabecera_de_la_misma_linea():
    js = armar_juegos([
        _k("BASE KOALA DORMILON AZUL 140 X 190 CM", 324_000),
        _k("Colchon Koala Dormilon Azul 140 x 190 cm", 667_000),
        _k("CABECERA DORMILON AZUL 140/160", 190_000),
        _k("BASE KOALA DORMILON AZUL 160 X 200 CM", 356_000),  # otra medida: no entra en el de 140
    ])
    assert len(js) == 1
    j = js[0]
    assert (j.tienda, j.precio_contado, j.url) == ("koala", 1_181_000, "u-Colchon Koal")
    assert j.sku_tienda.startswith(PREFIJO)
    assert "B+C+C" in j.titulo and "por separado" in j.titulo


def test_se_compara_con_el_juego_completo_de_otra_tienda():
    ofertas = [
        _k("BASE KOALA DORMILON AZUL 140 X 190 CM", 324_000),
        _k("Colchon Koala Dormilon Azul 140 x 190 cm", 667_000),
        _k("CABECERA DORMILON AZUL 140/160", 190_000),
        _k("SOMIER KOALA DORMILÓN S/PT 140X190 B+C+C AZ", 1_071_000, tienda="alex"),
    ]
    gs = agrupar(ofertas + armar_juegos(ofertas))
    assert any(g.tiendas == {"koala", "alex"} for g in gs)


def test_base_compartida_entre_dos_lineas_y_sin_cabecera():
    js = armar_juegos([
        _k("BASE KOALA PREMIUM/PLUS 160X200 AZUL", 701_000),
        _k("COLCHON KOALA PREMIUM 160X200 PT FLOREADO", 2_184_000),
    ])
    assert [(j.precio_contado, "B+C+C" in j.titulo, "B+C" in j.titulo) for j in js] == [(2_885_000, False, True)]


def test_sin_base_de_esa_linea_no_se_inventa_el_juego():
    # La base Plus no es la del colchón Premium; la base "Top Plus / Top Visco" no es la del Top Visco Pocket
    assert armar_juegos([
        _k("BASE KOALA PLUS 140X190 AZUL", 606_000),
        _k("COLCHON KOALA PREMIUM 140X190 PT FLOREADO", 1_912_000),
        _k("Base Koala Top Plus / Top Visco 140x190 cm", 851_000),
        _k("Colchon Koala Top Visco Pocket Gris 140x190 cm", 2_594_000),
    ]) == []


def test_solo_tiendas_que_venden_por_piezas():
    assert armar_juegos([
        _k("BASE KOALA DORMILON AZUL 140 X 190 CM", 324_000, tienda="bristol"),
        _k("Colchon Koala Dormilon Azul 140 x 190 cm", 667_000, tienda="bristol"),
    ]) == []


def test_un_juego_sin_otra_tienda_no_aparece_como_exclusivo():
    ofertas = [_k("BASE JUVENIL KOALA 120X190 BEIGE", 353_000), _k("COLCHON JUVENIL KOALA 120X190 BEIGE", 805_000)]
    gs = agrupar(armar_juegos(ofertas))
    assert gs and exclusivas(gs) == []
