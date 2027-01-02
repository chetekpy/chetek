"""Categoría Audio (08/12/2026): parlantes, minicomponentes, barras de sonido, home theater y auriculares de marca."""
from chetek.normalize import atributos, detectar_categoria

SI = [("Parlante JBL Flip 6 Bluetooth Negro", "Parlante"), ("PARLANTE PORTATIL SONY SRS-XB100", "Parlante"),
      ("Torre de sonido LG XBOOM XL7S", "Parlante"), ("JBL PartyBox 110", "Parlante"),
      ("Minicomponente Sony MHC-V13", "Minicomponente"), ("MINI COMPONENTE LG CL65", "Minicomponente"),
      ("Barra de sonido Samsung HW-B450 para TV", "Barra de sonido"), ("Soundbar LG S40T", "Barra de sonido"),
      ("Home Theater Sony HT-S20R 5.1", "Home theater"),
      ("Auricular JBL Tune 520BT Bluetooth", "Auricular"), ("Samsung Galaxy Buds FE", "Auricular"),
      ("Apple AirPods Pro 2", "Auricular"),
      ("PARLANTE TOKYO PARTY BOOM 10,5\" BATERIA 10800MAH BT-TWS 1 - Unica", "Parlante"),
      ("Auricular Aiwa AW-K11-BK Negro", "Auricular"), ("Speaker Xion Power Box XI-SDBOX2 Bluetooth 8000 W", "Parlante")]
NO = ["Auricular Bluetooth TWS Inalámbrico", "Micrófono Karaoke inalámbrico", "Parlante para auto 6x9 Pioneer",
      "Estéreo para auto con Bluetooth", "Soporte para barra de sonido", "Cable auxiliar 3.5mm",
      "Oppo Reno16 CPH2865 5G Dual 512 GB - Pop White + Oppo Enco Buds",
      "TELEFONO MOTOROLA G8 POWER LITE XT-2055-2 + AURICULAR VERVE BUDS 300",
      "TV Samsung 55\" Crystal UHD + Barra de sonido de regalo"]


def test_detecta_audio_y_tipo():
    for t, tipo in SI:
        assert detectar_categoria(t, None) == "audio", t
        assert atributos(t).tipo == tipo, t
        assert atributos(t).marca, t


def test_no_es_audio():
    for t in NO:
        assert detectar_categoria(t, None) != "audio", t
    assert detectar_categoria(NO[-1], None) == "televisores"


def _o(tienda, titulo, precio):
    from chetek.models import Oferta
    return Oferta(tienda=tienda, sku_tienda=titulo, titulo=titulo, url="https://x/" + tienda, precio_contado=precio)


def test_agrupa_mismo_parlante():
    from chetek.match import agrupar
    g = agrupar([_o("alex", "Parlante JBL Flip 6 Negro", 900_000), _o("tupi", "PARLANTE JBL FLIP6 BLUETOOTH", 950_000),
                 _o("olier", "Parlante JBL Flip 5 Azul", 700_000)])
    audio = sorted(sorted(x.tiendas) for x in g if x.categoria == "audio")
    assert audio == [["alex", "tupi"], ["olier"]]
    assert any(x.nombre.startswith("Parlante JBL Flip 6") for x in g)


def test_agrupa_por_codigo_y_no_mezcla_tipos():
    from chetek.match import agrupar
    g = agrupar([_o("alex", "Barra de sonido Samsung HW-B450 2.1", 1_500_000),
                 _o("nissei", "Soundbar Samsung HW-B450/ZP Bluetooth", 1_450_000),
                 _o("tupi", "Auricular JBL Tune 520BT Negro", 400_000), _o("olier", "AURICULAR JBL TUNE 520 BT AZUL", 390_000),
                 _o("bristol", "Parlante JBL Go 4", 300_000), _o("alex", "Auricular JBL Tune 720BT", 600_000)])
    audio = sorted(sorted(x.tiendas) for x in g if x.categoria == "audio")
    assert audio == [["alex"], ["alex", "nissei"], ["bristol"], ["olier", "tupi"]]


