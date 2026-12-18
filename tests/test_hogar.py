"""Ventiladores, aspiradoras y planchas (18/12/2026). Los títulos son reales, leídos ese día en las tiendas."""
from chetek.collectors.base import SLUG_CATEGORIAS
from chetek.match import agrupar
from chetek.models import Oferta
from chetek.normalize import detectar_categoria
from chetek.pequenos import atributos_pequeno

VENTILADORES = ["Climatizador evaporativo Tokyo", "VENTILADOR DE TECHO TOKYO 56\" MOTOR LIVIANO VOTK56ML-N", "Ventilador Nappo NVP-301 de piso 20\" tipo industrial",
                "VENTILADOR C/HUMID QUANTA QTVH240 POWERPRO 240W/20\"/4VEL/220V/GR", "CLIMATIZADOR FRESH AIR 4 EN 1",
                "VENTILADOR TOKYO DE PIE FS50 NEGRO BRAVISIMO 3 VEL.20 BASE REDONDA - Unica"]
LIMPIEZA = ["ASPIRADORA KARCHER WD 1 CLASSIC SECO/HUMEDO 15L 1200W 1.098-322", "PLANCHA A VAPOR MONDIAL PRATIC F-32 COLOR AZUL",
            "Aspirador de Mano Bosch BHN24L Move Lithium - Negro", "ASPIRADORA ROBOT NAPPO 4 EN 1 NLAR-278", "PLANCHA NAPPO VERTICAL NEP-031 (NG)",
            "VAPORIZADOR DE ROPA VERTICAL QUANTA STEAMPURE 2 EN 1 1.7L QTPVV200", "ASPIRADORA ENERGY SECO/HUMEDO Y SOPLADOR 3 EN 1 14 L 1200 W"]
NINGUNA = ["CALOVENTILADOR VERTICAL NAPPO NCE-103", "PERSEI RED TERMOVENTILADOR", "SOPORTE COOLER PARA NOTEBOOK KVC-585 1 VENTILADOR",
           "PLANCHITA DE PELO NAPPO LISSE NPP-304 VERDE", "Plancha de cabello AIWA AW-TP0125 cerámica",
           "Filtro Hepa Total TVCLI2001-SP-H para Aspiradora de Mano 20 V",
           "Tabla de Planchar Plegable Joseph Joseph", "Aspirador Robot de Piscina Aiper Scuba N1", "SOPLADORA ASPIRADORA DE MANO 2 EN 1 NHJ-190",
           "COMBO HIDROLAVADORA KOJIMA HYDROMAX + ASPIRADORA PORTATIL", "AIRE ACONDICIONADO JAM SPLIT 12000 BTU + VENTILADOR DE PIE JAM 20"]


def test_deteccion():
    for t in VENTILADORES:
        assert detectar_categoria(t, None) == "aires", t
    for t in LIMPIEZA:
        assert detectar_categoria(t, None) == "pequenos", t
    for t in NINGUNA:
        assert detectar_categoria(t, None) not in ("pequenos", "aires"), t


def test_slug():
    v, l = SLUG_CATEGORIAS["aires"], SLUG_CATEGORIAS["pequenos"]
    for s in ("ventilador-de-techo-fama-vf-56", "turbo-circulador-mondial"):
        assert v.search(s), s
    for s in ("caloventilador-nappo", "aspa-ventilador-x", "soporte-ventilador"):
        assert not v.search(s), s
    for s in ("aspiradora-karcher-wd1-classic-1200w", "plancha-a-vapor-arno", "mini-aspiradora-x"):
        assert l.search(s), s
    for s in ("planchita-de-pelo-nappo", "mesa-para-planchar", "bolsa-aspiradora-x", "plancha-de-pelo"):
        assert not l.search(s), s


def test_medidas():
    def pulg(t):
        return atributos_pequeno(t).medida - 200
    assert pulg('VENTILADOR DE TECHO MIDAS 56" 80W') == 56
    assert pulg("VENTILADOR DE PARED MONDIAL SUPER TURBO VTX-40P-8P 40 CM 220V NEGRO") == 16
    assert pulg("VENTILADOR MESA MONDIAL SUPER POWER 30 BLACK VSP-30-B") == 12
    assert atributos_pequeno("Aspiradora de Mano Bosch BHN24L 24V").medida is None
    assert atributos_pequeno("VENTILADOR TOKYO INDUSTRIAL DE PIE-26 VETOKPII26 P180W").codigo == "VETOKPII26"


def _o(tienda, titulo, precio):
    return Oferta(tienda=tienda, sku_tienda=titulo, titulo=titulo, url=f"https://{tienda}/{titulo}", precio_contado=precio)


def test_agrupar():
    g = agrupar([_o("a", "Aspiradora Karcher WD2 Plus", 855000), _o("b", "ASPIRADORA KARCHER WD 2 PLUS SECO/HUMEDO 12L 1000W", 863000),
                 _o("c", "Aspiradora Karcher WD3 SV", 1109000), _o("d", "VENTILADOR FAMA VF56 DE TECHO", 305000),
                 _o("e", "Ventilador de Techo Fama VF56 - Blanco", 344000)])
    assert sorted(len(x.ofertas) for x in g) == [1, 2, 2]


def test_ventilador_en_climatizacion():
    from chetek.report import exclusivas
    g = agrupar([_o("a", "VENTILADOR FAMA VF56 DE TECHO", 305000), _o("b", "ACONDICIONADOR DE AIRE TOKYO 12000 BTU SPLIT", 2500000)])
    assert {x.categoria for x in exclusivas(g)} == {"aires"} and len(exclusivas(g)) == 2
    assert any(x.nombre.startswith('Ventilador de techo Fama VF56') for x in g)
