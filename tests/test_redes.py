import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "herramientas"))
from redes_eleccion import GANCHOS, elegir_carrusel, elegir_del_dia, franjas_del_dia  # noqa: E402

MIER = dt.date(2026, 12, 2)
VIERNES = dt.date(2026, 12, 11)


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


def test_el_primero_es_el_mejor_gancho():
    e = elegir_del_dia(catalogo(), {}, MIER)
    assert e[0]["categoria"] in GANCHOS


def test_no_repite_producto_en_14_dias():
    usados = {"Cel 4": "2026-11-19", "Cel 3": "2026-11-18"}  # hace 13 y 14 días
    nombres = [p["nombre"] for p in elegir_del_dia(catalogo(), usados, MIER)]
    assert "Cel 4" not in nombres and "Cel 3" in nombres


def test_solo_con_stock_y_2_tiendas():
    ps = [prod("Sin stock", "celulares", stock=False), prod("Una tienda", "celulares", tiendas=1),
          prod("Bueno", "celulares"), prod("Tele", "televisores")]
    assert {p["nombre"] for p in elegir_del_dia(ps, {}, MIER)} == {"Bueno", "Tele"}


def test_prefiere_el_mas_accesible_de_la_categoria():
    ps = [prod("Tokyo 12000", "aires", tiendas=5, precios=(4500000, 5200000)),
          prod("Goodweather 12000", "aires", tiendas=2, precios=(2900000, 3100000)),
          prod("Cel", "celulares"), prod("TV", "televisores"), prod("Cel 2", "celulares")]
    nombres = [p["nombre"] for p in elegir_del_dia(ps, {}, MIER)]
    assert "Goodweather 12000" in nombres and "Tokyo 12000" not in nombres


def test_pocos_candidatos_devuelve_los_que_hay():
    assert len(elegir_del_dia([prod("A", "celulares"), prod("B", "celulares")], {}, MIER)) == 2
    assert elegir_del_dia([], {}, MIER) == []


def test_franjas_un_miercoles():
    e = elegir_del_dia(catalogo(), {}, MIER)
    piezas = franjas_del_dia(e, MIER, elegir_carrusel(catalogo()))
    assert [x["franja"] for x in piezas] == ["10", "13", "17", "20"]
    assert {x["formato"] for x in piezas} == {"enlace"}
    assert len({x["producto"]["nombre"] for x in piezas}) == 4  # cada producto sale una sola vez


def test_franjas_un_viernes_suma_carrusel_de_8():
    e = elegir_del_dia(catalogo(), {}, VIERNES)
    piezas = franjas_del_dia(e, VIERNES, elegir_carrusel(catalogo()))
    car = [x for x in piezas if x["formato"] == "carrusel"]
    assert len(car) == 1 and car[0]["franja"] == "13" and len(car[0]["productos"]) == 8
    cats = [p["categoria"] for p in car[0]["productos"]]
    assert all(a != b for a, b in zip(cats, cats[1:]))


# ---------- Task 5: textos y plan del día ----------
import redes_auto  # noqa: E402

A17 = {**prod("Samsung A17 128GB", "celulares", tiendas=6, precios=(1394000, 1099000)), "slug": "samsung-a17-128gb",
       "desdeTxt": "Gs. 1.099.000", "categoriaNombre": "Celulares"}
ENLACE = "https://chetekcompara.com/p/samsung-a17-128gb/?ref=facebook&v=x"


def test_textos_instagram_distintos_toda_la_semana():
    """10/12: los textos casi iguales son la causa más probable del bloqueo por antispam."""
    textos = [redes_auto.textos_pieza(A17, "enlace", ENLACE, "30/11/2026", k)["instagram"] for k in range(7)]
    assert len({t.splitlines()[0] for t in textos}) == 7
    assert len({t.splitlines()[-1] for t in textos}) == 7
    for t in textos:
        assert "Samsung A17 128GB" in t and "Gs. 1.099.000" in t and "{" not in t
        assert "ahorr" not in t.lower() and "Precios de cada tienda al 30/11/2026" in t
        assert any(x in t for x in ("bio", "perfil", "chetekcompara.com"))


