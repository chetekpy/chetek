"""Configuración de tiendas: qué recolector usa cada una y su URL base."""
from .collectors import fenicio, magento_graphql, porta, shopify

TIENDAS = {
    # Prototipo (habilitadas)
    "bristol": {"nombre": "Bristol", "base": "https://www.bristol.com.py", "recolector": fenicio},
    "alex": {"nombre": "Alex", "base": "https://www.alex.com.py", "recolector": porta},
    "nissei": {"nombre": "Nissei", "base": "https://nissei.com/py", "recolector": magento_graphql},
    "inverfin": {"nombre": "Inverfin", "base": "https://inverfin.com.py", "recolector": shopify},
    # Mismas plataformas, listas para sumar (requieren habilitar su dominio en la red)
    "gonzalito": {"nombre": "Tienda Gonzalito", "base": "https://www.tiendagonzalito.com.py", "recolector": fenicio},
    "electroban": {"nombre": "Electroban", "base": "https://www.electroban.com.py", "recolector": porta},
}

PROTOTIPO = ["bristol", "alex", "nissei", "inverfin"]
