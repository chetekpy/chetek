"""Categoría Congeladores (Stefan, 16/12/2026): congeladores y freezers de casa, horizontales y verticales."""
from chetek.collectors.base import SLUG_CATEGORIAS
from chetek.match import agrupar
from chetek.models import Oferta
from chetek.normalize import atributos, detectar_categoria

SI = ["CONGELADOR TOKYO TCON230DF T/CIEGA", "Congelador Jam 200 Lts Tapa de vidrio deslizable JAMS-197C",
      "FREEZER ELECTROLUX FE26 VERTICAL 218 LTS.", "Hisense Congelador Horizontal 297 Litros FT300",
      "CONGELADOR MIDEA MDRC142 120L", "Freezer vertical Tokyo 157lts frio humedo 5 cajones - Unica",
      "Mini congelador Midea 99 L", "CONGELADOR CONSUL 420L C/ FILTRO 2 T."]
NO = ["Heladera Consul con congelador 280 L", "HELADERA TOKYO 300L C/FREEZER", "Heladera-Congelador Samsung 400L",
      "Bolsa para freezer x 50", "Bandeja para congelador", "Combo Congelador 200L + Heladera 206L",
      "CONGELADOR P/HELADOS TOKYO TCONH220R 132 NET", "Congelador Consumer 300L. p/helado",
      "CONGELADOR TOKYO P/HELA TCONP400 333LTS", "Congelador Tokyo 132 Lts. TCONH220R", "Exhibidora visicooler Ugur 771lts", "Conservadora Coleman 56 L", "Repuesto congelador Consul puerta",
      "CONGELADOR MINI CAMARA FRARE 1080 LTS"]


def test_detecta_congeladores():
    for t in SI:
        assert detectar_categoria(t, None) == "congeladores", t
        assert atributos(t).marca, t
    for t in NO:
        assert detectar_categoria(t, "congeladores") != "congeladores", t
    assert detectar_categoria(NO[0], None) == detectar_categoria(NO[1], None) == detectar_categoria(NO[2], None) == "heladeras"


def test_slug():
    p = SLUG_CATEGORIAS["congeladores"]
    for s in ("congelador-midea-198-litros", "freezer-vertical-tokyo", "hisense-congelador-horizontal-297-litros"):
        assert p.search(s), s
    for s in ("heladera-congelador-x", "combo-congelador-200l-heladera-206l", "bolsa-freezer-x", "conservadora-igloo"):
        assert not p.search(s), s


def _o(tienda, titulo):
    return Oferta(tienda=tienda, sku_tienda=titulo, titulo=titulo, url="https://x/" + tienda, precio_contado=1_500_000)


def _grupos(*ofertas):
    return sorted(sorted(o.tienda for o in g.ofertas) for g in agrupar([_o(*x) for x in ofertas]))


def test_agrupa_el_mismo_codigo_escrito_distinto():
    assert _grupos(("a", "CONGELADOR CONSUL 420L. CHB42A 2 T."), ("b", "Congelador Horizontal Consul CHB-42A de 420 Lts"),
                   ("c", "Congelador Consul CHB 42A 2 tapas")) == [["a", "b", "c"]]
    assert _grupos(("a", "CONGELADOR GOODWEATHER GW 420"), ("b", "Congelador Goodweather 354L - GW-420")) == [["a", "b"]]
    assert _grupos(("a", "Congelador Tokyo TOCON350DF 295 NET"), ("b", "CONGELADOR TOKYO 295 LTS TCON350DF")) == [["a", "b"]]
    assert _grupos(("a", "Congelador Midea 198 litros inverter 0513MDRC280FZ"), ("b", "CONGELADOR MIDEA 220 LITROS MDRC280FZ")) == [["a", "b"]]


def test_no_mezcla_versiones():
    # DF es común y DFI inverter; B es tapa ciega y C de vidrio
    assert _grupos(("a", "CONGELADOR TOKYO TCON230DF T/CIEGA"), ("b", "CONGELADOR TOKYO INVERTER TCON230DFI 1T CIEGA")) == [["a"], ["b"]]
    assert _grupos(("a", "CONGELADOR TOKYO TCON160DF 143LTS T/C"), ("b", "CONGELADOR TOKYO TCON160 143LTS"),
                   ("c", "CONGELADOR TOKYO 143L TCON160DF INVERTER"), ("d", "Congelador Tokyo Inverter Tcon160dfi 143l")) == [["a"], ["b"], ["c", "d"]]
    assert _grupos(("a", "Congelador Jam 200 L JAMS-197B"), ("b", "Congelador Jam 200 L JAMS-197C"),
                   ("c", "Congelador Jam 200 L JAMS-197")) == [["a"], ["b"], ["c"]]


def test_nombre():
    (g,) = agrupar([_o("a", "CONGELADOR CONSUL 420L. CHB42A 2 T.")])
    assert (g.categoria, g.nombre) == ("congeladores", "Congelador Consul CHB42A 420L")


def test_aire_inverter_por_el_codigo():
    # al sumar la marca Fama, el AF-12AAINV (inverter) no tiene que unirse con el AF-12AL (común)
    assert atributos("Aire Acondicionado Fama AF-12AAINV R410A 12000 BTU").medida == "split-inverter"
    assert atributos("AIRE FAMA 12.000 BTU AF-12AL").medida == "split-on-off"