def test_textos_facebook_llevan_el_enlace_al_principio_y_al_final():
    fb = redes_auto.textos_pieza(A17, "enlace", ENLACE, "30/11/2026", 0)["facebook"].strip().splitlines()
    assert ENLACE in fb[0] and ENLACE in fb[-1]


def test_textos_sin_ahorras_hasta_y_con_aviso():
    for k in range(4):
        t = redes_auto.textos_pieza(A17, "enlace", ENLACE, "30/11/2026", k)
        for red in ("facebook", "instagram", "tiktok"):
            assert "ahorr" not in t[red].lower()
            assert "Precios de cada tienda al 30/11/2026" in t[red]
    assert "#" not in redes_auto.textos_pieza(A17, "enlace", ENLACE, "30/11/2026", 0)["facebook"]


def test_plan_del_dia_con_enlaces_a_la_pagina_del_producto():
    piezas, estado = redes_auto.planificar(catalogo(), {}, MIER, "chetekcompara.com", "30/11/2026")
    assert [p["franja"] for p in piezas] == ["10", "13", "17", "20"]
    assert len({p["id"] for p in piezas}) == 4
    p = piezas[0]
    assert p["enlace"] == f"https://chetekcompara.com/p/{p['producto']['slug']}/?ref=facebook&v={p['id']}"
    assert all(p["estado"] == "pendiente" for p in piezas)
    assert set(estado["usados"]) == {p["producto"]["nombre"] for p in piezas}
    assert all(f == "2026-12-02" for f in estado["usados"].values())


def test_plan_del_viernes_suma_carrusel_con_link_en_la_bio():
    piezas, _ = redes_auto.planificar(catalogo(), {}, VIERNES, "chetekcompara.com", "30/11/2026")
    car = [p for p in piezas if p["formato"] == "carrusel"][0]
    assert car["textos"]["instagram"].startswith("👆 Link en la bio")
    assert len(car["productos"]) == 8
    # 23/12: quien toca llega a esos productos, no a la portada, y se sigue contando de qué red vino
    slugs = ",".join(p["slug"] for p in car["productos"])
    assert car["enlace"] == f"https://chetekcompara.com/visto?p={slugs}&ref=instagram"
    assert f"https://chetekcompara.com/visto?p={slugs}&ref=facebook" in car["textos"]["facebook"]
    assert "chetekcompara.com/?ref=" not in car["textos"]["facebook"]


def test_repetir_el_mismo_dia_no_cambia_los_productos():
    _, estado = redes_auto.planificar(catalogo(), {}, MIER, "chetekcompara.com", "30/11/2026")
    a, _ = redes_auto.planificar(catalogo(), {}, MIER, "chetekcompara.com", "30/11/2026")
    b, _ = redes_auto.planificar(catalogo(), estado, MIER, "chetekcompara.com", "30/11/2026")
    assert [p["id"] for p in a] == [p["id"] for p in b]
    assert [p.get("producto", {}).get("nombre") for p in a] == [p.get("producto", {}).get("nombre") for p in b]


# ---------- Task 6: publicar por franja ----------
import json  # noqa: E402

PY = redes_auto.PY


def hora(h, m=0, dia=3):
    return dt.datetime(2026, 12, dia, h, m, tzinfo=PY)


def test_pagina_marca_lleva_a_la_portada(tmp_path):
    pieza = {"id": "2026-12-05-15-marca", "enlace": "https://chetekcompara.com/m/2026-12-05-15-marca/",
             "marca": {"titulo": "Comprá inteligente", "sub": "Compará precios <gratis>"}}
    redes_auto._pagina_marca(tmp_path, pieza, "https://chetekcompara.com/redes/x/enlace.jpg")
    html = (tmp_path / "m" / "2026-12-05-15-marca" / "index.html").read_text(encoding="utf-8")
    assert 'og:image" content="https://chetekcompara.com/redes/x/enlace.jpg"' in html
    assert 'location.replace("/?ref=facebook&v=2026-12-05-15-marca")' in html
    assert "&lt;gratis&gt;" in html


