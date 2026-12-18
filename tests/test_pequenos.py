"""Pequeños electrodomésticos (18/12/2026). Los títulos son reales, leídos ese día en las tiendas."""
from chetek.collectors.base import SLUG_CATEGORIAS
from chetek.match import agrupar
from chetek.models import Oferta
from chetek.normalize import detectar_categoria
from chetek.pequenos import atributos_pequeno

SI = ["LICUADORA NAPPO DE MESA VASO DE VIDRIO 1.5L", "MULTIPROCESADORA C/BATIDORA Y ACC NED-058", "ELECTROBRAS AIR FRYER · MAX - 6.1L",
      "Jarra Nappo NEJ-345 eléctrica de vidrio 1.8L con luz LED", "ECM10 CAFETERA - CAPACIDAD DE 600ML", "SANDWICHERA, GRILL Y WAFLERA NAPPO NEG-195 3 EN 1",
      "Robot de Cocina 9 en 1 Nappo Power Chef NERO-357 1400 W - Negro 4.5 L", "Picadora Nappo NEI-142 de carne", "FREIDORA HORNO 12L",
      "OLLA ELECTRICA ARROCERA MIDEA 1.8L", "MULTIPROCESADOR + LICUADORA NAPPO NED-058 9 EN 1 650W 220V", "MIXER DE MANO CON BATERIA RECARGABLE NEM-151"]
NO = ["Microondas Midea 20L con Grill", "Horno Nappo NEH-247 eléctrico y Freidora de aire 28L", "Base para Cafetera Portátil OutIn - Verde",
      "Waflera Manual Severin", "Freidora a Gas Metvisa TFG-6 - 7L", "Grill Industrial Tokyo LR-813 2 tapas - Plata", "PLANCHA A VAPOR ARNO ECOGLISS",
      "PROCESADOR INTEL CORE I5 12400F", "MIXER BEHRINGER 8 CANALES", "Cafetera Italiana 6 tazas", "Batidora G. Paniz Planetaria 220v - Epoxi 18L",
      "COMBO LICUADORA + BATIDORA", "PAVA TROPEIRO 2300ML · COPPER", "LICUADORA INDUSTRIAL 10L", "SET JARRA 1.9L + MATE 330ML"]


def test_deteccion():
    for t in SI:
        assert detectar_categoria(t, None) == "pequenos", t
    for t in NO:
        assert detectar_categoria(t, None) != "pequenos", t


def test_slug():
    p = SLUG_CATEGORIAS["pequenos"]
    for s in ("licuadora-oster-x", "mini-procesador-y", "air-fryer-goodweather-10lts", "jarra-electrica-midea", "olla-a-presion-electrica-x"):
        assert p.search(s), s
    for s in ("vaso-licuadora-x", "jarra-termica", "plancha-a-vapor", "olla-tramontina", "microondas-con-grill"):
        assert not p.search(s), s


def test_atributos():
    a = atributos_pequeno("Freidora Nappo NEF-259 Digital sin Aceite Shine 6,5L")
    assert (a.tipo, a.marca, a.codigo, a.medida) == ("Freidora", "nappo", "NEF259", 6.5)
    assert atributos_pequeno("Licuadora de mano Oster 600W").tipo == "Mixer"
    assert atributos_pequeno("EXPRIMIDORA MONDIAL EXTRACTOR PREMIUM – E-10").codigo == "E10"
    assert atributos_pequeno("LICUADORA TOKYO 2 VELOCIDADES 1.5L 600W 220V").codigo is None


def _grupos(*xs):
    ofs = [Oferta(tienda=t, sku_tienda=n, titulo=n, url="https://x/" + t, precio_contado=p) for t, n, p in xs]
    return sorted(sorted(o.tienda for o in g.ofertas) for g in agrupar(ofs))


def test_une_el_mismo_producto():
    assert _grupos(("a", "BATIDORA BEKO – MIXER – HBA81762BX", 448_000), ("b", "Mixer Beko HBA81762BX 5 en 1 750 W - Negro/Inoxidable", 517_000)) == [["a", "b"]]
    assert _grupos(("a", "Batidora Planetaria Tokyo MAXFORCE 1500 W - Negro 5L", 531_000),
                   ("b", "BATIDORA PLANETARIA MAXFORCE TOKYO BLANCA 10 VEL BOWL INOX 5LT 1500W", 669_000)) == [["a", "b"]]

    assert _grupos(("a", "Hervidor de Agua Ariete 929-935 - 1.7L", 695_000), ("b", "HERVIDORA ELÉCTRICA ARIETE 929/935 1,7L POSITANO 220V", 965_000)) == [["a", "b"]]


def test_no_mezcla():
    assert _grupos(("a", "Freidora Nappo NEF-242 8L", 508_000), ("b", "Freidora Nappo NEF-276 8L", 746_000)) == [["a"], ["b"]]
    # sin modelo no se sabe si es la misma
    assert _grupos(("a", "Licuadora Midea 1.5 L.", 203_000), ("b", "Licuadora Midea De Vidrio 1.5 L. 1.000 W.", 261_000)) == [["a"], ["b"]]
    # el modelo lleva los litros adentro
    assert _grupos(("a", "HERVIDORA SPEED 1.5L SJE1.5L", 125_000), ("b", "Jarra Eléctrica Speed SJE1.7LII - Blanco 1.7L", 192_000)) == [["a"], ["b"]]
    # el título trae dos modelos: vale el último
    assert _grupos(("a", "AIRFRYER HAUSTEC HAAIRF-10SDN 10 LITROS", 597_500), ("b", "AIRFRYER HAUSTEC HAAIRF-10SDN 5.5 LITROS HAAIRF-5SDN", 293_000)) == [["a"], ["b"]]
    # misma línea, otro tamaño
    assert _grupos(("a", "Freidora Tokyo Crispy 4L", 300_000), ("b", "Freidora Tokyo Crispy 8L", 450_000)) == [["a"], ["b"]]


def test_nombre():
    def n(titulo):
        return agrupar([Oferta("a", "1", titulo, "https://x/a", 300_000)])[0].nombre
    assert n("Freidora Nappo NEF-259 Digital sin Aceite Shine 6,5L") == "Freidora Nappo NEF259 6,5L"
    assert n("Cafetera Nappo NEC-127 con 2 Tazas") == "Cafetera Nappo NEC127"
    assert n("Cafetera Oster BVSTDC01 12 Tazas") == "Cafetera Oster BVSTDC01 12 tazas"
