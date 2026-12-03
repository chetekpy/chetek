"""Tokyo: el mismo modelo escrito distinto en cada tienda se agrupa con el catálogo oficial (tokyo.com.py)."""
from chetek.match import agrupar
from chetek.models import Oferta
from chetek.normalize import atributos
from chetek.referencias import modelo_oficial


def _oficial(titulo):
    a = atributos(titulo)
    return modelo_oficial(titulo, a.marca, a.categoria)


def _grupos(*titulos):
    ofertas = [Oferta(tienda=f"t{i}", sku_tienda=str(i), titulo=t, url="", precio_contado=1000) for i, t in enumerate(titulos)]
    return [sorted(o.titulo for o in g.ofertas) for g in agrupar(ofertas)]


def test_tv_32_escrito_distinto_en_cada_tienda():
    titulos = ['TV TOKYO LED 32" SMART GOOGLE HD C/CHROMECAST',
               'Smart TV Tokyo 32" HD Google TV WiFi Chromecast Integrado Frameless',
               'TV TOKYO 32SMART TOKHF32 GOOGLE C/CROMEC',
               'Televisor Smart Tokyo 32" TOKHF32G HD Frameless',
               'Tv Smart Tokyo 32&quot; HD Google - Negro']
    assert {_oficial(t) for t in titulos} == {"tokyo:TVTOKHF32G5"}
    assert len(_grupos(*titulos)) == 1


def test_tv_otro_sistema_o_qled_no_se_mezcla():
    assert _oficial('TELEVISOR TOKYO 32" SMART ANDROID +AIR MOUSE TOK32SM') is None
    assert _oficial('TV Smart Tokyo 43" Google FHD Frameless Chromecast Incluido QLED') == "tokyo:TVTOKLE43KA4"
    assert _oficial('TV LED TOKYO 43" SMART GOOGLE FHD 5.0 FRAMELESS C/ CHROMECAST INCL.') == "tokyo:TVTOKFF43G5"
    assert _oficial('TV TOKYO 65" GOOGLE 4K FRAMELESS QLED') != _oficial('Televisor Tokyo Smart 65" 4K C/Chromecast')


def test_tv_sin_rasgos_no_se_adivina():
    assert _oficial('Televisor Tokyo de 32" Smart con Chromecast') is None


def test_lavarropas_cecilia():
    assert _oficial("Lavarropas Tokyo Cecilia Inverter 6 Kg. Blanco") == "tokyo:EDTLJCECIINV6B"
    assert _oficial("LAVARROPAS TOKYO CECILIA 6K INVERTER C/FRONTAL GRIS AUT. - Unica") == "tokyo:EDTLJCECIINV6B"
    assert _oficial("LAVARROPAS TOKYO CECILIA CLEAN MAS SLIM 6KG 1000RPM") == "tokyo:EDTLMCECILIASLIM6N"
    assert _oficial("LAVARROPA TOKYO CECILIA CLEAN SLIM 6KG") == "tokyo:EDTLMCECILIASLIM6N"
    assert _oficial("Lavarropas Tokyo Cecilia Inverter 8Kg 1400 Rpm") == "tokyo:EDTLMCECILIAINVS8"
    assert _oficial("LAVARROPAS TOKYO CECILIA 8KG BLANCO INVER C.FRONT EDTLMCECILIAINVS8 - Unica") == "tokyo:EDTLMCECILIAINVS8"
    assert _oficial("Lavarropas Tokyo Cecilia Inverter 10,5 Kg Gris") == "tokyo:EDTLACECILIAIN105"
    assert _oficial("Lavarropas Tokyo Cecilia Next 10.5 Kgs") is None  # no está en el catálogo
    assert _oficial("LAVARROPAS TOKYO CECILIA 6.5K") is None  # 6,5 kg no es el de 6 kg


def test_lavarropas_iris_semiautomatico():
    assert _oficial("LAVARROPAS TOKYO IRIS 7 KLS SEMIAUTOMATICA NEGRA - Unica") == "tokyo:EDTLAIRIS7"
    assert _oficial("Lavarropas Tokyo Iris 7Kg") == "tokyo:EDTLAIRIS7"


def test_modelos_oficiales_distintos_no_se_unen():
    g = _grupos("Lavarropas Tokyo Cecilia Inverter 6 Kg", "LAVARROPAS TOKYO CECILIA CLEAN MAS SLIM 6KG 1000RPM")
    assert len(g) == 2


def test_nombre_del_grupo_sale_del_catalogo():
    ofertas = [Oferta(tienda=f"t{i}", sku_tienda=str(i), titulo=t, url="", precio_contado=1000) for i, t in
               enumerate(["LAVARROPAS TOKYO CECILIA AUT. 8KG C/F INV. BL", "Lavarropas Tokyo Cecilia 8 Kg Inverter"])]
    (g,) = agrupar(ofertas)
    assert g.nombre == "Lavarropas Tokyo Cecilia Inverter 8 kg"


def test_comillas_html_de_nissei():
    assert atributos("Tv Smart LED Samsung UN43U8000 43&quot; 4K UHD Tizen - Negro").pulgadas == 43
    assert atributos("TELEVISOR SMART SAMSUNG 65″ – UN65U8000FGXPR").pulgadas == 65