def test_franja_actual():
    assert redes_auto.franja_actual(hora(9, 0)) is None
    assert redes_auto.franja_actual(hora(9, 30)) == "10"
    assert redes_auto.franja_actual(hora(14, 30)) == "13"
    assert redes_auto.franja_actual(hora(16, 30)) == "17"
    assert redes_auto.franja_actual(hora(23, 59)) == "20"


def _dia(tmp_path, estados):
    d = tmp_path / "redes" / "2026-12-03"
    d.mkdir(parents=True)
    piezas = [{"id": f"2026-12-03-{f}-{fmt}", "franja": f, "formato": fmt, "estado": e, "textos": {}}
              for (f, fmt), e in zip([("10", "enlace"), ("13", "enlace"), ("17", "reel"), ("20", "enlace")], estados)]
    (d / "dia.json").write_text(json.dumps({"fecha": "2026-12-03", "piezas": piezas}), encoding="utf-8")
    return d / "dia.json"


def _leer(f):
    return {p["franja"]: p["estado"] for p in json.loads(f.read_text(encoding="utf-8"))["piezas"]}


class Publicador:
    def __init__(self):
        self.ids = []

    def __call__(self, pieza, base):
        self.ids.append(pieza["id"])
        return ["Facebook"], []


def test_publica_sin_aprobar_las_franjas_vencidas(tmp_path, monkeypatch):
    """04/12: sin botón de aprobación. Sale todo lo que no esté rechazado, en su franja."""
    monkeypatch.setattr(redes_auto, "tg", lambda *a, **k: {})
    f = _dia(tmp_path, ["pendiente", "aprobada", "pendiente", "pendiente"])
    pub = Publicador()
    redes_auto.publicar_franjas(tmp_path, 1, hora(13, 50), pub)
    assert pub.ids == ["2026-12-03-10-enlace", "2026-12-03-13-enlace"]
    assert _leer(f) == {"10": "publicada", "13": "publicada", "17": "pendiente", "20": "pendiente"}


def test_no_publica_dos_veces(tmp_path, monkeypatch):
    monkeypatch.setattr(redes_auto, "tg", lambda *a, **k: {})
    _dia(tmp_path, ["aprobada", "pendiente", "pendiente", "pendiente"])
    pub = Publicador()
    redes_auto.publicar_franjas(tmp_path, 1, hora(12, 0), pub)
    redes_auto.publicar_franjas(tmp_path, 1, hora(12, 5), pub)
    assert pub.ids == ["2026-12-03-10-enlace"]


def test_rechazada_no_sale(tmp_path, monkeypatch):
    monkeypatch.setattr(redes_auto, "tg", lambda *a, **k: {})
    f = _dia(tmp_path, ["publicada", "pendiente", "rechazada", "aprobada"])
    redes_auto.publicar_franjas(tmp_path, 1, hora(21, 0), Publicador())
    assert _leer(f) == {"10": "publicada", "13": "publicada", "17": "rechazada", "20": "publicada"}


def test_botones_aprobar_todas_y_rechazo_tardio(tmp_path):
    f = _dia(tmp_path, ["publicada", "pendiente", "pendiente", "pendiente"])
    redes_auto.marcar(tmp_path, "todas:2026-12-03")
    redes_auto.marcar(tmp_path, "no:2026-12-03-10-enlace")   # ya publicada: no cambia
    redes_auto.marcar(tmp_path, "no:2026-12-03-20-enlace")   # aprobada pero no publicada: se puede frenar
    assert _leer(f) == {"10": "publicada", "13": "aprobada", "17": "aprobada", "20": "rechazada"}


class Graph:
    def __init__(self):
        self.llamadas = []

    def __call__(self, ruta, datos=None, metodo=None, archivos=None):
        self.llamadas.append((ruta, dict(datos or {})))
        return {"id": "123", "video_id": "v9", "success": True}


def _cuentas():
    return ("PAG", "TOKPAG", "IG", "TOK")