def test_precio_minimo_solo_en_una_tienda():
    from chetek.match import Grupo
    from chetek.report import exclusivas

    def g(nombre, precio):
        return Grupo(clave=nombre, categoria="audio", nombre=nombre, ofertas=[_o("alex", nombre, precio)])

    quedan = {x.nombre for x in exclusivas([g("Auricular JBL A", 120_000), g("Auricular JBL B", 160_000),
                                            g("Parlante JBL C", 110_000), g("Parlante JBL D", 90_000)])}
    assert quedan == {"Auricular JBL B", "Parlante JBL C"}


def test_slug_de_audio():
    from chetek.collectors.base import SLUG_CATEGORIAS
    p = SLUG_CATEGORIAS["audio"]
    assert all(p.search(s) for s in ["parlante-jbl-flip-6", "minicomponente-sony-mhc-v13", "barra-de-sonido-lg-s40t",
                                     "auricular-jbl-tune-520bt", "home-theater-sony"])
    assert not p.search("cable-auxiliar-3-5mm")


def test_electroban_sin_og_title_usa_h1():
    from chetek.collectors import porta
    html = ('<meta property="og:title" content="">'
            '<h1 class="product-title mb-0">Auriculares Smartfy Fs01 Con Bluetooth &ndash; Negro</h1>'
            '<add-to-cart-with-input precio="120000" existencia="5" v-bind:cuotas="[]"></add-to-cart-with-input>')
    o = porta.parsear_producto(html, "electroban", "https://www.electroban.com.py/producto/1/x")
    assert o is not None and o.titulo == "Auriculares Smartfy Fs01 Con Bluetooth – Negro"


def test_nombre_sin_potencia():
    a = atributos("PARLANTE INALAMBRICO LG XBOOM XL5S BT 200W RMS - Unica")
    assert "200w" not in a.modelo_tokens and "bt" not in a.modelo_tokens and "rms" not in a.modelo_tokens


def test_el_home_theater_de_madera_es_un_mueble():
    """Stefan, 1/1/2027: "el nombre parece engañoso, ya que mezcla muebles con home theater". El nombre no cambia: de él salen los enlaces."""
    from chetek.normalize import categoria_para_mostrar as cat, nombre_para_mostrar as ver
    for t in ("Home Theater Notável NT1340 1830 Freijó Trend Negro", "HB HOME THEATER LUXOR 1.8 C/RUED CIN/OF", 'ESTANTE ABBA HOME THEATER 65" OFF WHITE/FREIJO', 'HOME THEATER 1800 PARA TV 70" + ASPIRADORA DE REGALO'):
        assert cat("audio", [t]) == "muebles", t
    for t in ("Jbl Home Theater Sound Bar 500", "Home Theater Sony HT-S20R 5.1", "Parlantes Inalámbricos Sony SA-RS9 para Home Theater (Par) - Negro", "Home Theater Onix 5.1 canales"):
        assert cat("audio", [t]) == "audio", t
    assert cat("televisores", ["COMBO NEW OSCAR FEND PARA TV DE HASTA 60"]) == "muebles"
    assert cat("televisores", ['TV Tokyo 55" + barra de sonido']) == "televisores"
    assert cat("cocinas", ["INV.MUEBLE DE COCINA GENOVA FREIJ/GRIS"]) == "muebles" and cat("cocinas", ["COCINA CONSUL 5H"]) == "cocinas"
    assert cat("lavarropas", ["Lavavajillas Carga Frontal ATA"]) == "cocinas"
    assert ver("muebles", "Home theater Abba Estante Abba Off Freijo") == "Mueble para TV Abba Off Freijo"
    assert ver("audio", "Home theater Sony HTS20R") == "Home theater Sony HTS20R"
