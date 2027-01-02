"""El mismo iPhone en una sola comparación, sin mezclar capacidad, modelo ni eSIM con chip. 2/1/2027."""
import pytest

from chetek.iphones import identificar
from chetek.match import agrupar
from chetek.models import Oferta
from chetek.normalize import detectar_categoria


def _grupos(*titulos, categoria="celulares"):
    return agrupar([Oferta(f"t{i}", str(i), t, "u", 1_000_000 + i, categoria_tienda=categoria) for i, t in enumerate(titulos)])


def test_el_mismo_iphone_escrito_distinto():
    g = _grupos("CELULAR APPLE IPHONE 18 PRO MAX LL/A3473 12GB/256GB ESIM 5G BURGUNDY GAR GLOBAL", "IPHONE 18 PRO MAX 256GB AZUL GLACIAR ESIM",
                "Apple iPhone 18 Pro Max A3473 5G Dual eSIM 256 GB - Plata", "CELULAR APPLE IPHONE 18 PRO MAX A3716 MJX74J/A 256GB SILVER ESIM JAPONÉS",
                "iPhone 18 Pro Max 256GB Black MJW44LL/A", "CELULAR APPLE 18 PRO MAX 256GB BLUE ESIM")
    assert [x.nombre for x in g] == ["iPhone 18 PRO MAX ESIM 256GB"]


@pytest.mark.parametrize("a,b", [
    ("iPhone 17 256GB eSIM", "iPhone 17 512GB eSIM"), ("iPhone 17 Pro 256GB eSIM", "iPhone 17 Pro Max 256GB eSIM"),
    ("iPhone 17 256GB", "iPhone 17e 256GB"), ("iPhone 16 128GB", "iPhone 17 128GB"), ("iPhone 16 128GB", "iPhone 16 Plus 128GB"),
    ("iPhone 17 A3519 Dual 256 GB - Sage", "iPhone 17 A3520 Dual 256 GB - Lavanda"),  # solo eSIM y con chip
    ("iPhone 17 256GB", "iPhone 17 256GB eSIM"), ("iPhone 17 256GB", "iPhone 17 256GB Sage SIM"),  # no aclara: no se supone
    ("iPhone 13 128GB", "iPhone 13 128GB CPO"), ("iPhone 16 128GB Sim White", "iPhone 16 128GB Sim White Act"),
    ("iPhone 16 128GB eSIM", "IPHONE 16 A3081 128GB WHITE SIM"),  # el número dice eSIM y el título dice chip
    ("iPhone 17 256GB eSIM", "IPHONE 17 256GB BLACK DUAL ESIM A3519/A3520"),
])
def test_equipos_distintos_no_se_juntan(a, b):
    assert len(_grupos(a, b)) == 2


@pytest.mark.parametrize("titulo,esperado", [
    ("iPhone 17 Pro Max 256GB Cosmic Orange Sim (MFYN4BE/A)", ("17 pro max", "con chip", "")),
    ("IPHONE 17 MG474LLA 256GB WHITE", ("17", "esim", "")), ("IPHONE 17 PRO 256GB ORANGE E/JP", ("17 pro", "esim", "")),
    ("iPhone 16 HN/A3287 128GB ESIM 5G TEAL", ("16", "con chip", "")),  # el número de modelo manda: lleva chip y eSIM
    ("IPHONE 15 PRO 512GB BLUE ESIM - CHIP VIRTUAL", ("15 pro", "esim", "")), ("iPhone 16 Plus 128 GB Negro (A3290, nano-SIM y eSIM)", ("16 plus", "con chip", "")),
    ("IPHONE 13 PRO LL/A2483 128GB 5G GRAFITO CPO", ("13 pro", "", "cpo")), ("iPhone 16e 256GB - eSIM", ("16e", "esim", "")),
    ("IPHONE 16E A3410 256GB WHITE SIM", ("16e", "dos chips", "")), ("iPhone Air 256GB Esim", ("air", "", "")),
    ("iPhone 16 128GB E-SIM", ("16", "esim", "")), ("iPhone 18 Pro A3473 256GB", None),
])
def test_identificar(titulo, esperado):
    assert identificar(titulo) == esperado


def test_un_tera_sin_la_b():
    assert [g.nombre for g in _grupos("IPHONE 17 PRO MAX 1T COSMIC ORANGE", "iPhone 17 Pro Max 1TB")] == ["iPhone 17 PRO MAX 1024GB"]


def test_planchas_de_pelo_y_de_cocina_no_van_con_las_de_ropa():
    for t in ("PLANCHA GA.MA I IHT GP IQ LED OA RD BVT RED 928/3873", "PLANCHA GAMA X WIDEDIG.4D KERA-SHINE", "PLANCHA AIRE CECOTEC AIRLISSE 2IN1 FORCEDRY",
              "PLANCHA TRAMONTINA DE HIERRO CURADO 28765018 T287651", "PLANCHA GRILL - COBB"):
        assert detectar_categoria(t, None) != "pequenos", t
    g = _grupos("PLANCHA GRILL JAM KJ-229 FLEXIBLE 180°", "Sandwichera JAM Grill KJ-229 Flex 180° - 4 Panes", categoria="pequenos")
    assert len(g) == 1 and g[0].nombre.startswith("Sandwichera Jam")
    for t in ("PLANCHA TOKYO MOD TOKSOLIDA", "Plancha Seca Tokyo Solida Placa de Hierro Toksolida", "PLANCHA A VAPOR ARNO ESSENTIAL FV1051B2"):
        assert detectar_categoria(t, None) == "pequenos" and _grupos(t, categoria="pequenos")[0].nombre.startswith("Plancha"), t
