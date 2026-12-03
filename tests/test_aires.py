"""Aires acondicionados (Stefan, 03/12/2026: 'estamos en verano')."""
from chetek.match import agrupar
from chetek.models import Oferta
from chetek.normalize import atributos, detectar_categoria


def test_reconoce_aires():
    for t in ["AIRE ACONDICIONADO SPLIT ELECTROLUX 12000 BTU INVERTER",
              "Aire Acondicionado Haustec Split 18000 BTU Convencional Blanco ASWEFB-18R",
              "ACONDICIONADOR DE AIRE SAMSUNG 24.000 BTU WINDFREE",
              "Split Midea 9000 BTU Frio/Calor",
              "AIRE ACONDICIONADO PORTATIL TOKYO 12000BTU",
              "Aire Portátil Tokyo 12000 BTU c/control",                     # Gonzalito
              "AIRE HAUSTEC 18.000 BTU F/C SPLIT",                           # Big Center
              "AIRE ACOND. GOODWEATHER 18000BTU R410",                      # Electromax
              "AIRE ACONDICIONADO JAM PISO TECHO 60000 BTU CONVENCIONAL FRIO/CALOR SIN KIT DE INSTALACION",  # Tupi
              "Acondicionador de Aire Midas 18.000 btu gas ecológico",       # González Giménez
              "A.A. Tokyo 36000 BTU F/C Eco C23-PT-36CHR1 P/T",
              "SPLIT TCL 12.000 BTU F/C ON-OFF AATCL12CD +SOPORTE - Unica"]:  # Gonzalito
        assert detectar_categoria(t, None) == "aires", t


def test_no_son_aires():
    for t in ["FREIDORA DE AIRE MONDIAL 4L", "Purificador de aire Xiaomi", "CORTINA DE AIRE 90CM",
              "Soporte para aire acondicionado split", "Control remoto universal para aire acondicionado",
              "Compresor de aire 50L", "Colchón de aire inflable 2 plazas", "Climatizador evaporativo Tokyo",
              "Kit de instalación para aire acondicionado 3 metros",
              "ACONDICIONADOR PANTENE 400ML", "Shampoo y acondicionador Sedal",  # Tupi categoría 100
              # comerciales: no son para casa (portada del 03/12)
              "Aire Acondicionado Compacto Tokyo TRCT-150CWN1 150.000 BTU",
              "AA COMPACTO TOKYO MOD TRCT-120CWN1 120.000BTU 380V 3N 50HZ",
              "Aire Acondicionado Split Midea 90000 BTU"]:
        assert detectar_categoria(t, None) != "aires", t


def test_atributos_aire():
    a = atributos("Aire Acondicionado Split Electrolux 12.000 BTU Inverter Blanco")
    assert (a.categoria, a.marca, a.capacidad, a.medida) == ("aires", "electrolux", 12000, "split-inverter")
    b = atributos("AIRE ACONDICIONADO SPLIT ELECTROLUX 12000BTU ON/OFF")
    assert (b.capacidad, b.medida) == (12000, "split-on-off")
    c = atributos("Aire Acondicionado Haustec Piso Techo 36000 BTU Convencional TSPE-36R")
    assert (c.marca, c.capacidad, c.medida, c.codigo_modelo) == ("haustec", 36000, "piso-techo-on-off", "TSPE36R")
    d = atributos("Aire Acondicionado Portátil Tokyo 12000 BTU R410A")
    assert (d.medida, d.codigo_modelo) == ("portatil-on-off", None)
    assert atributos("AIRE ACONDICIONADO HAUSTEC 60.000 CASSETTE F/C TSCE-60R").capacidad == 60000
    assert atributos("Aire Acondicionado Samsung AR24TSFZAWK/ZS SPLIT24000BTU Inverter").capacidad == 24000
    assert atributos("A.A. Tokyo 36000 BTU F/C Eco C23-PT-36CHR1 P/T").medida == "piso-techo-on-off"
    assert atributos("Split JET 12.000 BTU 220V/50Hz CS-12AHR").marca == "jet"


def _o(tienda, titulo, precio):
    return Oferta(tienda=tienda, sku_tienda=titulo[:20], titulo=titulo, url="https://x/" + tienda, precio_contado=precio)


def test_agrupa_aires_iguales_y_separa_distintos():
    gs = agrupar([
        _o("tupi", "AIRE ACONDICIONADO SPLIT ELECTROLUX 12000 BTU INVERTER", 3_000_000),
        _o("chacomer", "Aire Acondicionado Split Electrolux 12.000 BTU Inverter Blanco", 3_100_000),
        _o("alex", "Aire Acondicionado Split Electrolux 12000 BTU On/Off", 2_500_000),       # otro: on/off
        _o("bristol", "Aire Acondicionado Split Electrolux 18000 BTU Inverter", 4_000_000),  # otro: 18000
        _o("nissei", "Aire Acondicionado Portátil Electrolux 12000 BTU Inverter", 3_500_000),  # otro: portátil
    ])
    por_tiendas = sorted(sorted(g.tiendas) for g in gs)
    assert ["chacomer", "tupi"] in por_tiendas
    assert all(len(g.tiendas) == 1 for g in gs if "chacomer" not in g.tiendas)
    g = next(g for g in gs if "tupi" in g.tiendas)
    assert g.categoria == "aires" and g.nombre == "Aire Electrolux Split 12000 BTU Inverter"


def test_aire_sin_marca_o_sin_btu_no_rompe_el_nombre():
    """Recolección #13 (03/12): un aire sin marca reconocida cortó todo el reporte."""
    gs = agrupar([_o("electrojet", "Split XYZW 12.000 BTU F/C", 2_000_000),
                  _o("wilmar", "AIRE SPLIT HAUSTEC TSWEES-18R", 3_000_000)])
    assert sorted(g.nombre for g in gs) == ["AIRE SPLIT HAUSTEC TSWEES-18R", "Split XYZW 12.000 BTU F/C"]


def test_codigos_distintos_no_se_juntan():
    gs = agrupar([
        _o("tupi", "Aire Split Samsung 12000 BTU Inverter AR12TVHZDWK", 3_000_000),
        _o("alex", "Aire Split Samsung 12000 BTU Inverter AR12CVFAMWK", 4_000_000),
    ])
    assert len(gs) == 2
