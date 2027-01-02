import re
from pathlib import Path

from chetek.collectors import fenicio, porta, shopify, universo
from chetek.match import agrupar
from chetek.models import Oferta, PlanCuotas
from chetek.normalize import atributos

FX = Path(__file__).parent / "fixtures"


def test_bristol_fenicio():
    o = fenicio.parsear_articulo((FX / "bristol_producto.html").read_text(encoding="utf-8"), "bristol", "u")
    assert o.sku_tienda == "BS3588698"
    assert o.precio_contado == 1_219_000
    assert o.marca == "Samsung"
    assert [(p.n_cuotas, p.monto_cuota) for p in o.planes] == [(18, 89_000)]
    assert o.precio_lista is None  # no tomar precios de productos relacionados


def test_alex_porta():
    o = porta.parsear_producto((FX / "alex_producto.html").read_text(encoding="utf-8"), "alex", "u")
    assert o.precio_contado == 379_000
    assert o.precio_lista == 461_000
    assert o.plan(10).monto_cuota == 52_000
    assert o.en_stock is True


def test_inverfin_cuotas():
    c = shopify.cuotas_desde_html((FX / "inverfin_coleccion.html").read_text(encoding="utf-8"))
    assert len(c) >= 20
    assert all(p.monto_cuota > 1000 for planes in c.values() for p in planes)


def test_atributos_celular():
    a = atributos("Celular Samsung Galaxy A17 128GB/4GB - Gris")
    assert (a.categoria, a.marca, a.almacenamiento_gb, a.ram_gb, a.modelo_tokens) == ("celulares", "samsung", 128, 4, ("a17",))
    b = atributos("CELULAR XIAOMI REDMI 10A 3GB/64GB")
    assert (b.marca, b.almacenamiento_gb, b.ram_gb) == ("xiaomi", 64, 3)


def test_atributos_tv():
    a = atributos('Televisor Samsung 55" Crystal UHD 4K UN55DU7000')
    assert (a.categoria, a.marca, a.pulgadas, a.codigo_modelo) == ("televisores", "samsung", 55, "UN55DU7000")


def _o(tienda, titulo, precio, planes=()):
    return Oferta(tienda, titulo, titulo, "u", precio, planes=[PlanCuotas(n, m) for n, m in planes])


def test_matching_mismo_modelo_distinto_color():
    gs = agrupar([
        _o("bristol", "Celular Samsung Galaxy A17 128GB/4GB - Gris", 1_219_000, [(18, 89_000)]),
        _o("alex", "CELULAR SAMSUNG GALAXY A17 4/128GB NEGRO", 1_199_000),
        _o("nissei", "Samsung Galaxy A17 Dual 128 GB 4GB RAM - Azul", 1_150_000),
    ])
    assert len(gs) == 1 and len(gs[0].tiendas) == 3


def test_matching_no_mezcla_variantes_ni_capacidades():
    gs = agrupar([
        _o("bristol", "Celular Samsung Galaxy A17 128GB", 1_219_000),
        _o("alex", "Celular Samsung Galaxy A17 5G 128GB", 1_499_000),
        _o("nissei", "Samsung Galaxy A17 256GB", 1_450_000),
        _o("inverfin", "iPhone 15 Pro 256GB", 9_000_000),
        _o("alex", "iPhone 15 Pro Max 256GB", 10_000_000),
    ])
    assert all(len(g.ofertas) == 1 for g in gs)


def test_recargo():
    o = _o("x", "y", 1_000_000, [(10, 120_000)])
    assert round(o.recargo(o.plan(10)), 2) == 0.20


def test_gonzalez_gimenez_cuota_promocional():
    o = porta.parsear_producto((FX / "gg_producto.html").read_text(encoding="utf-8"), "gonzalezgimenez", "u")
    assert o.precio_contado == 2_834_000 and o.precio_lista == 3_324_000
    assert o.marca == "Electrolux"
    assert o.plan(18).monto_cuota == 249_000  # usa monto_oferta, no el monto regular


def test_chacomer():
    from chetek.collectors import chacomer
    o = chacomer.parsear_producto((FX / "chacomer_producto.html").read_text(encoding="utf-8"), "chacomer", "u")
    assert o.precio_contado == 3_154_900 and o.precio_lista == 5_130_900
    assert "DC44" in o.titulo and o.marca == "ELECTROLUX"
    assert o.plan(15).monto_cuota == 419_000


def test_electrojet():
    from chetek.collectors import electrojet
    o = electrojet.parsear_producto((FX / "electrojet_producto.html").read_text(encoding="utf-8"), "electrojet", "u")
    assert o.precio_contado == 1_168_000 and o.precio_lista == 1_285_000
    assert o.plan(18).monto_cuota == 110_000


def test_matching_heladera_por_codigo():
    gs = agrupar([
        _o("gonzalezgimenez", "Heladera Electrolux DC-44 362 L 2P", 2_834_000),
        _o("chacomer", "HELADERA ELECTROLUX DC44 362 LITROS BLANCO", 3_154_900),
        _o("olier", "Heladera Electrolux DF-44 362 L", 3_000_000),
    ])
    assert sorted(len(g.ofertas) for g in gs) == [1, 2]


def test_matching_sommier_por_medida():
    gs = agrupar([
        _o("koala", "Sommier Koala Top Plus 140x190 cm", 2_836_000),
        _o("alex", "JUEGO DE SOMMIER KOALA TOP PLUS 1,40 X 1,90", 3_100_000),
        _o("electroban", "Sommier Koala Top Plus 160x200 cm", 3_500_000),
    ])
    assert sorted(len(g.ofertas) for g in gs) == [1, 2]


def test_matching_moto():
    gs = agrupar([
        _o("inverfin", "MOTO KENTON GTR 150 NEGRO", 9_000_000),
        _o("bristol", "Motocicleta Kenton GTR 150cc - Rojo", 8_800_000),
        _o("alex", "MOTO KENTON GTR 200", 11_000_000),
    ])
    assert sorted(len(g.ofertas) for g in gs) == [1, 2]


def test_matching_moto_chacomer_con_codigo_interno():
    gs = agrupar([
        _o("chacomer", "MOTOCICLETA CUB/MOTONETA KENTON BLITZ 110 DLX + 59012249", 6_669_000),
        _o("gonzalezgimenez", "Moto Kenton Blitz 110 DLX Blanco", 6_744_000),
    ])
    assert len(gs) == 1


def test_nissei_cuotas_con_tarjeta():
    from chetek.collectors import magento_graphql as mg
    from chetek.report import bancos_cuota_minima

    promos = mg.promo_bancaria((FX / "nissei_producto.html").read_text(encoding="utf-8"))
    assert [n for n, _ in promos] == [18, 12]
    assert promos[0][1] == ["Basa", "Interfisa", "Bancop"]
    it = {"sku": "CHA-IB55S", "name": "Heladera Electrolux Inverse IB55S", "url_key": "x", "stock_status": "IN_STOCK",
          "price_range": {"minimum_price": {"regular_price": {"value": 13790999.73}, "final_price": {"value": 13790999.73}}}}
    o = mg.item_a_oferta(it, "nissei", "https://nissei.com/py", "heladeras", promos)
    # Lo mismo que muestra la página: 18 x Gs. 766.167 y 12 x Gs. 1.149.250, sin intereses.
    assert o.cuota_minima == PlanCuotas(18, 766_167, "tarjeta")
    assert o.plan(12).monto_cuota == 1_149_250
    assert abs(o.recargo(o.cuota_minima)) < 0.001
    assert bancos_cuota_minima(o) == "Basa, Interfisa, Bancop"
    # Sin stock, Nissei no muestra cuotas.
    sin_stock = mg.item_a_oferta({**it, "stock_status": "OUT_OF_STOCK"}, "nissei", "https://nissei.com/py", "heladeras", promos)
    assert sin_stock.planes == []
    # Si no se pudo leer la promo, queda solo el contado.
    assert mg.item_a_oferta(it, "nissei", "https://nissei.com/py", "heladeras", []).planes == []


def test_chacomer_suma_productos_de_semanas_anteriores():
    from chetek.collectors import chacomer
    cab = "tienda,sku_tienda,titulo,marca,contado,precio_lista,en_stock,planes,url\n"
    h1 = cab + "chacomer,A1,Heladera X,,1,,1,,https://www.chacomer.com.py/heladera-hisense-x.html\n"
    h2 = (cab + "chacomer,B2,Moto Y,,1,,1,,https://www.chacomer.com.py/motocicleta-kenton-y.html\n"
          "chacomer,C3,Raro,,1,,1,,https://www.chacomer.com.py/heladera-z.html?p=2\n"
          "alex,D4,Heladera Alex,,1,,1,,https://www.alex.com.py/producto/1/heladera\n")
    assert chacomer.urls_de_historial([h1, h2], "chacomer") == {
        "https://www.chacomer.com.py/heladera-hisense-x.html",
        "https://www.chacomer.com.py/motocicleta-kenton-y.html",
    }

    class Falso:
        def __init__(self):
            self.pedidas = []

        def get(self, u):
            self.pedidas.append(u)
            return ""

    c = Falso()
    list(chacomer.recolectar(c, "chacomer", "https://www.chacomer.com.py", ["heladeras"], historial=[h1, h2], planilla=[]))
    assert "https://www.chacomer.com.py/heladera-hisense-x.html" in c.pedidas
    assert not any("motocicleta" in u or "?" in u for u in c.pedidas)  # solo categorías pedidas, nada bloqueado

def test_tupi_listado():
    from chetek.collectors import tupi
    os_ = tupi.parsear_listado((FX / "tupi_listado.html").read_text(encoding="utf-8"), "tupi", "celulares")
    assert [o.sku_tienda for o in os_] == ["232041", "MKP184553"]
    a, b = os_
    assert a.titulo == "CELULAR APPLE IPHONE 13 PRO 128GB 5G GRAFITO CPO REACONDICIONADO LL/A2483"
    assert a.url.endswith("/producto/232041/CELULAR-APPLE-IPHONE-13-PRO-128GB-5G-GRAFITO-CPO-REACONDICIONADO-LL-A2483-")
    assert (a.precio_contado, a.precio_lista, a.en_stock) == (4_097_000, 4_528_000, True)
    # la cuota vigente, no la tachada
    assert [(p.n_cuotas, p.monto_cuota) for p in a.planes] == [(2, 2_067_000), (3, 1_447_000), (12, 423_000), (15, 360_000)]
    assert (b.precio_contado, b.precio_lista, b.en_stock) == (4_340_000, 4_515_000, None)
    assert b.plan(15).monto_cuota == 495_000 and len(b.planes) == 3