def test_enlace_hace_scrape_y_feed(monkeypatch):
    g = Graph()
    monkeypatch.setattr(redes_auto, "graph", g)
    pieza = {"formato": "enlace", "enlace": "https://chetekcompara.com/p/x/?ref=facebook&v=1",
             "textos": {"facebook": "hola"}, "imagenes": [], "video": None}
    hechos, errores = redes_auto.publicar_pieza(pieza, None, _cuentas())
    assert errores == [] and hechos == ["Facebook (enlace)"]
    assert g.llamadas[0][1]["scrape"] == "true" and g.llamadas[0][1]["id"] == pieza["enlace"]
    assert g.llamadas[1][0] == "PAG/feed" and g.llamadas[1][1]["link"] == pieza["enlace"]


def test_enlace_tambien_sale_como_foto_en_instagram(monkeypatch):
    """04/12: cada pieza de producto sale en Facebook (enlace) y en Instagram (foto vertical, link en la bio)."""
    g = Graph()
    monkeypatch.setattr(redes_auto, "graph", g)
    monkeypatch.setattr(redes_auto, "_esperar_publicada", lambda urls, max_seg=600: None)
    monkeypatch.setattr(redes_auto, "_esperar_ig", lambda cid, tok, max_seg=300: None)
    monkeypatch.setattr(redes_auto, "socios_de_turno", lambda base: ["socio"])
    pieza = {"formato": "enlace", "enlace": "https://e", "imagenes": [], "video": None,
             "imagen_ig": "https://c/ig.jpg", "textos": {"facebook": "fb", "instagram": "ig"}}
    hechos, errores = redes_auto.publicar_pieza(pieza, None, _cuentas())
    assert errores == [] and hechos == ["Facebook (enlace)", "Instagram (foto)"]
    media = [d for r, d in g.llamadas if r == "IG/media"]
    assert media == [{"image_url": "https://c/ig.jpg", "caption": "ig", "access_token": "TOK"}]  # sin socios
    assert any(r == "IG/media_publish" for r, _ in g.llamadas)


def test_reel_de_facebook_en_3_pasos(monkeypatch):
    g, subidas = Graph(), []
    monkeypatch.setattr(redes_auto, "graph", g)
    monkeypatch.setattr(redes_auto, "_pedir", lambda url, datos=None, archivos=None, metodo=None, timeout=120,
                        cabeceras=None: subidas.append((url, cabeceras)) or {"success": True})
    monkeypatch.setattr(redes_auto, "_esperar_publicada", lambda urls, max_seg=600: None)
    monkeypatch.setattr(redes_auto, "_publicar_ig", lambda *a, **k: ("Reel de Instagram", ""))
    pieza = {"formato": "reel", "enlace": "https://e", "video": "https://v/reel.mp4", "imagenes": [],
             "textos": {"facebook": "fb", "instagram": "ig"}}
    hechos, errores = redes_auto.publicar_pieza(pieza, None, _cuentas())
    assert errores == [] and hechos == ["Reel de Facebook", "Reel de Instagram"]
    fases = [d.get("upload_phase") for r, d in g.llamadas if r == "PAG/video_reels"]
    assert fases == ["start", "finish"]
    assert subidas[0][0].endswith("/v9") and subidas[0][1]["file_url"] == "https://v/reel.mp4"


# ---------- Task 7: resumen semanal ----------
def test_resumen_cuenta_por_ref_y_categoria():
    regs = [{"fecha": "2026-12-01", "origen": "facebook", "producto": "Samsung A17 128GB"},
            {"fecha": "2026-12-02", "origen": "Facebook", "producto": "TV LG 50"},
            {"fecha": "2026-12-02", "origen": "instagram", "producto": ""},
            {"fecha": "2026-12-03", "origen": "grupos", "producto": "Producto que ya no está"},
            {"fecha": "2026-11-20", "origen": "facebook", "producto": "Samsung A17 128GB"}]  # fuera de la semana
    cats = {"Samsung A17 128GB": "celulares", "TV LG 50": "televisores"}
    origen, categoria = redes_auto.contar_registros(regs, "2026-11-30", "2026-12-07", cats)
    assert origen == {"facebook": 2, "instagram": 1, "grupos": 1}
    assert categoria == {"celulares": 1, "televisores": 1, "sin producto": 2}


