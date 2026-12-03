import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "herramientas"))
from redes_eleccion import GANCHOS, elegir_carrusel, elegir_del_dia, franjas_del_dia  # noqa: E402

MIER = dt.date(2026, 12, 2)
LUNES = dt.date(2026, 12, 7)


def prod(nombre, cat, tiendas=3, precios=(100, 200), stock=True):
    return {"nombre": nombre, "categoria": cat, "tiendas": tiendas, "conStock": stock, "precios": list(precios),
            "desde": min(precios), "imagenes": [], "slug": nombre.lower()}


def catalogo():
    out = []
    for i in range(5):
        out += [prod(f"Cel {i}", "celulares", precios=(100, 300 + i)), prod(f"TV {i}", "televisores", precios=(100, 250 + i)),
                prod(f"Hel {i}", "heladeras", precios=(100, 900 + i)), prod(f"Moto {i}", "motos", precios=(100, 800 + i))]
    return out


def test_elige_4_con_al_menos_2_ganchos():
    e = elegir_del_dia(catalogo(), {}, MIER)
    assert len(e) == 4
    assert sum(p["categoria"] in GANCHOS for p in e) >= 2


def test_no_repite_categoria_seguida():
    cats = [p["categoria"] for p in elegir_del_dia(catalogo(), {}, MIER)]
    assert all(a != b for a, b in zip(cats, cats[1:]))


def test_el_reel_lleva_el_mejor_gancho():
    e = elegir_del_dia(catalogo(), {}, MIER)
    assert e[2]["categoria"] in GANCHOS


def test_no_repite_producto_en_14_dias():
    usados = {"Cel 4": "2026-11-19", "Cel 3": "2026-11-18"}  # hace 13 y 14 días
    nombres = [p["nombre"] for p in elegir_del_dia(catalogo(), usados, MIER)]
    assert "Cel 4" not in nombres and "Cel 3" in nombres


def test_solo_con_stock_y_2_tiendas():
    ps = [prod("Sin stock", "celulares", stock=False), prod("Una tienda", "celulares", tiendas=1),
          prod("Bueno", "celulares"), prod("Tele", "televisores")]
    assert {p["nombre"] for p in elegir_del_dia(ps, {}, MIER)} == {"Bueno", "Tele"}


def test_pocos_candidatos_devuelve_los_que_hay():
    assert len(elegir_del_dia([prod("A", "celulares"), prod("B", "celulares")], {}, MIER)) == 2
    assert elegir_del_dia([], {}, MIER) == []


def test_franjas_un_miercoles():
    e = elegir_del_dia(catalogo(), {}, MIER)
    piezas = franjas_del_dia(e, MIER, elegir_carrusel(catalogo()))
    assert [(x["franja"], x["formato"]) for x in piezas] == [("12", "enlace"), ("15", "enlace"), ("19", "reel"),
                                                              ("21", "enlace")]


def test_franjas_un_lunes_suma_carrusel_de_8():
    e = elegir_del_dia(catalogo(), {}, LUNES)
    piezas = franjas_del_dia(e, LUNES, elegir_carrusel(catalogo()))
    car = [x for x in piezas if x["formato"] == "carrusel"]
    assert len(car) == 1 and car[0]["franja"] == "12" and len(car[0]["productos"]) == 8
    cats = [p["categoria"] for p in car[0]["productos"]]
    assert all(a != b for a, b in zip(cats, cats[1:]))


# ---------- Task 5: textos y plan del día ----------
import redes_auto  # noqa: E402

A17 = {**prod("Samsung A17 128GB", "celulares", tiendas=6, precios=(1394000, 1099000)), "slug": "samsung-a17-128gb",
       "desdeTxt": "Gs. 1.099.000", "categoriaNombre": "Celulares"}
ENLACE = "https://chetek.pages.dev/p/samsung-a17-128gb/?ref=facebook&v=x"


def test_textos_instagram_empiezan_y_terminan_con_link_en_la_bio():
    ig = redes_auto.textos_pieza(A17, "reel", ENLACE, "30/11/2026", 0)["instagram"]
    assert ig.startswith("👆 Link en la bio") and ig.rstrip().endswith("👆 Link en la bio")
    assert "Gs. 1.099.000" in ig


def test_textos_facebook_llevan_el_enlace_al_principio_y_al_final():
    fb = redes_auto.textos_pieza(A17, "enlace", ENLACE, "30/11/2026", 0)["facebook"].strip().splitlines()
    assert ENLACE in fb[0] and ENLACE in fb[-1]


def test_textos_sin_ahorras_hasta_y_con_aviso():
    for k in range(4):
        t = redes_auto.textos_pieza(A17, "enlace", ENLACE, "30/11/2026", k)
        for red in ("facebook", "instagram", "tiktok"):
            assert "ahorr" not in t[red].lower()
            assert "Precios de las webs de cada tienda al 30/11/2026" in t[red]
    assert "#" not in redes_auto.textos_pieza(A17, "enlace", ENLACE, "30/11/2026", 0)["facebook"]


def test_plan_del_dia_con_enlaces_a_la_pagina_del_producto():
    piezas, estado = redes_auto.planificar(catalogo(), {}, MIER, "chetek.pages.dev", "30/11/2026")
    assert [p["franja"] for p in piezas] == ["12", "15", "19", "21"]
    assert len({p["id"] for p in piezas}) == 4
    p = piezas[0]
    assert p["enlace"] == f"https://chetek.pages.dev/p/{p['producto']['slug']}/?ref=facebook&v={p['id']}"
    assert all(p["estado"] == "pendiente" for p in piezas)
    assert set(estado["usados"]) == {p["producto"]["nombre"] for p in piezas}
    assert all(f == "2026-12-02" for f in estado["usados"].values())


def test_plan_del_lunes_suma_carrusel_con_link_en_la_bio():
    piezas, _ = redes_auto.planificar(catalogo(), {}, LUNES, "chetek.pages.dev", "30/11/2026")
    car = [p for p in piezas if p["formato"] == "carrusel"][0]
    assert car["textos"]["instagram"].startswith("👆 Link en la bio")
    assert len(car["productos"]) == 8


def test_repetir_el_mismo_dia_no_cambia_los_productos():
    _, estado = redes_auto.planificar(catalogo(), {}, MIER, "chetek.pages.dev", "30/11/2026")
    a, _ = redes_auto.planificar(catalogo(), {}, MIER, "chetek.pages.dev", "30/11/2026")
    b, _ = redes_auto.planificar(catalogo(), estado, MIER, "chetek.pages.dev", "30/11/2026")
    assert [p["id"] for p in a] == [p["id"] for p in b]
    assert [p.get("producto", {}).get("nombre") for p in a] == [p.get("producto", {}).get("nombre") for p in b]
