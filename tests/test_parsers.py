from pathlib import Path

from chetek.collectors import fenicio, porta, shopify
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