# ---------- Revisión final ----------
def test_no_se_rearma_un_dia_con_algo_publicado(tmp_path):
    f = _dia(tmp_path, ["publicada", "pendiente", "pendiente", "pendiente"])
    assert redes_auto.se_puede_rearmar(f) is False
    f2 = _dia(tmp_path / "otro", ["pendiente", "pendiente", "pendiente", "rechazada"])
    assert redes_auto.se_puede_rearmar(f2) is True
    assert redes_auto.se_puede_rearmar(tmp_path / "no-existe.json") is True


def test_no_se_rearma_un_dia_aprobado(tmp_path):
    """03/12: el responsable aprobó todo a las 8:44 y la corrida programada (que GitHub largó tarde) volvió a armar el día,
    borró la aprobación y mandó todo de nuevo a Telegram."""
    f = _dia(tmp_path, ["aprobada", "aprobada", "aprobada", "aprobada"])
    assert redes_auto.se_puede_rearmar(f) is False
    f2 = _dia(tmp_path / "otro", ["aprobada", "pendiente", "pendiente", "rechazada"])
    assert redes_auto.se_puede_rearmar(f2) is False


def test_la_corrida_programada_no_rearma_un_dia_ya_armado(tmp_path):
    """Aunque nada esté aprobado todavía: si el día ya está armado, la corrida programada no lo vuelve a mandar."""
    f = _dia(tmp_path, ["pendiente", "pendiente", "pendiente", "pendiente"])
    assert redes_auto.se_puede_rearmar(f, programada=True) is False
    assert redes_auto.se_puede_rearmar(f) is True  # a mano (Run workflow) sí se puede rehacer
    assert redes_auto.se_puede_rearmar(tmp_path / "no-existe.json", programada=True) is True


def test_si_el_trabajo_muere_publicando_no_se_reintenta(tmp_path, monkeypatch):
    avisos = []
    monkeypatch.setattr(redes_auto, "tg", lambda m, d=None, a=None: avisos.append(d.get("text", "")) or {})
    f = _dia(tmp_path, ["aprobada", "pendiente", "pendiente", "pendiente"])

    def muere(pieza, base):
        assert _leer(f)["10"] == "publicando"  # quedó anotado antes de publicar
        raise SystemExit("se cortó el trabajo")

    try:
        redes_auto.publicar_franjas(tmp_path, 1, hora(10, 30), muere)
    except SystemExit:
        pass
    pub = Publicador()
    redes_auto.publicar_franjas(tmp_path, 1, hora(13, 30), pub)
    assert "2026-12-03-10-enlace" not in pub.ids and _leer(f)["10"] == "revisar"
    assert any("revisá" in a.lower() for a in avisos)


def test_registro_de_toques(tmp_path):
    """03/12: unos toques no llegaron y no quedó rastro. Cada corrida anota lo que recibió."""
    ups = [{"update_id": 1, "callback_query": {"data": "todas:2026-12-03", "message": {"chat": {"id": 5}}}},
           {"update_id": 2, "message": {"text": "hola"}}]
    redes_auto.registrar_toques(tmp_path, ups, 5, webhook="")
    (f,) = (tmp_path / "redes").glob("*/registro.txt")
    linea = f.read_text(encoding="utf-8")
    assert "2 mensajes, 1 toques ['todas:2026-12-03'], de otro chat: 0, webhook: ninguno" in linea


def test_gancho_es_la_cuota():
    """04/12: en Paraguay importa la cuota. Sin cuotas, queda el contado."""
    from paginas_producto import cuota
    assert cuota({"plan_cuota_mas_baja": "16 x Gs. 145.000", "tipo_cuotas": "propia"}) == (16, 145000)
    assert cuota({"plan_cuota_mas_baja": "12 x Gs. 100.000", "tipo_cuotas": "tarjeta"}) is None
    assert cuota({"plan_cuota_mas_baja": ""}) is None
    assert redes_auto._desde({"cuota": {"n": 16, "monto": 145000}, "desde": 1}) == "16 cuotas de Gs. 145.000"
    assert redes_auto._desde({"desde": 1360000}) == "Gs. 1.360.000"