def test_tv_sin_soporte_no_es_accesorio():
    a = atributos('TV JAM 43" SMART LED FHD GOOGLE TV GTM5ULTRA-43NSA SIN SOPORTE')
    assert (a.categoria, a.pulgadas) == ("televisores", 43)
    assert atributos("SOPORTE DE PARED PARA TV 32 A 55").categoria == "accesorios"


def test_tupi_recorre_paginas():
    from chetek.collectors import tupi
    html = (FX / "tupi_listado.html").read_text(encoding="utf-8")

    class Falso:
        pedidos = []

        def get_json(self, url):
            self.pedidos.append(url)
            if "page=2" in url:
                return {"hay_mas": False, "next_data_url": "", "response": html}  # repetidos: se descartan
            return {"hay_mas": True, "response": html,
                    "next_data_url": "https://www.tupi.com.py/buscar_paginacion_v4.php?tipo=categoria&categorias=443&page=2"}

    c = Falso()
    os_ = list(tupi.recolectar(c, "tupi", "https://www.tupi.com.py", ["celulares"]))
    assert len([p for p in c.pedidos if "categorias=443" in p and "page" not in p]) == 1 and len(os_) == 2


def test_tupi_no_corta_en_100_paginas(monkeypatch, capsys):
    """Muebles tiene más de 135 páginas y se cortaba en la 100 (visto el 22/12/2026)."""
    from chetek.collectors import tupi

    class Falso:
        def __init__(self, paginas):
            self.n, self.paginas = 0, paginas

        def get_json(self, url):
            self.n += 1
            return {"hay_mas": self.n < self.paginas, "response": "",
                    "next_data_url": f"https://www.tupi.com.py/buscar_paginacion_v4.php?page={self.n + 1}"}

    c = Falso(150)
    list(tupi.recolectar_sitio(c, "tupi", "https://www.tupi.com.py", ["sommiers"]))
    assert c.n == 150 and "AVISO" not in capsys.readouterr().out
    monkeypatch.setattr(tupi, "MAX_PAGINAS", 5)
    c = Falso(150)
    list(tupi.recolectar_sitio(c, "tupi", "https://www.tupi.com.py", ["sommiers"]))
    assert c.n == 5 and "quedaron productos sin leer" in capsys.readouterr().out


def test_chacomer_planilla_de_enlaces():
    from chetek.collectors import chacomer
    from chetek.models import Oferta
    n = chacomer.normalizar_enlace
    assert n(" chacomer.com.py/motocicleta-kenton-go-125.html?utm=x#arriba ") == \
        "https://www.chacomer.com.py/motocicleta-kenton-go-125.html"
    assert n("https://www.chacomer.com.py/moto/kenton.html") is None  # categoría, no producto
    assert n("https://www.alex.com.py/producto/1/x") is None
    csv_planilla = ("Enlace del producto,Estado\n"
                    "https://www.chacomer.com.py/heladera-a.html,OK\n"
                    ",\n"
                    "https://www.chacomer.com.py/heladera-b.html,\n"
                    "hola,\n")
    enlaces = chacomer.enlaces_de_planilla(csv_planilla)
    assert enlaces == ["https://www.chacomer.com.py/heladera-a.html",
                       "https://www.chacomer.com.py/heladera-b.html", "hola"]
    o = Oferta(tienda="chacomer", sku_tienda="A", titulo="HELADERA A", url=enlaces[0], precio_contado=1)
    estados = dict(chacomer.estado_enlaces(enlaces, [o]))
    assert estados[enlaces[0]] == "OK: HELADERA A"
    assert estados[enlaces[1]].startswith("No funciona")
    assert estados["hola"].startswith("No es un enlace")
    assert dict(chacomer.estado_enlaces(enlaces[:1], []))[enlaces[0]].startswith("Sin revisar")

    class Falso:
        def __init__(self):
            self.pedidas = []

        def get(self, u):
            self.pedidas.append(u)
            return ""

    c = Falso()
    list(chacomer.recolectar(c, "chacomer", "https://www.chacomer.com.py", ["motos"], historial=[],
                             planilla=enlaces))
    assert "https://www.chacomer.com.py/heladera-b.html" in c.pedidas  # de la planilla, sin filtrar categoría


def test_electromax_producto():
    from chetek.collectors import electromax
    html = (FX / "electromax_producto.html").read_text(encoding="utf-8")
    url = "https://electromax.com.py/producto/9786/celular-iphone-15-128gb"
    o = electromax.parsear_producto(html, "electromax", url, "celulares")
    assert (o.sku_tienda, o.titulo, o.precio_contado, o.marca) == ("9786", "CELULAR IPHONE 15 128GB", 4_310_000, "IPHONE")
    # solo las cuotas de la ficha, no las de los productos relacionados
    assert [(p.n_cuotas, p.monto_cuota, p.tipo) for p in o.planes] == [(12, 484_000, "propia"), (18, 369_000, "propia")]
    assert o.imagen.endswith(".webp")


def test_electromax_listado_y_recorrido():
    from chetek.collectors import electromax
    lst = (FX / "electromax_listado.html").read_text(encoding="utf-8")
    ficha = (FX / "electromax_producto.html").read_text(encoding="utf-8")
    urls = electromax.urls_listado(lst)
    assert [u.split("/")[4] for u in urls] == ["111000515", "111000509"]

    class Falso:
        pedidos = []

        def get(self, url):
            self.pedidos.append(url)
            return lst if "/familia/" in url or "/rubro/" in url or "/buscar" in url else ficha

    c = Falso()
    os_ = list(electromax.recolectar(c, "electromax", "https://electromax.com.py", ["heladeras", "motos"]))
    # dos listados de heladeras con los mismos productos: cada ficha se abre una sola vez
    assert len(os_) == 2
    assert not any("page=" in u for u in c.pedidos)
    assert sum("/producto/" in u for u in c.pedidos) == 2


def test_electromax_sin_cuotas():
    import re
    from chetek.collectors import electromax
    html = re.sub(r'<select.*?</select>', "", (FX / "electromax_producto.html").read_text(encoding="utf-8"), flags=re.S)
    o = electromax.parsear_producto(html, "electromax", "https://electromax.com.py/producto/9786/x")
    # sin planes en la ficha: queda solo el contado (no se toman las cuotas de relacionados)
    assert o.precio_contado == 4_310_000 and o.planes == []


def test_electrojet_recorre_listados():
    from chetek.collectors import electrojet
    lst = (FX / "electrojet_listado.html").read_text(encoding="utf-8")
    ficha = (FX / "electrojet_producto.html").read_text(encoding="utf-8")
    base = "https://electrojet.com.py"
    assert len(electrojet.urls_listado(lst, base)) == 3  # sin repetidos ni enlaces a categorías

    class Falso:
        pedidos = []
        def get(self, url):
            self.pedidos.append(url)
            if url.endswith("/sitemap.xml"):  # el sitemap ya no trae productos
                return "<urlset><url><loc>https://electrojet.com.py/nosotros</loc></url></urlset>"
            return lst if "/categorias/" in url else ficha

    c = Falso()
    os_ = list(electrojet.recolectar(c, "electrojet", base, ["heladeras"]))
    assert len(os_) == 3
    assert f"{base}/categorias/heladeras" in c.pedidos


def test_electrojet_relee_el_listado_vacio(capsys):
    """El 22/12/2026 el listado de Samsung vino vacío y sin error, y faltaron 12 celulares."""
    from chetek.collectors import electrojet
    lst = (FX / "electrojet_listado.html").read_text(encoding="utf-8")
    ficha = (FX / "electrojet_producto.html").read_text(encoding="utf-8")

    class Falso:
        def __init__(self):
            self.pedidos = []

        def get(self, url):
            self.pedidos.append(url)
            if url.endswith("/categorias/samsung"):
                return lst if self.pedidos.count(url) == 2 else "<html></html>"
            return ficha if "/producto/" in url else "<html></html>"

    c = Falso()
    assert len(list(electrojet.recolectar(c, "electrojet", "https://electrojet.com.py", ["celulares"]))) == 3
    assert c.pedidos.count("https://electrojet.com.py/categorias/nokia") == 2  # vacío de verdad: dos lecturas y listo
    salida = capsys.readouterr().out
    assert "nokia sin productos" in salida and "samsung sin productos" not in salida


def test_wilmar_woocommerce():
    import json
    from chetek.collectors import woocommerce
    datos = json.loads((FX / "wilmar_productos.json").read_text(encoding="utf-8"))

    class Falso:
        pedidos = []
        def get_json(self, url):
            self.pedidos.append(url)
            return datos if "category=57" in url else []

    c = Falso()
    os_ = list(woocommerce.recolectar(c, "wilmar", "https://wilmarcenter.com.py", ["heladeras"]))
    assert len(c.pedidos) == 1  # página incompleta: no pide la siguiente
    # el congelador no entra como heladera
    assert [o.sku_tienda for o in os_] == ["25744", "1"]
    a, b = os_
    assert a.titulo == "HELADERA TCL 360L. – P286TM – BLANCO"
    # la ficha muestra 3.343.000: no tomar sale_price
    assert (a.precio_contado, a.precio_lista, a.marca, a.en_stock, a.planes) == (3_343_000, None, "TCL", True, [])
    # ejemplo armado a mano: oferta real (precio menor que el regular)
    assert (b.precio_contado, b.precio_lista, b.en_stock) == (1_900_000, 2_000_000, False)


def test_rubendario_listado():
    import json
    from chetek.collectors import rubendario
    d = json.loads((FX / "rubendario_listado.json").read_text(encoding="utf-8"))
    os_ = rubendario.parsear_pagina(d, "rubendario", ["celulares", "lavarropas"])
    # secarropas y centrífuga no son lavarropas; "TELEFONO ..." sí es celular
    assert [o.sku_tienda for o in os_] == ["LE95F", "CSA17"]
    a, b = os_
    assert (a.precio_contado, a.en_stock, a.categoria_tienda) == (1_725_000, True, "lavarropas")
    assert [(p.n_cuotas, p.monto_cuota) for p in a.planes] == [(2, 1_010_000), (3, 675_000), (12, 225_000), (18, 160_000)]
    assert (b.categoria_tienda, b.en_stock, b.planes) == ("celulares", False, [])


