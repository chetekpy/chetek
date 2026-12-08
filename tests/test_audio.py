"""Categoría Audio (Stefan, 08/12/2026): parlantes, minicomponentes, barras de sonido, home theater y auriculares de marca."""
from chetek.normalize import atributos, detectar_categoria

SI = [("Parlante JBL Flip 6 Bluetooth Negro", "Parlante"), ("PARLANTE PORTATIL SONY SRS-XB100", "Parlante"),
      ("Torre de sonido LG XBOOM XL7S", "Parlante"), ("JBL PartyBox 110", "Parlante"),
      ("Minicomponente Sony MHC-V13", "Minicomponente"), ("MINI COMPONENTE LG CL65", "Minicomponente"),
      ("Barra de sonido Samsung HW-B450 para TV", "Barra de sonido"), ("Soundbar LG S40T", "Barra de sonido"),
      ("Home Theater Sony HT-S20R 5.1", "Home theater"),
      ("Auricular JBL Tune 520BT Bluetooth", "Auricular"), ("Samsung Galaxy Buds FE", "Auricular"),
      ("Apple AirPods Pro 2", "Auricular")]
NO = ["Auricular Bluetooth TWS Inalámbrico", "Micrófono Karaoke inalámbrico", "Parlante para auto 6x9 Pioneer",
      "Estéreo para auto con Bluetooth", "Soporte para barra de sonido", "Cable auxiliar 3.5mm",
      "Oppo Reno16 CPH2865 5G Dual 512 GB - Pop White + Oppo Enco Buds",
      "TELEFONO MOTOROLA G8 POWER LITE XT-2055-2 + AURICULAR VERVE BUDS 300",
      "TV Samsung 55\" Crystal UHD + Barra de sonido de regalo"]


def test_detecta_audio_y_tipo():
    for t, tipo in SI:
        assert detectar_categoria(t, None) == "audio", t
        assert atributos(t).tipo == tipo, t


def test_no_es_audio():
    for t in NO:
        assert detectar_categoria(t, None) != "audio", t
    assert detectar_categoria(NO[-1], None) == "televisores"
