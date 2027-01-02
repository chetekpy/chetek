"""Configuración de tiendas: qué recolector usa cada una y su URL base."""
from .collectors import bigcenter, centralshop, chacomer, a_mano, chicas, claro, creditop, electrojet, electromax, electrostock, essenziale, fenicio, fichas, hogarfeliz, magento_graphql, matalon, megaelectronicos, pits, porta, prestashop, rubendario, shoppingchina, shopify, tupi, universo, vtex, woocommerce

TIENDAS = {
    "bristol": {"nombre": "Bristol", "base": "https://www.bristol.com.py", "recolector": fenicio.recolectar},
    "gonzalito": {"nombre": "Tienda Gonzalito", "base": "https://www.tiendagonzalito.com.py", "recolector": fenicio.recolectar},
    "alex": {"nombre": "Alex", "base": "https://www.alex.com.py", "recolector": porta.recolectar},
    "electroban": {"nombre": "Electroban", "base": "https://www.electroban.com.py", "recolector": porta.recolectar},
    "gonzalezgimenez": {"nombre": "González Giménez", "base": "https://www.gonzalezgimenez.com.py", "recolector": porta.recolectar},
    "olier": {"nombre": "Olier", "base": "https://www.olier.com.py", "recolector": porta.recolectar_api},
    "suenolar": {"nombre": "Sueñolar", "base": "https://www.suenolar.com.py", "recolector": porta.recolectar_api},
    "koala": {"nombre": "Koala", "base": "https://www.koala.com.py", "recolector": porta.recolectar_api},
    "nissei": {"nombre": "Nissei", "base": "https://nissei.com/py", "recolector": magento_graphql.recolectar},
    "inverfin": {"nombre": "Inverfin", "base": "https://inverfin.com.py", "recolector": shopify.recolectar},
    "chacomer": {"nombre": "Chacomer", "base": "https://www.chacomer.com.py", "recolector": chacomer.recolectar},
    "electrojet": {"nombre": "Electrojet", "base": "https://electrojet.com.py", "recolector": electrojet.recolectar},
    "tupi": {"nombre": "Tupi", "base": "https://www.tupi.com.py", "recolector": tupi.recolectar},
    "electromax": {"nombre": "Electromax", "base": "https://electromax.com.py", "recolector": electromax.recolectar},
    "wilmar": {"nombre": "Wilmar Center", "base": "https://wilmarcenter.com.py", "recolector": woocommerce.recolectar},
    "rubendario": {"nombre": "Rubén Darío Comercial", "base": "https://www.rubendariocomercial.com.py",
                   "recolector": rubendario.recolectar},
    # Agregadas el 30/11/2026 (a pedido): mueblerías
    "gohome": {"nombre": "Go Home", "base": "https://gohome.com.py", "recolector": shopify.recolectar},
    "bigcenter": {"nombre": "Big Center", "base": "https://bigcenter.com.py", "recolector": bigcenter.recolectar},
    "mecal": {"nombre": "Mecal", "base": "https://www.mecalmuebles.com.py", "recolector": porta.recolectar_api},
    # Agregada el 01/12/2026
    "universo": {"nombre": "Universo", "base": "https://www.universo.com.py", "recolector": universo.recolectar},
    "pits": {"nombre": "Pits", "base": "https://www.pits.com.py", "recolector": pits.recolectar},
    # Agregadas el 10/12/2026
    "visuar": {"nombre": "Visuar", "base": "https://visuar.com.py", "recolector": prestashop.recolectar},
    "centralshop": {"nombre": "Central Shop", "base": "https://www.centralshop.com.py", "recolector": centralshop.recolectar},
    "hogarfeliz": {"nombre": "Hogar Feliz", "base": "https://www.hogarfeliz.com.py", "recolector": hogarfeliz.recolectar},
    # Tienda Móvil: no se suma, mismos productos y precios que Visuar (ver prestashop.py).
    # Credismart: financiera, no publica productos ni precios (10/12/2026).
    "shoppingchina": {"nombre": "Shopping China", "base": "https://shoppingchina.com.py", "recolector": shoppingchina.recolectar},
    # Agregada el 12/12/2026 (Fenicio, crédito propio "Comprá en cuotas" de 1 a 18 cuotas)
    "alemaniacell": {"nombre": "Alemania Cell", "base": "https://www.alemaniacell.com", "recolector": fenicio.recolectar_alemaniacell},
    # Agregada el 15/12/2026 (motos; "en cuotas" propias de 30 y 37)
    "reimpex": {"nombre": "Reimpex", "base": "https://www.reimpex.com.py", "recolector": porta.recolectar_reimpex},
    # Agregada el 23/12/2026: la lee la PC a la par de Tupi (bloquea a GitHub); cuotas solo con tarjeta de banco
    "megaelectronicos": {"nombre": "Mega Electrónicos", "base": "https://megaelectronicos.com.py",
                         "recolector": megaelectronicos.recolectar},
    # Agregadas el 29/12/2026
    "electrostock": {"nombre": "ElectroStock", "base": "https://electrostock.com.py", "recolector": electrostock.recolectar},
    "tecnostore": {"nombre": "TecnoStore", "base": "https://tecnostore.com.py/v2", "recolector": woocommerce.recolectar},
    "matalon": {"nombre": "Matalon", "base": "https://www.matalon.com.py", "recolector": matalon.recolectar},
    "xmarket": {"nombre": "XMarket", "base": "https://xmarket.com.py", "recolector": shopify.recolectar},
    "artaza": {"nombre": "Artaza Hermanos", "base": "https://artazasa.com.py", "recolector": shopify.recolectar},
    "essenziale": {"nombre": "Essenziale", "base": "https://www.essenziale.com.py", "recolector": essenziale.recolectar},
    "unicentro": {"nombre": "Unicentro", "base": "https://www.unicentro.com.py", "recolector": vtex.recolectar},
    "piramide": {"nombre": "Pirámide", "base": "https://piramide.com.py", "recolector": woocommerce.recolectar},
    # Tiendas chicas, 29/12/2026
    "sada": {"nombre": "Sada", "base": "https://sada.com.py", "recolector": chicas.recolectar},
    "lemirson": {"nombre": "Lemirson", "base": "https://www.lemirson.com", "recolector": chicas.recolectar},
    "acuotitas": {"nombre": "A Cuotitas", "base": "https://www.acuotitas.com.py", "recolector": chicas.recolectar},
    "mercadodigital": {"nombre": "Mercado Digital", "base": "https://mercadodigital.com.py", "recolector": chicas.recolectar},
    "zulia": {"nombre": "Zulia", "base": "https://zuliasa.com.py", "recolector": chicas.recolectar},
    "sanrafael": {"nombre": "Comercial San Rafael", "base": "https://www.comercialsanrafael.com.py", "recolector": chicas.recolectar},
    "perezramirez": {"nombre": "Pérez Ramírez", "base": "https://www.perezramirez.com.py", "recolector": fenicio.recolectar},
    "grandshop": {"nombre": "GrandShop", "base": "https://grandshop.com.py", "recolector": woocommerce.recolectar},
    # Tecno Boutique: no se suma, responde 403 a los lectores desde GitHub (29/12/2026).
    "personal": {"nombre": "Personal", "base": "https://tienda.personal.com.py", "recolector": vtex.recolectar},
    "claro": {"nombre": "Claro", "base": "https://tienda.claro.com.py", "recolector": claro.recolectar},
    # Bloquea a los lectores: precios copiados de capturas, se retira sola a los 7 días
    "tigo": {"nombre": "Tigo", "base": "https://www.tigo.com.py", "recolector": a_mano.recolectar},
    # Agregadas el 2/1/2027
    "misionera": {"nombre": "Misionera", "base": "https://misionera.com.py", "recolector": fichas.recolectar},
    "comforthouse": {"nombre": "Comfort House", "base": "https://www.ch.com.py", "recolector": fenicio.recolectar},
    "jk": {"nombre": "JK", "base": "https://jkeas.com.py", "recolector": fichas.recolectar},
    "casadaniela": {"nombre": "Casa Daniela", "base": "https://casadanielapy.com", "recolector": shopify.recolectar},
    "sauce": {"nombre": "Sauce", "base": "https://sauce.com.py", "recolector": prestashop.recolectar_secciones},
    "tioiphonero": {"nombre": "Tío Iphonero", "base": "https://tioiphonero.com.py", "recolector": woocommerce.recolectar},
    "megared": {"nombre": "Megared", "base": "https://www.megared.com.py", "recolector": porta.recolectar_api},
    "hometienda": {"nombre": "Home Tienda", "base": "https://www.hometienda.com.py", "recolector": fichas.recolectar},
    "ibitec": {"nombre": "Ibitec", "base": "https://ibitec.com.py", "recolector": woocommerce.recolectar},
    "rincon": {"nombre": "Rincón", "base": "https://rincon.com.py", "recolector": woocommerce.recolectar},
    "fullhogar": {"nombre": "Full Hogar", "base": "https://fullhogar.com.py", "recolector": woocommerce.recolectar},
    "electromuebles": {"nombre": "Electromuebles", "base": "https://electromuebles.com.py", "recolector": woocommerce.recolectar},
    "innovagame": {"nombre": "Innovagame", "base": "https://www.innovagame.com.py", "recolector": prestashop.recolectar_secciones},
    "fazzil": {"nombre": "Fazzil", "base": "https://fazzil.com.py", "recolector": woocommerce.recolectar},
    "syopar": {"nombre": "Syopar", "base": "https://syopar.com.py", "recolector": shopify.recolectar},
    "americashop": {"nombre": "America Shop", "base": "https://americashop.com.py", "recolector": fichas.recolectar},
    "lahora": {"nombre": "La Hora de las Compras", "base": "https://lahoradelascompras.com", "recolector": fichas.recolectar},
    "computex": {"nombre": "Computex", "base": "https://computex.com.py", "recolector": fichas.recolectar},
    "creditop": {"nombre": "Creditop", "base": "https://creditop.com.py", "recolector": creditop.recolectar},
    # Casa Arce (casaarce.com.py): sitio "en construcción" el 29/11/2026, sin catálogo ni precios. Revisar más adelante.
    # Electrofácil: descartada (el sitio no responde, 28/11/2026).
}

PROTOTIPO = list(TIENDAS)

# Chacomer: solo primera página de cada categoría (robots.txt bloquea la paginación y los sitemaps).
EXTRA: dict = {}