def test_marca_una_vez_por_hora(tmp_path, monkeypatch):
    avisos = []
    monkeypatch.setattr(redes_auto, "tg", lambda m, d=None, a=None: avisos.append(d) or {})
    pub = Publicador()
    redes_auto.publicar_marca(tmp_path, 1, hora(7, 30), pub)  # sin página armada: nada
    assert pub.ids == []
    (tmp_path / "m" / "cuota").mkdir(parents=True)
    (tmp_path / "m" / "cuota" / "index.html").write_text("x", encoding="utf-8")
    llamadas = []
    pub2 = lambda pieza, base: llamadas.append(pieza["enlace"]) or (["Facebook (enlace)"], [])
    redes_auto.publicar_marca(tmp_path, 1, hora(9, 0), pub2)  # GitHub arrancó tarde: la de las 7 sale igual
    for h in [*range(24), 23]:  # todo el día, cada hora: solo se suma la de las 19
        redes_auto.publicar_marca(tmp_path, 1, hora(h, 30), pub2)
    assert len(llamadas) == 2 and llamadas[0] != llamadas[1]
    assert avisos == []  # si sale bien, no molesta en Telegram


def test_marca_sale_solo_secreto(tmp_path):
    for mid in ("cuota", "olfita"):
        (tmp_path / "m" / mid).mkdir(parents=True)
        (tmp_path / "m" / mid / "index.html").write_text("x", encoding="utf-8")
    llamadas = []
    pub = lambda pieza, base: llamadas.append(pieza) or (["Facebook (enlace)"], [])
    redes_auto.publicar_marca(tmp_path, 1, hora(7, 5), pub)
    assert ["/m/olfita/" in p["enlace"] for p in llamadas] == [True]
    assert "cazadores" in llamadas[0]["textos"]["facebook"]
    assert not any("imagen_ig" in p for p in llamadas)
    domingo = dt.datetime(2026, 12, 13, 20, 34, tzinfo=redes_auto.PY)
    redes_auto.publicar_marca(tmp_path, 1, domingo - dt.timedelta(days=1), pub)  # sábado: solo Facebook
    assert len(llamadas) == 2 and "imagen_ig" not in llamadas[-1]
    redes_auto.publicar_marca(tmp_path, 1, domingo, pub)  # la de las 19, con atraso
    assert llamadas[-1]["imagen_ig"].endswith("/m/olfita/ig.jpg") and "link en la bio" in llamadas[-1]["textos"]["instagram"]


def test_marca_sale_como_foto_en_facebook(tmp_path, monkeypatch):
    """13/12: la pieza de marca sale en Facebook como foto, con el enlace en el texto (antes, publicación de enlace)."""
    (tmp_path / "m" / "olfita").mkdir(parents=True)
    (tmp_path / "m" / "olfita" / "index.html").write_text("x", encoding="utf-8")
    (tmp_path / "m" / "olfita" / "ig.jpg").write_bytes(b"x")
    piezas = []
    redes_auto.publicar_marca(tmp_path, 1, hora(7, 5), lambda pieza, base: piezas.append(pieza) or (["ok"], []))
    assert piezas[0]["imagen_fb"].endswith("/m/olfita/ig.jpg")
    g = Graph()
    monkeypatch.setattr(redes_auto, "graph", g)
    hechos, errores = redes_auto.publicar_pieza(piezas[0], tmp_path, _cuentas())
    assert errores == [] and hechos == ["Facebook (foto)"]
    ruta, datos = g.llamadas[0]
    assert ruta == "PAG/photos" and datos["url"] == piezas[0]["imagen_fb"]
    assert piezas[0]["enlace"] in datos["caption"] and len(g.llamadas) == 1


