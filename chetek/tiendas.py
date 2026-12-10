"""Configuración de tiendas: qué recolector usa cada una y su URL base."""
from .collectors import bigcenter, chacomer, electrojet, electromax, fenicio, magento_graphql, pits, porta, rubendario, shopify, tupi, universo, woocommerce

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
    # Agregadas el 30/11/2026 (pedido de Stefan): mueblerías
    "gohome": {"nombre": "Go Home", "base": "https://gohome.com.py", "recolector": shopify.recolectar},
    "bigcenter": {"nombre": "Big Center", "base": "https://bigcenter.com.py", "recolector": bigcenter.recolectar},
    "mecal": {"nombre": "Mecal", "base": "https://www.mecalmuebles.com.py", "recolector": porta.recolectar_api},
    # Agregada el 01/12/2026
    "universo": {"nombre": "Universo", "base": "https://www.universo.com.py", "recolector": universo.recolectar},
    "pits": {"nombre": "Pits", "base": "https://www.pits.com.py", "recolector": pits.recolectar},
    # Casa Arce (casaarce.com.py): sitio "en construcción" el 29/11/2026, sin catálogo ni precios. Revisar más adelante.
    # Electrofácil: descartada (el sitio no responde, 28/11/2026).
}

PROTOTIPO = list(TIENDAS)

# Chacomer: solo primera página de cada categoría (robots.txt bloquea la paginación y los sitemaps).
EXTRA: dict = {}