def test_rubendario_recorre_paginas_y_categorias():
    import json
    from chetek.collectors import rubendario
    d = json.loads((FX / "rubendario_listado.json").read_text(encoding="utf-8"))

    class Falso:
        pedidos = []

        def get_json(self, url):
            self.pedidos.append(url)
            return {"paginacion": {"last_page": 2, "data": d["paginacion"]["data"]}}

    c = Falso()
    os_ = list(rubendario.recolectar(c, "rubendario", "https://www.rubendariocomercial.com.py", ["lavarropas", "motos"]))
    # lavarropas (52) y Hogar (40) y Outlet (162), 2 páginas cada una; motos no existe; sin repetidos
    assert [u.split("?")[1] for u in c.pedidos] == [
        "page=1&categorias=52", "page=2&categorias=52", "page=1&categorias=40", "page=2&categorias=40",
        "page=1&categorias=162", "page=2&categorias=162"]
    assert [o.sku_tienda for o in os_] == ["LE95F"]


def test_tupi_planilla():
    from datetime import date
    from chetek.collectors import tupi
    csv_ = (
        "fecha,codigo,titulo,enlace,contado,antes,cuotas,stock,categoria\n"
        "2026-11-20,232041,CELULAR VIEJO,https://www.tupi.com.py/producto/232041/X,4000000,,15x300000,si,celulares\n"
        "29/11/2026,232041,CELULAR APPLE IPHONE 13 PRO 128GB,https://www.tupi.com.py/producto/232041/X,4.097.000,4528000,"
        "2x2067000 15x360000,si,celulares\n"
        "fecha,codigo,titulo,enlace,contado,antes,cuotas,stock,categoria\n"   # encabezado pegado otra vez
        "2026-11-29,MKP1,MOTO KENTON,https://www.tupi.com.py/producto/MKP1/M,7708000,7999000,12x1002000,,motos\n"
        "2026-11-01,999,MUY VIEJO,https://www.tupi.com.py/producto/999/V,100000,,,si,celulares\n"
        "2026-11-29,888,OTRO SITIO,https://otro.com/producto/888,100000,,,si,celulares\n"
    )
    os_ = {o.sku_tienda: o for o in tupi.desde_planilla(csv_, "tupi", ["celulares", "motos"], hoy=date(2026, 11, 30))}
    assert set(os_) == {"232041", "MKP1"}
    a = os_["232041"]
    assert (a.titulo, a.precio_contado, a.precio_lista, a.en_stock) == ("CELULAR APPLE IPHONE 13 PRO 128GB", 4_097_000, 4_528_000, True)
    assert [(p.n_cuotas, p.monto_cuota) for p in a.planes] == [(2, 2_067_000), (15, 360_000)]
    assert os_["MKP1"].en_stock is None and os_["MKP1"].plan(12).monto_cuota == 1_002_000
    # solo las categorías pedidas
    assert set(o.sku_tienda for o in tupi.desde_planilla(csv_, "tupi", ["celulares"], hoy=date(2026, 11, 30))) == {"232041"}


def test_tupi_foto_desde_la_direccion():
    """La planilla no trae foto: se arma con el código y el nombre de la dirección del producto."""
    from chetek.collectors import tupi
    assert tupi.foto("https://www.tupi.com.py/producto/232041/CELULAR_X") == "https://www.tupi.com.py/imagen_articulo/232041__320__320__CELULAR_X"
    assert tupi.foto("https://www.tupi.com.py/producto/232041") is None
    assert tupi.foto("https://otro.com/producto/1/X") is None


def test_tupi_planilla_sin_categoria():
    """Copiado desde una búsqueda o un filtro: la categoría se deduce del nombre y lo demás se descarta."""
    from datetime import date
    from chetek.collectors import tupi
    csv_ = (
        "2026-11-29,1,HELADERA TOKYO 300L,https://www.tupi.com.py/producto/1/H,2500000,,12x250000,si,\n"
        "2026-11-29,MKP2,BANCO DE JARDIN DE MADERA,https://www.tupi.com.py/producto/MKP2/B,900000,,,si,\n"
    )
    os_ = tupi.desde_planilla(csv_, "tupi", ["heladeras", "celulares"], hoy=date(2026, 11, 29))
    assert [(o.sku_tienda, o.categoria_tienda) for o in os_] == [("1", "heladeras")]


def test_tupi_sin_sitio_usa_planilla(monkeypatch):
    from chetek.collectors import tupi

    class Bloqueado:
        def get_json(self, url):
            raise RuntimeError("403")

    hoy = __import__("datetime").date.today().isoformat()
    monkeypatch.setattr(tupi, "leer_archivo_datos", lambda: "")
    monkeypatch.setattr(tupi, "leer_planilla", lambda: f"{hoy},1,TV JAM 43,https://www.tupi.com.py/producto/1/TV,1427000,,,si,televisores\n")
    os_ = list(tupi.recolectar(Bloqueado(), "tupi", "https://www.tupi.com.py", ["televisores"]))
    assert [o.sku_tienda for o in os_] == ["1"]


def test_tupi_filas_de_la_pc_vuelven_iguales():
    """Lo que sube la PC (tupi/precios.csv en la rama datos) se lee con el mismo lector que la planilla."""
    from datetime import date
    from chetek.collectors import tupi
    from chetek.models import Oferta, PlanCuotas
    o = Oferta(tienda="tupi", sku_tienda="92267", titulo="HELADERA ELECTROLUX 488L, IB55S",
               url="https://www.tupi.com.py/producto/92267/H", precio_contado=8_102_000, precio_lista=8_500_000,
               categoria_tienda="heladeras", en_stock=True,
               planes=[PlanCuotas(2, 4_102_000, "propia"), PlanCuotas(15, 866_000, "propia")])
    texto = tupi.a_texto([o], date(2026, 12, 6))
    assert texto.splitlines()[0] == ",".join(tupi.COLUMNAS)
    (b,) = tupi.desde_planilla(texto, "tupi", ["heladeras"], hoy=date(2026, 12, 7))
    assert (b.titulo, b.precio_contado, b.precio_lista, b.en_stock, b.categoria_tienda) == (
        o.titulo, 8_102_000, 8_500_000, True, "heladeras")
    assert [(p.n_cuotas, p.monto_cuota) for p in b.planes] == [(2, 4_102_000), (15, 866_000)]


def test_tupi_vigencia_corta():
    """Un precio de hace 5 días ya no se usa: mejor sin Tupi que con un precio viejo como si fuera de hoy."""
    from datetime import date
    from chetek.collectors import tupi
    fila = "{},1,TV JAM 43,https://www.tupi.com.py/producto/1/TV,1427000,,,si,televisores\n"
    assert len(tupi.desde_planilla(fila.format("2026-12-03"), "tupi", ["televisores"], hoy=date(2026, 12, 7))) == 1
    assert tupi.desde_planilla(fila.format("2026-12-02"), "tupi", ["televisores"], hoy=date(2026, 12, 7)) == []


def test_tupi_sin_sitio_usa_lo_de_la_pc_y_la_planilla(monkeypatch):
    from chetek.collectors import tupi

    class Bloqueado:
        def get_json(self, url):
            raise RuntimeError("403")

    hoy = __import__("datetime").date.today().isoformat()
    pc = (",".join(tupi.COLUMNAS) + "\n"
          f"{hoy},1,TV JAM 43,https://www.tupi.com.py/producto/1/TV,1427000,,,si,televisores\n")
    monkeypatch.setattr(tupi, "leer_archivo_datos", lambda: pc)
    monkeypatch.setattr(tupi, "leer_planilla",
                        lambda: f"{hoy},2,TV TOKYO 32,https://www.tupi.com.py/producto/2/TV,900000,,,si,televisores\n")
    os_ = list(tupi.recolectar(Bloqueado(), "tupi", "https://www.tupi.com.py", ["televisores"]))
    assert sorted(o.sku_tienda for o in os_) == ["1", "2"]


def test_tupi_planilla_mas_vieja_que_la_pc_no_cuenta(monkeypatch):
    """03/12: 1.370 filas de la planilla del 29/11 se sumaban a las 2.161 que subió la PC."""
    from datetime import date, timedelta
    from chetek.collectors import tupi

    class Bloqueado:
        def get_json(self, url):
            raise RuntimeError("403")

    hoy, ayer = date.today(), date.today() - timedelta(days=1)
    pc = (",".join(tupi.COLUMNAS) + "\n"
          f"{hoy},1,TV JAM 43,https://www.tupi.com.py/producto/1/TV,1427000,,,si,televisores\n")
    monkeypatch.setattr(tupi, "leer_archivo_datos", lambda: pc)
    monkeypatch.setattr(tupi, "leer_planilla",
                        lambda: f"{ayer},2,TV TOKYO 32,https://www.tupi.com.py/producto/2/TV,900000,,,si,televisores\n")
    os_ = list(tupi.recolectar(Bloqueado(), "tupi", "https://www.tupi.com.py", ["televisores"]))
    assert [o.sku_tienda for o in os_] == ["1"]