def test_historias_en_facebook_e_instagram(monkeypatch):
    """04/12: la pieza de la mañana sale además como historia en Facebook e Instagram."""
    g = Graph()
    monkeypatch.setattr(redes_auto, "graph", g)
    monkeypatch.setattr(redes_auto, "_esperar_publicada", lambda urls, max_seg=600: None)
    monkeypatch.setattr(redes_auto, "_esperar_ig", lambda cid, tok, max_seg=300: None)
    monkeypatch.setattr(redes_auto, "socios_de_turno", lambda base: [])
    pieza = {"formato": "enlace", "enlace": "https://e", "imagenes": [], "video": None, "imagen_ig": "https://c/ig.jpg",
             "imagen_historia": "https://c/historia.jpg", "textos": {"facebook": "fb", "instagram": "ig"}}
    hechos, errores = redes_auto.publicar_pieza(pieza, None, _cuentas())
    assert errores == []
    assert hechos == ["Facebook (enlace)", "Instagram (foto)", "Historia de Facebook", "Historia de Instagram"]
    assert ("PAG/photos", {"url": "https://c/historia.jpg", "published": "false", "access_token": "TOKPAG"}) in g.llamadas
    assert ("PAG/photo_stories", {"photo_id": "123", "access_token": "TOKPAG"}) in g.llamadas
    assert ("IG/media", {"image_url": "https://c/historia.jpg", "media_type": "STORIES", "access_token": "TOK"}) in g.llamadas


# ---------- Métricas diarias ----------
def _pedir_falso(respuestas):
    """Simula Graph: devuelve la respuesta según un fragmento de la ruta; un valor Exception se lanza."""
    def pedir(ruta, *a, **k):
        for clave, r in respuestas.items():
            if clave in ruta:
                if isinstance(r, Exception):
                    raise r
                return r
        raise RuntimeError("ruta no prevista: " + ruta)
    return pedir


def test_recolectar_metricas_guarda_dia_y_publicaciones(tmp_path):
    ahora = dt.datetime(2026, 12, 7, 7, 45, tzinfo=redes_auto.PY)
    pedir = _pedir_falso({
        "fields=followers_count,fan_count": {"followers_count": 8},
        "/insights?metric=page_total_media_view_unique": {"data": [{"name": "page_total_media_view_unique",
                                                               "values": [{"value": 41}]},
                                                              {"name": "page_post_engagements",
                                                               "values": [{"value": 6}]}]},
        "/posts?": {"data": [{"id": "P1", "created_time": "2026-12-06T13:00:00+0000", "message": "Hola\nmás",
                              "reactions": {"summary": {"total_count": 3}},
                              "comments": {"summary": {"total_count": 1}}, "shares": {"count": 2}}]},
        "P1/insights": {"data": [{"name": "post_total_media_view_unique", "values": [{"value": 30}]},
                                 {"name": "post_clicks", "values": [{"value": 4}]}]},
        "fields=followers_count&": {"followers_count": 1},
        "/insights?metric=reach&period=day": {"data": [{"name": "reach", "values": [{"value": 5}]}]},
        "/media?": {"data": []},
    })
    datos = redes_auto.recolectar_metricas(tmp_path, ahora, ("PAG", "tokp", "IG", "tok"), pedir)
    dia = datos["dias"]["2026-12-06"]
    assert dia["facebook"] == {"seguidores": 8, "alcance": 41, "interacciones": 6}
    assert dia["instagram"] == {"seguidores": 1, "alcance": 5}
    p = datos["piezas"]["facebook:P1"]
    assert (p["alcance"], p["clics"], p["reacciones"], p["compartidos"]) == (30, 4, 3, 2)
    assert p["texto"] == "Hola" and datos["errores"] == []
    assert (tmp_path / "redes" / "metricas.json").exists()


def test_un_dato_que_falla_no_frena_y_queda_anotado(tmp_path):
    ahora = dt.datetime(2026, 12, 7, 7, 45, tzinfo=redes_auto.PY)
    pedir = _pedir_falso({
        "fields=followers_count,fan_count": {"followers_count": 8},
        "/insights?metric=page_total_media_view_unique": RuntimeError("403: falta el permiso read_insights"),
        "/posts?": {"data": []},
        "fields=followers_count&": {"followers_count": 1},
        "/insights?metric=reach": RuntimeError("403: instagram_manage_insights"),
        "/media?": {"data": []},
    })
    datos = redes_auto.recolectar_metricas(tmp_path, ahora, ("PAG", "tokp", "IG", "tok"), pedir)
    assert datos["dias"]["2026-12-06"]["facebook"] == {"seguidores": 8}
    assert len(datos["errores"]) == 2 and "read_insights" in datos["errores"][0]


