"""Celulares que se perdían o quedaban aparte (18/12/2026): memoria "128/4GB" y código de Samsung en el título."""
import pytest

from chetek.match import agrupar
from chetek.models import Oferta, PlanCuotas
from chetek.normalize import atributos


def _o(tienda, titulo, precio=900_000, cuota=None, stock=True, sku=None):
    return Oferta(tienda, sku or titulo, titulo, "u", precio, en_stock=stock,
                  planes=[PlanCuotas(18, cuota)] if cuota else [])


def _comparados(*titulos):
    return len(agrupar([_o(f"t{i}", t) for i, t in enumerate(titulos)])) == 1


@pytest.mark.parametrize("titulo,esperado", [
    ("Celular Honor X5C 128/4GB - Silver", (128, 4)),
    ("CELULAR HONOR X5C 4/128", (128, 4)),
    ("Celular Honor X5C 4/128GB", (128, 4)),
    ("Celular Xiaomi Redmi 15C 256GB/8GB", (256, 8)),
])
def test_memoria(titulo, esperado):
    a = atributos(titulo)
    assert (a.almacenamiento_gb, a.ram_gb) == esperado


def test_honor_x5c_en_todas_las_tiendas():
    assert _comparados("Celular Honor X5C 128/4GB - Silver", "CELULAR HONOR X5C 4/128", "CELULAR HONOR X5C 4/128GB",
                       "Celular Honor X5c Dual 128 GB - Negro")
    assert not _comparados("Celular Honor X5C 128/4GB", "Celular Honor X5C Plus 256GB/4GB")


def test_samsung_con_codigo_en_el_titulo():
    assert _comparados("Celular Samsung A07 SM-A075M/DS 128GB/4GB RAM Black", "Celular Samsung Galaxy A07 A075M DS LTE 4GB/128GB Verde",
                       "Celular Samsung A07 4/128Gb")
    assert _comparados("Samsung Galaxy S25 Ultra S938B 256GB", "Celular Samsung S25 Ultra 256GB")


def test_samsung_no_mezcla_versiones():
    assert not _comparados("Celular Samsung A17 A176B 128GB", "Celular Samsung A17 128GB")  # A176 es el 5G
    assert _comparados("Celular Samsung A17 A176B 128GB", "Celular Samsung A17 5G 128GB")
    assert not _comparados("Celular Samsung A07 A075M 128GB", "Celular Samsung A17 A175F 128GB")
    assert not _comparados("Celular Samsung Galaxy S26+ SM-S947B/DS 5G 256 GB", "Celular Samsung S26 SM-S942B/DS 256GB 5G")
    assert _comparados("Celular Samsung Galaxy S26+ SM-S947B/DS 5G 256 GB", "Celular Samsung S26 Plus 5G 256GB")
    assert "a075m" in atributos("Celular Samsung SM-A075M 128GB").modelo_tokens  # único dato del modelo: se deja


def test_mejor_por_tienda_prefiere_stock_y_cuota():
    g, = agrupar([_o("inverfin", "Celular Honor X5C 128GB", 896_000, 77_000, False, "1"),
                  _o("inverfin", "Celular Honor X5C 128GB Azul", 896_000, 82_000, True, "2"),
                  _o("inverfin", "Celular Honor X5C 128GB Negro", 896_000, 69_000, True, "3")])
    assert g.mejor_por_tienda()["inverfin"].sku_tienda == "3"
    g, = agrupar([_o("inverfin", "Celular Honor X5C 128GB", 896_000, 77_000, False)])
    assert g.mejor_por_tienda()["inverfin"].en_stock is False