def test_pagina_boton_tupi_al_dia():
    import importlib.util
    from pathlib import Path
    ruta = Path(__file__).parent.parent / "herramientas" / "armar_tupi_boton.py"
    spec = importlib.util.spec_from_file_location("armar", ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert (ruta.parent.parent / "web" / "tupi-boton.html").read_text(encoding="utf-8") == m.pagina(), \
        "correr: python herramientas/armar_tupi_boton.py"


def test_pagina_boton_chacomer_al_dia():
    import importlib.util
    import sys
    from pathlib import Path
    ruta = Path(__file__).parent.parent / "herramientas" / "armar_chacomer_boton.py"
    sys.path.insert(0, str(ruta.parent))
    spec = importlib.util.spec_from_file_location("armar_chacomer", ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    pagina = (ruta.parent.parent / "web" / "chacomer-boton.html").read_text(encoding="utf-8")
    assert pagina == m.pagina(), "correr: python herramientas/armar_chacomer_boton.py"
    assert "javascript:" in pagina and "chacomer" in pagina


def test_motos_tipo_y_codigo():
    a = atributos("MOTOCICLETA UTILITARIA KENTON FORZA 150")
    b = atributos("Moto Kenton FORZA 150CC")
    assert (a.marca, a.capacidad, a.modelo_tokens) == (b.marca, b.capacidad, b.modelo_tokens) == ("kenton", 150, ("forza",))
    t = atributos("MOTO TAIGA TL200-XPERT")
    assert (t.capacidad, t.modelo_tokens) == (200, ("tl", "xpert"))
    # "Free Full" no es lo mismo que "Free"
    assert atributos("MOTO TAIGA TL 110-2G FREE FULL").modelo_tokens != atributos("MOTO TAIGA TL 110-2G FREE").modelo_tokens
    assert atributos("Moto a batería Biemme Super Trike").categoria != "motos"


def test_motos_slug_motoneta():
    from chetek.collectors.base import SLUG_CATEGORIAS
    assert SLUG_CATEGORIAS["motos"].search("motoneta-taiga-tl-110-2g-full-2023")
    assert not SLUG_CATEGORIAS["motos"].search("motosierra-stihl-ms-180")


def test_slug_telefono_celular_y_juego_de_somier():
    """Electroban (15/12/2026): "telefono-celular-..." y "juego-de-somier-..." quedaban afuera."""
    from chetek.collectors.base import SLUG_CATEGORIAS
    cel, som = SLUG_CATEGORIAS["celulares"], SLUG_CATEGORIAS["sommiers"]
    assert all(cel.search(s) for s in ["telefono-celular-xiaomi-redmi-15c-8256gb", "celular-samsung-a07", "iphone-15"])
    assert not any(cel.search(s) for s in ["telefono-inalambrico-panasonic", "telefono-fijo-intelbras",
                                           "soporte-para-telefono-celular"])
    assert all(som.search(s) for s in ["juego-de-somier-emotion-colchones-parana", "juego-de-sommier-parana"])
    assert not som.search("juego-de-sabanas-queen")


def _reimpex(id, nombre, modelo, marca, cat, resumen="", n=30, monto=399000, precio=9990000):
    return {"id": id, "nombre": nombre, "modelo": modelo, "codigo_articulo": f"C{id}", "getPrecio": precio,
            "getPrecioAnterior": 0, "existencia": 0, "url_ver": f"https://www.reimpex.com.py/x/producto/{id}/y",
            "cuotas": [{"cantidad": n, "monto_cuota": monto}],
            "producto": {"categoria_id": cat, "marca": {"nombre": marca}, "resumen": resumen}}


def test_reimpex():
    """15/12/2026: solo motos; sin stock informado; con entrega mínima la cuota no se compara."""
    from chetek.collectors.porta import ofertas_reimpex
    entrega = "<p>Sujeto\r\na entrega mínima de Gs. 5.000.000</p>"
    os_ = ofertas_reimpex([
        _reimpex(1, "HT 200 BA NEGRO", "HT 200 BA", "LEOPARD", 10),
        _reimpex(5, "HB 110 BUZZ A MARUTI AZUL", "HB 110 BUZZ A MARUTI", "MARUTI", 11),
        _reimpex(18, "HB 110 BUZZ LUXURY BLANCO", "HB 110 LUXURY", "LEOPARD", 11),
        _reimpex(295, "HB110 BUZZ LUXURY PLUS ROJO", "HB 110 LUXURY", "LEOPARD", 11),
        _reimpex(73, "SRV 350 BLANCO", "SRV 350 (QJ350-12E)", "QJMOTOR", 14, "*Sujeto a entrega de la primera cuota", 37),
        _reimpex(123, "HUNTER 350 REBEL BLUE", "HUNTER 350", "ROYAL ENFIELD", 14, entrega, 37, 996000),
        _reimpex(297, "HUNTER 350 TOKYO BLACK", "HUNTER 350", "ROYAL ENFIELD", 14, "", 37, 996000),
        _reimpex(91, "CASCO QJMOTOR RR", "CASCO QJMOTOR RR", "QJMOTOR", 40),
    ], "reimpex")
    o = {x.sku_tienda: x for x in os_}
    assert [x.titulo for x in os_] == [
        "Moto Leopard HT 200 BA", "Moto Maruti HB 110 BUZZ A", "Moto Leopard HB 110 LUXURY",
        "Moto Leopard HB 110 LUXURY PLUS", "Moto Qjmotor SRV 350", "Moto Royal Enfield HUNTER 350",
        "Moto Royal Enfield HUNTER 350"]
    assert all(x.en_stock is None for x in os_)
    assert (o["C1"].precio_contado, o["C1"].planes[0].n_cuotas, o["C1"].planes[0].monto_cuota) == (9990000, 30, 399000)
    assert o["C73"].planes and o["C73"].nota_cuotas is None
    # el color sin la aclaración hereda la entrega mínima de su modelo
    for c in ("C123", "C297"):
        assert o[c].planes == [] and o[c].nota_cuotas == "En cuotas, con entrega mínima de Gs. 5.000.000"


def test_reimpex_sin_foto():
    from chetek.collectors.porta import ofertas_reimpex
    s = {**_reimpex(1, "HT 200 BA AZUL", "HT 200 BA", "LEOPARD", 10),
         "primera_imagen": "https://www.reimpex.com.py/assets_template/img/image_placeholder.jpg"}
    assert ofertas_reimpex([s], "reimpex")[0].imagen is None


def test_reimpex_atributos():
    a = atributos("Moto Leopard HT 200 BA", "Leopard")
    assert (a.categoria, a.marca, a.capacidad, a.modelo_tokens) == ("motos", "leopard", 200, ("ht", "ba"))
    assert atributos("Moto Maruti HB 110 BUZZ A", "Maruti").marca == "maruti"
    assert atributos("Moto Qjmotor SRK 600", "Qjmotor").modelo_tokens == ("srk",)


def test_alex_moto_star_listado():
    from chetek.collectors.porta import oferta_moto
    s = {"nombre": "XRM 150", "codigo_articulo": "XRM150-CKD", "getPrecio": 8650000, "precio_lista": 9422000,
         "existencia": 1, "url_ver": "https://www.alex.com.py/producto/2329/xrm-150",
         "cuotas": [{"cuota": 12, "monto_cuota": 900000}],
         "producto": {"titulo_pagina": "Moto Star XRM 150cc", "marca": {"nombre": "MOTOSTAR"}}}
    o = oferta_moto(s, "alex")
    a = atributos(o.titulo, o.marca, o.categoria_tienda)
    assert o.titulo == "Moto Star XRM 150" and o.precio_contado == 8650000 and o.en_stock
    assert (a.categoria, a.marca, a.capacidad, a.modelo_tokens) == ("motos", "star", 150, ("xrm",))


def test_muebles_categoria():
    from chetek.normalize import detectar_categoria as d
    assert d("LIVING OPORTO 2 CUERPOS PLATA TOSCANA", None) == "muebles"
    assert d("Rack TV Clásico Lustre Miel", None) == "muebles"
    assert d("Ropero Henn Caju 6 Puertas", None) == "muebles"
    assert d("JUEGO DE MESA METALPLAST ISABELLA 001 C/4SIL", None) == "muebles"
    assert d("Mesa de planchar Tramontina", None) != "muebles"
    assert d("Anafe de mesa 2 hornallas", None) != "muebles"
    assert d("Juego de mesa Monopoly", None) != "muebles"
    assert d("Smart TV Samsung 55 UN55DU7000", None) == "televisores"


def test_sommier_con_cabecera_no_es_accesorio():
    a = atributos("Sommier Koala Premium Gris Pillowtop 1.40 x 1.90 Base+Colchon+Cabecera")
    b = atributos("SOMIER KOALA PREMIUN PT 140X190 B+C+C NG")
    assert a.categoria == b.categoria == "sommiers" and a.medida == b.medida == "140x190"
    assert set(a.modelo_tokens) == set(b.modelo_tokens) == {"premium"}
    c = atributos("COLCHON DORMILAR NEO VITALIS 160 X 200CM")
    assert c.medida == "160x200-solo-colchon" and "160" not in c.modelo_tokens
    assert atributos("BASE KOALA PLUS 140X190 NEGRO").medida == "140x190-solo-base"


class _ClienteCatalogo:
    def __init__(self, paginas):
        self.paginas = paginas

    def get_json(self, url, **kw):
        n = int(url.split("page=")[1].split("&")[0])
        return {"paginacion": {"last_page": len(self.paginas), "data": self.paginas[n - 1]}}


def test_koala_catalogo_completo():
    paginas = [[{"id": 1, "nombre": "Colchon Koala Premium 140x190 PT", "getPrecio": 1912000, "url_ver": "u1"},
                {"id": 2, "nombre": "Living Malaga 2 cuerpos Grafito", "getPrecio": 3000000, "url_ver": "u2"}],
               [{"id": 3, "nombre": "Almohada Ultra Soft", "getPrecio": 200000, "url_ver": "u3"}]]
    of = list(porta.recolectar_api(_ClienteCatalogo(paginas), "koala", "b", ["sommiers", "muebles"]))
    assert [(o.titulo, o.categoria_tienda, o.marca, o.en_stock) for o in of] == [
        ("Colchon Koala Premium 140x190 PT", "sommiers", "Koala", None),  # sin dato de stock: no se da por agotado
        ("Living Malaga 2 cuerpos Grafito", "muebles", "Koala", None)]


def test_bigcenter_listado():
    from chetek.collectors import bigcenter
    html = (FX / "bigcenter_listado.html").read_text(encoding="utf-8")

    class Falso:
        pedidos = []
        def get(self, url):
            self.pedidos.append(url)
            if url.endswith("/page/2/"):
                raise RuntimeError("404")
            return html

    c = Falso()
    os_ = list(bigcenter.recolectar(c, "bigcenter", "https://bigcenter.com.py", ["heladeras"]))
    # sigue a la página 2 (da 404 y corta); el congelador no entra como heladera
    assert c.pedidos == ["https://bigcenter.com.py/categoria-producto/electrodomestico-de-cocina/heladera-congelador/",
                         "https://bigcenter.com.py/categoria-producto/electrodomestico-de-cocina/heladera-congelador/page/2/"]
    assert len(os_) == 1
    o = os_[0]
    assert o.titulo == "HELADERA GOODWEATHER GW-365 FRÍO HÚMESO 2 PUERTAS BLANCO"
    assert (o.precio_contado, o.precio_lista, o.en_stock, o.sku_tienda) == (2_100_000, 2_300_000, True, "91670")
    assert [(p.n_cuotas, p.monto_cuota) for p in o.planes] == [(3, 784_000), (6, 434_000), (9, 317_333), (12, 259_000)]
    sin_oferta = bigcenter.parsear_tarjeta(bigcenter.tarjetas(html)[0])
    assert (sin_oferta.precio_contado, sin_oferta.precio_lista) == (1_091_000, None)


def test_gohome_catalogo_shopify():
    import json
    datos = json.loads((FX / "gohome_productos.json").read_text(encoding="utf-8"))

    class Falso:
        def get_json(self, url):
            return datos if "page=1" in url else {"products": []}

    os_ = list(shopify.recolectar(Falso(), "gohome", "https://gohome.com.py", ["sommiers", "muebles"]))
    assert [(o.titulo, o.categoria_tienda) for o in os_] == [
        ("Colchón Vital 1,40 x 2,00 m", "sommiers"), ("Sofá cama Paris Beige", "muebles"),
        ("Combo Equal Somier 1,60x2,00m + Cabecera + Mesitas", "sommiers")]  # la funda de almohada no entra
    assert all(o.marca == "Go Home" and o.planes == [] for o in os_)
    assert (os_[1].precio_contado, os_[1].precio_lista, os_[2].en_stock) == (2_500_000, 2_550_000, False)


def test_mecal_catalogo_porta():
    import json
    datos = json.loads((FX / "mecal_listado.json").read_text(encoding="utf-8"))
    portada = '<a href="https://www.mecalmuebles.com.py/marca/20/anji-daming">x</a><a href="/marca/8/santos-andira">y</a>'

    class Falso:
        def get(self, url):
            return portada
        def get_json(self, url):
            return datos

    os_ = list(porta.recolectar_api(Falso(), "mecal", "https://www.mecalmuebles.com.py", ["muebles"]))
    assert [o.sku_tienda for o in os_] == ["51666", "STHE3206FN"]  # el regatón (repuesto) no entra
    zap, silla = os_
    # la web solo muestra el contado: el precio_lista (842.000) no es un "antes"
    assert (zap.precio_contado, zap.precio_lista, zap.marca) == (590_000, None, None)
    assert (silla.marca, silla.plan(12).monto_cuota, silla.en_stock) == ("Anji Daming", 79_000, True)
    assert len(zap.planes) == 7


def test_muebles_tupi_sin_electro_ni_mascotas():
    from chetek.normalize import detectar_categoria as d
    assert d("CAMA SOMMIER SUPERSPUMA 140X190 HARMONY BEIGE", None) == "sommiers"
    for t in ("PANEL LED BACKLITE EMBUTIDO CUADRADO 6060", "CAMA PARA MASCOTA CHIQUI AZUL",
              "JUEGO DE SABANAS TEKA ORGANIC PARA CAMA", "SILLA SANITARIA PLEGABLE DE ALUMINIO",
              "BEBEDERO DE MESA CULLIGAN", "VENTILADOR DE PIE MESA Y PARED"):
        assert d(t, None) != "muebles", t
    assert d("PANEL MOVELMAX FLASH NEGRO P/TV 42", None) == "muebles"
    assert d("MUEBLE P/HORNO Y MICROONDAS YIREH", None) == "muebles"


def test_universo():
    o = universo.parsear_producto((FX / "universo_producto.html").read_text(encoding="utf-8"), "universo", "u")
    assert (o.sku_tienda, o.marca, o.categoria_tienda) == ("300277", "SAMSUNG", "CELULARES")
    assert o.precio_contado == 1_032_000
    assert o.precio_lista == 1_334_000
    assert [(p.n_cuotas, p.monto_cuota) for p in o.planes] == [(6, 231_000), (10, 146_000), (12, 129_000), (15, 108_000), (18, 99_000)]
    assert o.en_stock is True
    assert universo._slug("https://universo.com.py/tecnologia/celulares") == ""
    assert universo._slug("https://universo.com.py/tecnologia/celulares/celular-samsung-a07-300277") == "celular-samsung-a07-300277"


def test_matching_superspuma_entre_tiendas():
    # Títulos reales del 03/12/2026: "Super Spuma" o "SUPERSPUMA", medidas con coma y colores abreviados
    gs = agrupar([
        _o("alex", "SOMIER SUPERSPUMA HARMONY 140X190 B+C+C BEI. + 2ALM.", 2_150_000),
        _o("bigcenter", "SOMIER HARMONY 1,40 x 1,90 SUPERSPUMA BASE + COLCHON + CABECERA", 2_100_000),
        _o("electrojet", "Sommier Super Spuma  Harmony 1,40 x 1,90 Completo Beige", 2_200_000),
        _o("tupi", "CAMA SOMMIER SUPERSPUMA 140X190 HARMONY BEIGE RESORTES BONELL + CABECERA", 2_250_000),
        _o("alex", "SOMIER SUPERSPUMA HARMONY 160X200 B+C+C GR + 2ALM.", 2_301_000),
    ])
    assert sorted(len(g.ofertas) for g in gs) == [1, 4]


def test_base_mas_colchon_es_el_juego_no_la_base_sola():
    a = atributos("BASE MAS COLCHON HARMONY 1,40 x 1.90 100KG SUPERSPUMA")
    assert (a.marca, a.medida) == ("superspuma", "140x190")


def test_nissei_salta_ficha_madre_y_agrega_versiones_faltantes():
    from chetek.collectors import magento_graphql as mg

    def item(sku, nombre, precio, tipo="SimpleProduct", **kw):
        return {"__typename": tipo, "sku": sku, "name": nombre, "url_key": f"u{sku}", "stock_status": "OUT_OF_STOCK",
                "price_range": {"minimum_price": {"regular_price": {"value": precio}, "final_price": {"value": precio}}}, **kw}

    v64, v128 = item("2", "Xiaomi Poco C71 Dual 64 GB - Negro", 900_000), item("3", "Xiaomi Poco C71 Dual 128 GB - Azul", 1_100_000)
    madre = item("1", "Xiaomi Poco C71 Dual", 900_000, "ConfigurableProduct", variants=[{"product": v64}, {"product": v128}])

    class Cli:
        def post_json(self, url, body):
            return {"data": {"products": {"page_info": {"total_pages": 1}, "items": [madre, v64]}}}

    ofertas = list(mg.recolectar(Cli(), "nissei", "https://nissei.com/py", ["celulares"]))
    assert [o.titulo for o in ofertas] == ["Xiaomi Poco C71 Dual 64 GB - Negro", "Xiaomi Poco C71 Dual 128 GB - Azul"]
    assert ofertas[1].precio_contado == 1_100_000


def test_memoria_sin_gb_al_final():
    for titulo, alm, ram in [("CELULAR HONOR X5B 4/128", 128, 4), ("CELULAR XIAOMI REDMI NOTE 14 PRO 8/256", 256, 8),
                             ("Celular Iphone 15 6GB/128/5G A3090 - Black", 128, 6),
                             ("CELULAR OUKITEL G6 ORANGE 4+128 WITH NFC", 128, 4)]:
        a = atributos(titulo)
        assert (a.almacenamiento_gb, a.ram_gb) == (alm, ram), titulo
    assert atributos("Samsung Galaxy A16 SM-A165M/DS Dual").almacenamiento_gb is None


def test_hidrolavadoras_no_son_lavarropas():
    from chetek.normalize import detectar_categoria
    for t in ["HIDROLAVADORA WASKO LAVOR 2200W", "Hidrolavadora Electrolux UWS2250 1800 W", "WAP LAVADORA MAXI 1800 3HP",
              "HIDROLAVADORA DAEWOO 3 EN 1 ASPIRADORA+SOPLADORA HDAV100A", "HIDROL WASKO MAXI 1400W 330L/H 70BAR"]:
        assert detectar_categoria(t, None) == "otros", t
    for t in ["LAVADORA HISENSE WF1I6041BW INVERTER CARGA FRONTAL 6 KG BLANCO", "Lavadora LG Carga Superior WT9MVTB 9Kg Negro"]:
        assert detectar_categoria(t, None) == "lavarropas", t


def test_pits():
    import json
    from chetek.collectors import pits
    d = json.loads((FX / "pits_grilla.json").read_text(encoding="utf-8"))
    os_ = [pits.producto_a_oferta(p, "pits", "https://www.pits.com.py") for p in d["productos"]]
    assert all(os_) and d["total"] > len(os_)
    o = os_[0]
    assert o.url.startswith("https://www.pits.com.py/producto/") and o.imagen.startswith("https://www.pits.com.py/")
    assert o.planes and o.planes[-1].n_cuotas == 16 and o.planes[-1].tipo == "propia"
    assert o.en_stock is True  # "pedido" (entrega en 7 días) se puede comprar
    assert pits.producto_a_oferta({"slug": "x", "precioFinal": 0}, "pits", "b") is None
    agotado = pits.producto_a_oferta({"slug": "x", "precioFinal": 100, "disponible": False, "estado": "agotado"}, "pits", "b")
    assert agotado.en_stock is False


def test_visuar():
    from chetek.collectors import prestashop
    from chetek.report import bancos_cuota_minima
    arts = prestashop.articulos((FX / "visuar_listado.html").read_text(encoding="utf-8"))
    assert len(arts) == 4
    o = prestashop.articulo_a_oferta(arts[0], "visuar", "celulares")
    assert (o.titulo, o.marca, o.precio_contado, o.precio_lista) == ("Celular Samsung Galaxy S25 12+512GB", "Samsung", 5_899_000, 7_831_325)
    assert [(p.n_cuotas, p.monto_cuota, p.tipo) for p in o.planes] == [(18, 327_722, "tarjeta")]
    assert bancos_cuota_minima(o) == "Continental" and o.en_stock is True
    assert o.url.startswith("https://visuar.com.py/") and o.imagen.endswith(".jpg")
    assert "fuera de stock" in prestashop._texto(arts[3]).lower() and prestashop.articulo_a_oferta(arts[3], "visuar") is None
    for malo in ("iPhone 15 SWAP", "Combo Galaxy S25 + Watch"):  # reacondicionados y combos no se comparan
        assert prestashop.articulo_a_oferta(arts[0].replace("Celular Samsung Galaxy S25 12+512GB", malo), "visuar") is None


def test_shoppingchina():
    from chetek.collectors import shoppingchina
    ts = shoppingchina.tarjetas((FX / "shoppingchina_listado.html").read_text(encoding="utf-8"))
    assert len(ts) == 3
    o = shoppingchina.tarjeta_a_oferta(ts[0], "shoppingchina", "https://shoppingchina.com.py", "aires")
    assert (o.sku_tienda, o.precio_contado, o.precio_lista) == ("897648", 1_959_000, 2_057_000)
    assert o.titulo == "AIRE ACONDICIONADO TCL TAC-12CHSA 12000BTU BLANCO 220V"
    assert o.en_stock is True and o.planes == []


def test_centralshop():
    from chetek.collectors import centralshop
    url = "https://www.centralshop.com.py/products/43695-celular-xiaomi"
    o = centralshop.parsear_producto((FX / "centralshop_producto.html").read_text(encoding="utf-8"), "centralshop", url, "celulares")
    assert (o.sku_tienda, o.precio_contado, o.precio_lista, o.ean) == ("43695", 2_040_000, 2_652_000, "6932554469757")
    assert [(p.n_cuotas, p.monto_cuota) for p in o.planes] == [
        (3, 730_000), (6, 415_000), (9, 315_000), (12, 255_000), (15, 230_000), (18, 210_000)]
    assert o.cuota_minima.tipo == "propia" and o.en_stock is True and o.imagen.startswith("https://")
    assert centralshop.parsear_producto("<html></html>", "centralshop", url) is None


def test_hogarfeliz():
    from chetek.collectors import hogarfeliz
    ts = hogarfeliz.tarjetas((FX / "hogarfeliz_listado.html").read_text(encoding="utf-8"))
    os_ = [hogarfeliz.tarjeta_a_oferta(t, "hogarfeliz", "https://www.hogarfeliz.com.py", "aires") for t in ts]
    assert len(os_) == 3 and all(os_)
    o = os_[0]
    assert (o.sku_tienda, o.precio_contado, o.precio_lista) == ("241590", 11_964_000, None)
    assert len(o.planes) == 17 and (o.cuota_minima.n_cuotas, o.cuota_minima.monto_cuota) == (18, 1_024_000)  # sin "1 x"
    assert o.url == "https://www.hogarfeliz.com.py/aa-split-goodweather-60000-btu-f-c-r410-p-t-p201"
    assert os_[2].precio_lista > os_[2].precio_contado  # en oferta: el precio web es el contado


def test_muebles_con_numeros_distintos_no_se_juntan():
    def juntos(a, b):
        return len(agrupar([Oferta("bristol", "1", a, "u", 1), Oferta("hogarfeliz", "2", b, "u", 2)])) == 1
    assert not juntos("Ropero Notável NT5020 3 Puertas Freijó Trend Off White", "ROPERO 4 PUERTAS NT5005 NOTAVEL FREIJO TREND/OFF WHITE")
    assert not juntos("SILLA GAMER LEVEL PANTHER LVS-165 ROSA", "SILLA GAMER PANTHER LEVEL NEGRA LVS-164")
    assert juntos("Comoda 4 Cajones 1 Puerta Aconchego Henn Blanco | Jequitiba Hp",
                  "COMODA 1 PUERTA 4 CAJONES ACONCHEGO I724 HENN BLANCO/JEQUITIBA")


def test_nissei_lee_auriculares_gamer_robots_y_alexa():
    """25/12/2026: Nissei los pasó a categorías que no se leían y desaparecieron estando a la venta."""
    from chetek.collectors import magento_graphql as mg

    pedidas = {}

    class Cli:
        def post_json(self, url, body):
            cat = body["variables"]["cat"]
            pedidas[tuple(cat)] = True
            return {"data": {"products": {"page_info": {"total_pages": 1}, "items": []}}}

    list(mg.recolectar(Cli(), "nissei", "https://nissei.com/py", ["audio", "pequenos"]))
    audio, pequenos = pedidas
    assert {"247", "1552"} <= set(audio) and "606" in pequenos


def test_nissei_categorias_nuevas_no_cuelan_otras_cosas():
    for titulo, tienda, esperada in [
        ("Auricular Gamer Redragon Zeus 2 H510", "audio", "audio"),
        ("Speaker Amazon Echo Dot Max Alexa Smart Bluetooth - Graphite", "audio", "audio"),
        ("Aspirador Xiaomi Robot Vacuum 6 BHR08ZTEU 220v - Blanco", "pequenos", "pequenos"),
        ("Cubierta de Cepillo Xiaomi D106 para Robot Vacuum S20", "pequenos", "accesorios"),
        ("Robot Limpia Vidrios Xion XI-WROBOT10 220v - Blanco", "pequenos", "otros"),
        ("Panel de Control Sonoff NSPanel - Negro", "audio", "otros"),
        ("Panel de Control Sonoff NSPanel Pro", "audio", "otros"),
    ]:
        assert atributos(titulo, None, tienda).categoria == esperada, titulo


def test_electrostock():
    from chetek.collectors import electrostock as es
    url = "https://electrostock.com.py/producto/9263d7b3-televisor-smart-lg-43-43ur7800psb-led-uhd"
    ficha = (FX / "electrostock_producto.html").read_text(encoding="utf-8")
    o = es.parsear_producto(ficha, "electrostock", url, es.categoria(url))
    # el contado es el de la caja "CONTADO"; el tachado es el anterior
    assert (o.sku_tienda, o.precio_contado, o.precio_lista, o.categoria_tienda) == ("12323", 2_000_000, 2_379_294, "televisores")
    assert [p.n_cuotas for p in o.planes][:2] == [2, 3] and o.plan(2).monto_cuota == 1_321_850
    assert o.imagen.startswith("https://electrostock.com.py/assets/")
    assert es.parsear_producto("<html></html>", "electrostock", url) is None
    # a pedido: trae precio pero no botón de compra; el de los recomendados de abajo no cuenta
    ficha = (FX / "electrostock_a_pedido.html").read_text(encoding="utf-8")
    o = es.parsear_producto(ficha, "electrostock", url.replace("televisor", "sofa"), "muebles")
    assert (o.precio_contado, o.aviso, o.planes) == (3_067_155, "pedido", [])
    assert es.parsear_producto(ficha.replace("3.067.155", ""), "electrostock", url, "muebles") is None


def test_electrostock_solo_abre_nuestras_categorias_del_sitemap():
    from chetek.collectors import electrostock as es
    base = "https://electrostock.com.py"
    nombres = ["apple-iphone-16-128gb-black", "juego-completo-sommier-parana-spring-160x200", "taladro-bosch-gsb13re-750w",
               "secador-gama-diamond", "juego-de-ollas-7-pzas"]
    urls = [f"{base}/producto/0a1b2c3d-{n}" for n in nombres] + [base + "/nosotros"]
    assert [es.categoria(u) for u in urls] == ["celulares", "sommiers", None, None, None, None]

    class Falso:
        pedidos = []
        def get(self, url):
            self.pedidos.append(url)
            return "".join(f"<loc>{u}</loc>" for u in urls) if url.endswith("sitemap.xml") else ""

    c = Falso()
    assert list(es.recolectar(c, "electrostock", base, ["celulares"])) == []
    assert c.pedidos == [base + "/sitemap.xml", urls[0]]  # nunca /ajax_..., que robots.txt no permite


def test_tecnostore():
    import json
    from chetek.collectors import woocommerce
    datos = json.loads((FX / "tecnostore_productos.json").read_text(encoding="utf-8"))

    class Falso:
        def get_json(self, url):
            return datos.get(re.search(r"category=(\d+)", url).group(1), [])

    os_ = {o.titulo: o for o in woocommerce.recolectar(Falso(), "tecnostore", "https://tecnostore.com.py/v2", ["celulares", "audio"])}
    # sin seminuevos, borrados ni microfonos; el soundbar que la tienda puso entre los celulares sale como audio
    assert set(os_) == {"SAMSUNG A17 4/128GB NEGRO SM-A175F", "IPHONE 17 256GB NEGRO", "PARLANTE JBL XTREME 5 AZUL",
                        "AURICULAR JBL TUNE 730BT BLANCO", "SOUNDBAR XIAOMI PRO 2.0 MDZ-40"}
    a17 = os_["SAMSUNG A17 4/128GB NEGRO SM-A175F"]
    assert (a17.precio_contado, a17.en_stock, a17.planes, a17.categoria_tienda) == (1_265_000, True, [], "celulares")
    assert os_["SOUNDBAR XIAOMI PRO 2.0 MDZ-40"].categoria_tienda == "audio"


def test_colores_que_no_son_otro_modelo():
    def juntos(a, b):
        return len(agrupar([Oferta("nissei", "1", a, "u", 1, categoria_tienda="celulares"),
                            Oferta("tecnostore", "2", b, "u", 2, categoria_tienda="celulares")])) == 1
    assert juntos("Samsung Galaxy S26 5G Dual 256 GB - Azul Cielo", "SAMSUNG S26 5G 12/256GB NEGRO")
    assert juntos("Apple iPhone 18 Pro eSIM 256GB", "IPHONE 18 PRO 256GB BURGUNDY ESIM")
    assert not juntos("Apple iPhone 18 Pro eSIM 256GB", "IPHONE 18 PRO MAX 256GB AZUL GLACIAR ESIM")


class _Paginas:
    """Cliente falso: devuelve siempre el mismo listado y anota lo pedido."""
    def __init__(self, texto):
        self.texto, self.pedidos = texto, []

    def get(self, url):
        self.pedidos.append(url)
        return self.texto

    def get_json(self, url):
        import json
        return json.loads(self.get(url))


def test_matalon():
    from chetek.collectors import matalon
    c = _Paginas((FX / "matalon_heladeras.html").read_text(encoding="utf-8"))
    o, = matalon.recolectar(c, "matalon", "https://www.matalon.com.py", ["heladeras"])  # sin las de los carruseles
    assert (o.titulo, o.precio_contado, o.precio_lista) == ("Heladera Whirlpool WRM25AKDUW 260L Frio Seco Inverter Silver", 2_689_000, 3_164_000)
    assert o.plan(16).monto_cuota == 286_000 and o.planes[0].tipo == "propia" and o.categoria_tienda == "heladeras"
    assert not [u for u in c.pedidos if re.search(r"order=|[?&]q=", u)]  # robots.txt no permite ordenar ni filtrar


def test_essenziale():
    from chetek.collectors import essenziale
    c = _Paginas((FX / "essenziale_heladeras.html").read_text(encoding="utf-8"))
    o, = essenziale.recolectar(c, "essenziale", "https://www.essenziale.com.py", ["heladeras"])
    assert (o.marca, o.precio_contado, o.plan(18).monto_cuota) == ("TOKYO", 1_772_000, 182_000)
    assert o.url == "https://www.essenziale.com.py/producto/tokyo-heladera-tokyo-280-inox-1puerta-frio-humedo-c-disp"


def test_unicentro_solo_lo_disponible():
    from chetek.collectors import vtex
    c = _Paginas((FX / "unicentro_heladeras.json").read_text(encoding="utf-8"))
    o, = vtex.recolectar(c, "unicentro", "https://www.unicentro.com.py", ["heladeras"])
    assert (o.titulo, o.precio_contado, o.planes) == ("Heladera Midea 400l 2p Frio Seco C/ Dispenser Inox", 4_129_000, [])


def test_xmarket():
    from chetek.collectors import shopify
    c = _Paginas((FX / "xmarket_celulares.json").read_text(encoding="utf-8"))
    os_ = {o.titulo: o.precio_contado for o in shopify.recolectar(c, "xmarket", "https://xmarket.com.py", ["celulares"])}
    # sin usados ("Swap") ni el que junta dos memorias; de los colores, el más barato
    assert os_ == {"Celular Hotwav X100 SE 4/64GB": 718_000, "Celular Samsung Galaxy A17 4/128GB": 1_301_000, "Celular iPhone 16 128GB": 5_662_000}
    assert shopify.titulo_shopify("Samsung A17 4/128GB SM-A175F/DS Negro", "celulares-samsung") == "Celular Samsung A17 4/128GB Negro"
    assert shopify.titulo_shopify('Celular iPhone 18 Pro 256GB A3472 - eSIM (Black)', "celulares") == "Celular iPhone 18 Pro 256GB - eSIM"
    assert shopify.titulo_shopify('Parlante JBL Go 4 4.2" (Red)', "parlantes") == 'Parlante JBL Go 4 4.2" (Red)'


def test_piramide_lee_el_catalogo_y_clasifica_por_el_nombre():
    import json
    from chetek.collectors import woocommerce
    def p(i, n):
        return {"id": i, "name": n, "permalink": f"u{i}", "is_in_stock": True, "prices": {"price": "2290000", "currency_minor_unit": 0}}
    c = _Paginas(json.dumps([p(1, "HELADERA MIDEA 300L 2P BLANCO FRIO SECO"), p(2, "JUEGO DE OLLAS SELETTA 7 PIEZAS")]))
    o, = woocommerce.recolectar(c, "piramide", "https://piramide.com.py", ["heladeras"])
    assert (o.sku_tienda, o.precio_contado) == ("1", 2_290_000)


def test_tokyo_magna_300_y_360_no_se_juntan():
    from chetek.referencias import modelo_oficial
    a = modelo_oficial("HELADERA TOKYO MAGNA HETOKMAGNA300 205L 2P BL F/H", "tokyo", "heladeras")
    b = modelo_oficial("Heladera 2 Puertas Tokyo Magna 360L HETOKMAGNA360 Frio Humedo Blanca", "tokyo", "heladeras")
    assert a and b and a != b


def test_evaporador_suelto_no_es_un_aire():
    from chetek.normalize import detectar_categoria
    assert detectar_categoria("Evaporador + Panel Tokyo Split Cassette Slim Round Flow 24.000 BTU - Blanco", "aires") == "accesorios"
    assert detectar_categoria("Aire Acondicionado Split Cassette Tokyo 24000 BTU Slim Round Flow", "aires") == "aires"


def test_tiendas_chicas_leen_nombre_contado_y_cuotas():
    from chetek.collectors import chicas as c
    r = lambda n: (FX / n).read_text(encoding="utf-8")
    o = c.sada_ficha(r("sada_ficha.html"), "sada", "https://sada.com.py/producto/?id=1161")
    assert (o.sku_tienda, o.precio_contado, o.en_stock) == ("1161", 220_000, True) and o.titulo.startswith("ADAPTADOR APPLE")
    casos = [(c.lemirson_ofertas, "lemirson.html"), (c.acuotitas_ofertas, "acuotitas.html"), (c.mercadodigital_ofertas, "mercadodigital.html"),
             (c.zulia_ofertas, "zulia.html"), (c.sanrafael_ofertas, "sanrafael.html")]
    leidas = {n: f(r(n), "x", "https://tienda") for f, n in casos}
    for n, ofertas in leidas.items():
        assert len(ofertas) == 2, n
        assert all(o.titulo and o.url.startswith("https://") and o.imagen.startswith("https://") and o.precio_contado > 10_000 for o in ofertas), n
    jam = next(o for o in leidas["acuotitas.html"] if "JAMS-290B" in o.titulo)
    assert jam.precio_contado == 2_025_000 and [(p.n_cuotas, p.monto_cuota, p.tipo) for p in jam.planes] == [(12, 269_000, "propia")]
    assert all(p.tipo == "tarjeta" for o in leidas["mercadodigital.html"] for p in o.planes)


def test_tiendas_chicas_paran_en_la_ultima_pagina_y_no_repiten():
    from chetek.collectors import chicas as c
    html = (FX / "sanrafael.html").read_text(encoding="utf-8")
    pedidas = []

    class Falso:
        def get(self, url):
            pedidas.append(url)
            return html  # pasada la última página, repite la misma
    ofertas = list(c.recolectar(Falso(), "sanrafael", "https://x", __import__("chetek.collectors.base", fromlist=["TODAS"]).TODAS))
    assert len(pedidas) == 2 and len({o.sku_tienda for o in ofertas}) == len(ofertas) > 0


def test_tecno_boutique_no_trae_insumos_ni_iphone_usados():
    from chetek.collectors.woocommerce import titulo_catalogo
    t = lambda n, tienda="tecnoboutique": titulo_catalogo({"name": n}, tienda)
    assert t("iPhone 13 128GB Americano Libre – Pantalla 5G") is None
    assert t("Alicate YAXUN YX-109 para Cortar Blindajes de Placas de Celulares") is None
    assert t("Samsung Galaxy A06 64GB 4GB RAM – Smartphone Android") == "Celular Samsung Galaxy A06 64GB 4GB RAM"
    assert t("Samsung Galaxy Watch 8 44MM") == "Samsung Galaxy Watch 8 44MM"
    assert t("Apple iPhone 17 256GB – Black", "grandshop") == "Celular Apple iPhone 17 256GB"


def test_claro_lee_el_listado_y_la_memoria_de_la_ficha():
    from chetek.collectors import claro
    prods = claro.listado((FX / "claro_celulares.html").read_text(encoding="utf-8"))
    assert [(p["name"], round(float(p["price"]))) for p in prods] == [("Samsung A18", 2_250_000), ("Motorola G47", 2_376_000)]
    assert all(p["ruta"].startswith("/pdp/") and p["imagen"].startswith("https://") for p in prods)
    assert claro.memoria("<p>Memoria</p> : <b>128 GB</b> <i>128 GB</i> Código: 7") == "128GB"
    assert claro.precios_contradictorios('"offer_price":{"amount":525599.8,"c":1},"offer_price":{"amount":1331999.9}')
    assert not claro.precios_contradictorios('"offer_price":{"amount":1188000}')
    assert claro.memoria("Memoria : 128 GB 256 GB Código: 7") is None


def test_personal_limpia_el_nombre_y_no_trae_planes_ni_pruebas():
    from chetek.collectors import vtex
    def p(i, n, cat="/Equipos/"):
        return {"productId": i, "productName": n, "categories": [cat], "link": "u",
                "items": [{"sellers": [{"commertialOffer": {"IsAvailable": True, "Price": 1000000}}]}]}
    lote = [p(1, "Samsung Galaxy Zflip 8 Gris - 256GB"), p(2, "PRUEBA (NO COMPRAR) EQ"), p(3, "Honor x7d Negro - 256GB + Plan de 70GB"),
            p(4, "Samsung Galaxy S26 Negro- 256GB")]

    class Falso:
        def get_json(self, url):
            return lote if "C:/1/" in url else []
    os_ = list(vtex.recolectar(Falso(), "personal", "https://x", ["celulares"]))
    assert all(o.aviso == "bloqueado" for o in os_)
    assert [o.titulo for o in os_] == ["Celular Samsung Galaxy Z Flip 8 256GB", "Celular Samsung Galaxy S26 256GB"]


def test_tienda_cargada_a_mano_se_retira_sola():
    from datetime import date
    from chetek.collectors import a_mano
    # copia del martes 29/12: sigue el viernes 1/1 (el martes 5/1 cumple 7 días) y ese martes ya no entra
    assert a_mano.vigente("2026-12-29", date(2026, 12, 29)) and a_mano.vigente("2026-12-29", date(2027, 1, 1))
    assert not a_mano.vigente("2026-12-29", date(2027, 1, 5))
    assert a_mano.fecha("tigo") and a_mano.fecha("bristol") is None
    assert all("GB" in p["titulo"] and p["cuotas"] for p in a_mano.cargar("tigo")["productos"])


def test_tienda_a_mano_sin_contado_no_inventa_uno(tmp_path, monkeypatch):
    import csv
    from chetek.collectors import a_mano
    from chetek.match import Grupo
    from chetek.report import escribir_csv, exclusivas
    monkeypatch.setattr(a_mano, "vigente", lambda f: True)
    os_ = {o.sku_tienda: o for o in a_mano.recolectar(None, "tigo", "https://x", ["celulares"])}
    assert os_["redmi-17"].aviso == "sincontado" and os_["honor-x5c-plus-256"].aviso is None
    g = Grupo("g", "celulares", "X", [os_["moto-g17-256"]])
    escribir_csv([g], tmp_path / "c.csv")
    f = next(csv.DictReader(open(tmp_path / "c.csv", encoding="utf-8")))
    assert (f["contado"], f["recargo_pct"], f["plan_cuota_mas_baja"]) == ("", "", "24 x Gs. 80.000")  # nunca un contado inventado
    assert exclusivas([g]) == []


def test_el_mueble_para_la_tele_no_es_una_tele():
    from chetek.normalize import _pulgadas, detectar_categoria, limpiar
    for t in ("BANCADA LIS PARA TV DE 65", "HOME DENVER FLEX P/ TV HASTA 60", "MOVELMAX PANEL DE TV BENTO FREIJ/OFF WH", "Home para TV Linea Brasil Ravena Canela/Off White Mate"):
        assert detectar_categoria(t, None) == "muebles", t
    for t, n in (('TV TCL 115" SMART QD MINI LED 4K UHD GOOGLE TV 115C7K', 115), ("TV HISENSE 110 110UX", 110), ("TV Smart Panel LED 43 pulgadas", 43)):
        assert detectar_categoria(t, None) == "televisores" and _pulgadas(limpiar(t)) == n, t


def test_tiendas_de_enero_leen_las_cuotas_de_la_ficha():
    from chetek.collectors.fichas import planes_de_ficha
    esperado = {"misionera": (1, 12, 122_667), "hometienda": (7, 12, 265_000), "jk": (4, 12, 478_000),
                "ibitec": (4, 12, 122_000), "rincon": (1, 8, 775_000), "fullhogar": (11, 12, 100_583), "sauce": (9, 12, 481_000),
                "casadaniela": (2, 12, 175_000), "tioiphonero": (3, 12, 721_000)}
    for t, (cantidad, n, monto) in esperado.items():
        planes = planes_de_ficha((FX / f"ficha_{t}.html").read_text(encoding="utf-8"), t, 100_000)
        assert len(planes) == cantidad and {p.tipo for p in planes} == {"propia"}, t
        assert next(p.monto_cuota for p in planes if p.n_cuotas == n) == monto, t
    # un total menor que el contado es un error de la tienda: no se muestra
    assert planes_de_ficha((FX / "ficha_casadaniela.html").read_text(encoding="utf-8"), "casadaniela", 10_000_000) == []


def test_ficha_con_datos_para_buscadores():
    from chetek.collectors.fichas import ficha
    h = (FX / "ficha_hometienda.html").read_text(encoding="utf-8")
    o = ficha(h, "hometienda", "https://www.hometienda.com.py/producto/heladera-mabe")
    assert (o.sku_tienda, o.titulo, o.marca, o.precio_contado, o.en_stock) == (
        "heladera-mabe", "HELADERA MABE 300 LTS RMC215 FRIO/HUMEDO 2 PUERTAS", "MABE", 2_235_000, True)
    assert o.imagen.startswith("https://")
    assert ficha(h.replace('"PYG"', '"USD"'), "hometienda", "https://x/a") is None  # solo guaraníes
    assert ficha(h.replace("HELADERA MABE", "iPhone 15 SWAP"), "hometienda", "https://x/a") is None  # usado
    assert ficha(h.replace("InStock", "OutOfStock"), "hometienda", "https://x/a").en_stock is False


def test_fichas_lee_solo_productos_de_lo_que_comparamos():
    from chetek.collectors import fichas
    h = (FX / "ficha_hometienda.html").read_text(encoding="utf-8")
    base, pedidas = "https://www.hometienda.com.py", []

    class Falso:
        def get(self, url):
            pedidas.append(url)
            if url.endswith(".xml"):
                return "".join(f"<loc>{base}/producto/{s}</loc>" for s in ("heladera-línea-roja", "termo-stanley")) + f"<loc>{base}/blog/batidora</loc>"
            return h
    o, = fichas.recolectar(Falso(), "hometienda", base, ["heladeras"])
    assert pedidas[1:] == [f"{base}/producto/heladera-l%C3%ADnea-roja"]  # la tilde, codificada
    assert o.sku_tienda == "heladera-línea-roja" and o.categoria_tienda == "heladeras" and len(o.planes) == 7


def test_sauce_e_innovagame_leen_el_listado():
    from chetek.collectors import prestashop as p
    leer = lambda t: [p.tarjeta_a_oferta(a, t) for a in p.articulos((FX / f"{t}.html").read_text(encoding="utf-8"))]
    s, i = leer("sauce"), leer("innovagame")
    assert (s[0].sku_tienda, s[0].precio_contado, s[0].precio_lista, s[0].en_stock) == ("6933", 6_068_592, 7_585_740, True)
    assert (i[0].titulo, i[0].precio_contado) == ("AIRE ACONDICIONADO SPLIT 12000BTU VIVION", 1_720_000)
    assert all(o.url.startswith("https://") and o.imagen.startswith("https://") for o in s + i)


def test_tio_iphonero_no_trae_usados_ni_electromuebles_combos():
    from chetek.collectors import woocommerce as w
    p = lambda n: {"id": n, "name": n, "permalink": "https://x/" + n, "is_in_stock": True, "images": [], "prices": {"price": "6390000", "regular_price": "6390000", "currency_code": "PYG", "currency_minor_unit": 0}}

    class Falso:
        def get_json(self, url, **_):
            return [p(n) for n in ("iPhone 17 256GB – Nuevo", "iPhone 16 Pro 512GB – Seminuevo", "iPhone 15 128GB – Outlet Grado A")] if url.endswith("&page=1") else []
    assert [o.titulo for o in w.recolectar_catalogo(Falso(), "tioiphonero", "https://x", ["celulares"])] == ["Celular iPhone 17 256GB"]
    assert w.titulo_catalogo({"name": "COMBO TV 50 + RACK"}, "electromuebles") is None


def test_base_para_colchon_no_es_el_sommier_completo():
    from chetek.normalize import atributos
    m = lambda t: atributos(t, None, "sommiers").medida
    assert m("BASE PARA COLCHON 140X190 CM CONVENCIONAL NEGRO PARANA") == "140x190-solo-base"
    assert m("Base más colchón Parana 140x190") == "140x190"


def test_fotos_de_depositos_compartidos_solo_de_la_tienda():
    js = (FX.parent.parent / "web" / "functions" / "foto.js").read_text(encoding="utf-8")
    assert '"f000.backblazeb2.com": "/file/lhc-bucket/"' in js and "u.pathname.startsWith(CARPETAS[u.hostname])" in js


def test_accesorios_que_nombran_otro_producto():
    from chetek.normalize import detectar_categoria as d
    for t in ("Lámina Spigen EZ Fit para iPhone 18 Pro Max", "Control HORI Split Pad Compact para Nintendo Switch", "Porta TV Caballito",
              "KIT DE APILAMIENTO TORRE DE LAVADO TOKYO", "Maleta Scooter Eléctrica Airwheel", "Colchon inflable Pillow Rest 2 plazas INTEX"):
        assert d(t, None) == "accesorios", t
    for t in ("Celular Apple Magic Mouse USB-C", "Celular Xiaomi TV Stick 4K", "Baby call Motorola VM481", "Micrófono inalámbrico Hollyland para iPhone"):
        assert d(t, None) == "accesorios", t
    assert d("Aire Acondicionado Split 12000 BTU c/ control", None) == "aires"
    from chetek.collectors.fichas import titulo_ficha
    assert titulo_ficha("Celular Samsung Galaxy S26 12GB/256GB 5G Violet", "americashop").endswith("12GB/256GB")


def test_precio_imposible_no_entra():
    from chetek.__main__ import precio_creible
    from chetek.models import Oferta
    assert not precio_creible(Oferta("x", "1", "LAVARROPAS JAM 6KG GRACE F-056B", "u", 15_342))
    assert not precio_creible(Oferta("x", "1", "Antena digital para TV", "u", 55_000, categoria_tienda="televisores"))
    assert not precio_creible(Oferta("x", "1", "Auricular Shokz OpenDots 2 Bluetooth", "u", 1_461_506_000))
    assert precio_creible(Oferta("x", "1", "LAVARROPAS WANKE SUPER LIS 6 KG", "u", 548_000))


def test_creditop_lee_el_listado_y_sigue_las_paginas():
    from chetek.collectors import creditop
    h = (FX / "creditop.html").read_text(encoding="utf-8")
    base, pedidas = "https://creditop.com.py", []

    class Falso:
        def get(self, url):
            pedidas.append(url)
            return h if url == base + "/" else ('<a href="https://creditop.com.py/productos/buscar/?iddivision=8&offset=12">' if "offset" not in url else h)
    o, = creditop.recolectar(Falso(), "creditop", base, ["celulares"])  # el "SWAP" es usado: no va
    assert pedidas == [base + "/"] + [f"{base}/productos/buscar?iddivision=8{x}" for x in ("", "&offset=12", "&offset=24")][:len(pedidas) - 1]
    assert len(pedidas) >= 3 and not any("iddivision=5" in u for u in pedidas)  # bicicletas, afuera
    assert o.titulo == "CELULAR APPLE IPHONE 17 256GB BLANCO" and o.precio_contado > 1_000_000
    assert o.en_stock is None and o.planes == [] and o.imagen.startswith("https://creditop.com.py/images/")


def test_ollas_y_cubiertos_no_son_muebles():
    from chetek.normalize import detectar_categoria
    assert detectar_categoria("JGO. ASADO TRAMONTINA 12 PZAS. 21199/703", None) != "muebles"
    assert detectar_categoria("JGO OLLAS TRAMONTINA PARIS 5PZ T285991", None) != "muebles"
    assert detectar_categoria("JGO. COMEDOR HENN 6 SILLAS", None) == "muebles"


def test_tupi_suma_con_el_buscador_lo_que_no_esta_en_la_seccion():
    from chetek.collectors import tupi
    html = (FX / "tupi_listado.html").read_text(encoding="utf-8")
    heladera = html.replace("232041", "148682").replace("CELULAR APPLE IPHONE 13 PRO 128GB 5G GRAFITO CPO REACONDICIONADO LL/A2483", "HELADERA FRIGOBAR JAM 76L DF1-09N")
    pedidas = []

    class Falso:
        def get_json(self, url):
            pedidas.append(url)
            if "tipo=categoria" in url:
                return {"hay_mas": False, "response": ""}
            return {"hay_mas": True, "response": heladera if "page=2" not in url else html,  # en la 2 ya no hay heladeras: corta
                    "next_data_url": url.split("&page")[0] + f"&page={2 if 'page' not in url else 3}"}
    os_ = list(tupi.recolectar_sitio(Falso(), "tupi", "https://www.tupi.com.py", ["heladeras"]))
    assert [(o.sku_tienda, o.categoria_tienda) for o in os_] == [("148682", "heladeras")]
    assert len(pedidas) == 3 and "tipo=busqueda&query=heladera" in pedidas[1]