def test_resumen_de_alcance_con_lo_que_mas_llego(tmp_path):
    (tmp_path / "redes").mkdir()
    (tmp_path / "redes" / "metricas.json").write_text(json.dumps({
        "dias": {"2026-12-05": {"facebook": {"alcance": 100}, "instagram": {"alcance": 10}},
                 "2026-12-06": {"facebook": {"alcance": 50}, "instagram": {"alcance": 0}}},
        "piezas": {"facebook:A": {"red": "facebook", "fecha": "2026-12-05", "texto": "Celular barato", "alcance": 90},
                   "instagram:B": {"red": "instagram", "fecha": "2026-12-06", "texto": "", "alcance": 200}},
        "errores": ["Facebook: alcance de la página: 403"]}), encoding="utf-8")
    lineas = "\n".join(redes_auto.lineas_alcance(tmp_path, dt.date(2026, 12, 7)))
    assert "Facebook 150 personas" in lineas and "Instagram 10" in lineas
    assert lineas.index("Instagram \"(sin texto)\" 200") < lineas.index("Facebook \"Celular barato\" 90")
    assert "Meta no dio" in lineas


def test_planificar_saltea_productos_sin_foto():
    cat = catalogo()
    sin = {p["nombre"] for p in cat[::2]}
    piezas, _ = redes_auto.planificar_con_foto(cat, {}, MIER, "chetekcompara.com", "30/11/2026",
                                               lambda p: p["nombre"] not in sin)
    usados = redes_auto._productos_de(piezas)
    assert usados and not any(p["nombre"] in sin for p in usados)


# ---------- Bloqueo antispam de Instagram (10/12) ----------
def _pieza_ig(**k):
    return {"formato": "enlace", "enlace": "https://e", "imagenes": [], "video": None, "imagen_ig": "https://c/ig.jpg",
            "imagen_historia": "https://c/h.jpg", "textos": {"facebook": "fb", "instagram": "ig"}, **k}


def _sin_esperas(monkeypatch, g):
    monkeypatch.setattr(redes_auto, "graph", g)
    monkeypatch.setattr(redes_auto, "_esperar_publicada", lambda urls, max_seg=600: None)
    monkeypatch.setattr(redes_auto, "_esperar_ig", lambda cid, tok, max_seg=300: None)


def test_bloqueo_de_instagram_pausa_solo_instagram(monkeypatch, tmp_path):
    class Bloqueado(Graph):
        def __call__(self, ruta, datos=None, metodo=None, archivos=None):
            r = super().__call__(ruta, datos, metodo, archivos)
            if ruta == "IG/media_publish":
                raise RuntimeError('403: {"error":{"code":4,"error_subcode":2207051,"is_transient":false}}')
            return r
    g = Bloqueado()
    _sin_esperas(monkeypatch, g)
    hechos, errores = redes_auto.publicar_pieza(_pieza_ig(), tmp_path, _cuentas())
    assert hechos == ["Facebook (enlace)", "Historia de Facebook"]
    assert len(errores) == 1 and "en pausa hasta" in errores[0]
    assert sum(r == "IG/media_publish" for r, _ in g.llamadas) == 1  # ni siquiera intenta la historia
    g2 = Graph()
    _sin_esperas(monkeypatch, g2)
    hechos, errores = redes_auto.publicar_pieza(_pieza_ig(), tmp_path, _cuentas())
    assert hechos == ["Facebook (enlace)", "Historia de Facebook"] and errores == []
    assert not any(r.startswith("IG/") for r, _ in g2.llamadas)
    redes_auto.guardar_estado(tmp_path, {"ig_pausa_hasta": "2026-01-01T00:00-03:00"})  # pausa vencida
    hechos, _ = redes_auto.publicar_pieza(_pieza_ig(), tmp_path, _cuentas())
    assert "Instagram (foto)" in hechos and "Historia de Instagram" in hechos


def test_en_instagram_sale_una_sola_foto_de_producto_por_dia(monkeypatch, tmp_path):
    g = Graph()
    _sin_esperas(monkeypatch, g)
    fotos = [f for f in redes_auto.FRANJAS
             if "Instagram (foto)" in redes_auto.publicar_pieza(_pieza_ig(franja=f), tmp_path, _cuentas())[0]]
    assert fotos == [redes_auto.IG_FRANJA_FOTO]
