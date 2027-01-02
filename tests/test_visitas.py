"""Contador de visitas (1/1/2027): personas por día y hasta dónde llegan. Qué manda la página y qué suma la planilla."""
from test_salidas import CSV, RAIZ, navegador, planilla  # noqa: F401

import pytest


def _per(**kw):
    return {"tipo": "persona", "origen": "evidencia9-facebook", "registrada": "no", "nueva": "si", "semana": "si", "mes": "si", **kw}


def test_la_planilla_suma_personas_sin_guardar_quien_es():
    d = planilla(_per(), _per(nueva="no", mes="no"), _per(nueva="no", semana="no", mes="no"), _per(registrada="si", nueva="no"))
    assert d["estados"] == ["ok"] * 4 and list(d["hojas"]) == ["Personas"]
    assert d["hojas"]["Personas"][1:] == [["2027-01-05", "evidencia9-facebook", "No", 3, 1, 2, 1], ["2027-01-05", "evidencia9-facebook", "Sí", 1, 0, 1, 1]]


def test_la_planilla_ignora_personas_mal_armadas():
    d = planilla(_per(nueva="99"), _per(registrada="constructor"), {"tipo": "persona"})
    assert set(d["estados"]) == {"ignorado"} and d["hojas"] == {}


def test_los_pasos_nuevos_van_al_final():
    paso = lambda p: {"tipo": "paso", "paso": p, "origen": "ig"}  # noqa: E731
    d = planilla(*map(paso, ["visita", "toco", "busco", "precio", "olfita", "formulario", "precio", "revelacion"]))
    assert d["estados"] == ["ok"] * 7 + ["ignorado"]
    assert d["hojas"]["Embudo"][0][:5] == ["Fecha", "Llegó desde", "Entraron", "Abrieron el formulario", "Enviaron el formulario"]
    assert d["hojas"]["Embudo"][1] == ["2027-01-05", "ig", 1, 1, 0, 1, 1, 2, 1]


@pytest.fixture
def abrir(navegador):  # noqa: F811
    """Una página de Chetek con la planilla falsa. Devuelve (página, lista de lo mandado, contexto)."""
    import mimetypes
    from urllib.parse import parse_qsl, urlparse
    abiertos = []

    def _abrir(consulta="", guardado=None, sitio="https://chetekcompara.com", agente="Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile Safari/537.36"):
        mandados = []

        def servir(ruta):
            q, u = ruta.request, urlparse(ruta.request.url)
            if q.method == "POST":
                mandados.append(dict(parse_qsl(q.post_data or "")))
                return ruta.fulfill(status=200, body='{"estado":"ok"}')
            if u.path == "/estado":
                return ruta.fulfill(status=200, body='{"abierto":true}', content_type="application/json", headers={"Access-Control-Allow-Origin": "*"})
            if u.path.endswith("comparacion.csv"):
                return ruta.fulfill(status=200, body=CSV, content_type="text/csv")
            f = RAIZ / "web" / ("index.html" if u.path == "/" else u.path.lstrip("/"))
            if u.hostname != urlparse(sitio).hostname or not f.is_file():
                return ruta.fulfill(status=404, body="")
            ruta.fulfill(status=200, body=f.read_bytes(), content_type="text/javascript" if f.suffix == ".js" else mimetypes.guess_type(f.name)[0] or "text/plain")

        ctx = navegador.new_context(user_agent=agente, viewport={"width": 390, "height": 800})
        abiertos.append(ctx)
        ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', { get: () => false });")
        if guardado:
            ctx.add_init_script("if (!localStorage.getItem('puesto')) { localStorage.setItem('puesto', '1');"
                                + "".join(f"localStorage.setItem({k!r}, {v!r});" for k, v in guardado.items()) + "}")
        ctx.route("**/*", servir)
        pag = ctx.new_page()
        pag.goto(f"{sitio}/{consulta}")
        pag.wait_for_selector("#cajas .cj")
        return pag, mandados, ctx
    yield _abrir
    for c in abiertos:
        c.close()


def _pasos(m):
    return [x["paso"] for x in m if x["tipo"] == "paso"]


def _personas(m):
    return [x for x in m if x["tipo"] == "persona"]


def _hoy(pag, dias=0):
    return pag.evaluate("(d) => new Date(Date.now() - 3 * 36e5 - d * 864e5).toISOString().slice(0, 10)", dias)


def test_el_recorrido_completo_en_orden_y_sin_producto(abrir):
    pag, m, _ = abrir("?ref=evidencia9-facebook")
    pag.mouse.wheel(0, 50)
    pag.wait_for_timeout(2500)
    assert _pasos(m) == ["visita", "toco"]  # el ejemplo de la portada no cuenta como precio visto
    pag.fill("#q", "Samsung A17")
    pag.click("#sug a >> nth=0")
    pag.wait_for_selector(".rastreo", state="detached")
    pag.wait_for_timeout(2500)
    assert _pasos(m) == ["visita", "toco", "busco", "precio"]
    pag.evaluate("document.getElementById('olf').removeAttribute('href')")  # sin salir a WhatsApp
    pag.click("#olf")
    pag.click("#ver")
    pag.wait_for_timeout(200)
    assert _pasos(m) == ["visita", "toco", "busco", "precio", "olfita", "formulario"]
    assert len(_personas(m)) == 1 and "Samsung" not in str([x for x in m if x["tipo"] != "interes"])
    assert {x["origen"] for x in m if x["tipo"] != "interes"} == {"evidencia9-facebook"}


def test_llegar_directo_a_un_producto_cuenta_el_precio_recien_cuando_toca(abrir):
    pag, m, _ = abrir("?q=Samsung+A17+128GB")
    pag.wait_for_timeout(3500)
    assert _pasos(m) == []  # menos de 5 segundos y sin tocar nada: todavía no entró
    pag.wait_for_timeout(3000)
    assert _pasos(m) == ["visita"] and not _personas(m)  # quieto: puede ser un robot que abre el enlace recién publicado
    pag.evaluate("dispatchEvent(new WheelEvent('wheel'))")  # un gesto fabricado por un programa tampoco cuenta
    pag.wait_for_timeout(1000)
    assert _pasos(m) == ["visita"]
    pag.mouse.wheel(0, 10)
    pag.wait_for_timeout(1500)
    assert _pasos(m) == ["visita", "toco", "precio"] and len(_personas(m)) == 1


def test_la_misma_persona_cuenta_una_vez_por_dia(abrir):
    pag, m, ctx = abrir()
    pag.mouse.wheel(0, 50)
    pag.wait_for_timeout(200)
    otra = ctx.new_page()  # otra pestaña: otra visita, la misma persona
    otra.goto("https://chetekcompara.com/")
    otra.wait_for_selector("#cajas .cj")
    otra.mouse.wheel(0, 50)
    otra.wait_for_timeout(300)
    assert _pasos(m) == ["visita", "toco"] * 2
    assert _personas(m) == [{"tipo": "persona", "origen": "directo", "registrada": "no", "nueva": "si", "semana": "si", "mes": "si"}]
    assert pag.evaluate("localStorage.getItem('chetek_ultima_visita')") == _hoy(pag)


@pytest.mark.parametrize("dias", [1, 40])
def test_quien_vuelve(abrir, dias):
    from datetime import date, datetime, timedelta, timezone
    hoy = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
    u: date = hoy - timedelta(days=dias)
    pag, m, _ = abrir(guardado={"chetek_ultima_visita": u.isoformat()})
    pag.mouse.wheel(0, 50)
    pag.wait_for_timeout(300)
    sino = lambda x: "si" if x else "no"  # noqa: E731
    p, = _personas(m)
    assert (p["nueva"], p["semana"], p["mes"]) == ("no", sino(u < hoy - timedelta(days=hoy.weekday())), sino((u.year, u.month) != (hoy.year, hoy.month)))


def test_quien_ya_se_registro_cuenta_como_persona_y_no_en_los_pasos(abrir):
    pag, m, _ = abrir(guardado={"chetek_registro_v1": '{"t":1,"cel":""}'})
    pag.mouse.wheel(0, 50)
    pag.wait_for_timeout(300)
    p, = _personas(m)
    assert p["registrada"] == "si" and p["nueva"] == "no" and _pasos(m) == []


@pytest.mark.parametrize("donde", [{"consulta": "?equipo=1"}, {"sitio": "https://prueba.chetek.pages.dev"}, {"agente": "facebookexternalhit/1.1"}])
def test_no_cuenta_al_equipo_ni_copias_ni_robots(abrir, donde):
    pag, m, _ = abrir(**donde)
    pag.mouse.wheel(0, 50)
    pag.fill("#q", "Samsung A17")
    pag.click("#sug a >> nth=0")
    pag.wait_for_timeout(300)
    assert m == [] and pag.evaluate("localStorage.getItem('chetek_ultima_visita')") is None


def test_la_politica_cuenta_lo_que_queda_en_el_telefono():
    t = (RAIZ / "web" / "privacidad.html").read_text(encoding="utf-8")
    assert "la fecha de tu última visita" in t and "cuántas vuelven" in t and "Versión 16" in t
    for f in ("app.js", "casos.js"):
        assert "v16-2027-01" in (RAIZ / "web" / f).read_text(encoding="utf-8")


def _int(clase="busqueda", detalle="heladera", **kw):
    return {"tipo": "interes", "clase": clase, "detalle": detalle, "categoria": "", **kw}


def _interes(m):
    return [(x["clase"], x["detalle"], x.get("categoria", "")) for x in m if x["tipo"] == "interes"]


def test_la_planilla_suma_lo_que_se_busca_y_se_mira():
    d = planilla(_int(), _int(), _int("sin-resultado", "ps5"), _int("producto", "Samsung A17 128GB", categoria="celulares"), _int("filtro", "Precio: Cuota por mes, hasta Gs. 1.000.000", categoria="celulares"))
    assert d["estados"] == ["ok"] * 5 and d["hojas"]["Qué buscan"][0] == ["Fecha", "Qué", "Detalle", "Categoría", "Veces"]
    assert d["hojas"]["Qué buscan"][1:] == [["2027-01-05", "Búsqueda", "heladera", "", 2], ["2027-01-05", "Sin resultado", "ps5", "", 1],
                                            ["2027-01-05", "Producto", "Samsung A17 128GB", "celulares", 1],
                                            ["2027-01-05", "Filtro", "Precio: Cuota por mes, hasta Gs. 1.000.000", "celulares", 1]]


def test_la_planilla_no_guarda_lo_que_parece_un_dato_ni_lo_desconocido():
    d = planilla(*[_int(detalle=x) for x in ("0981 123 456", "4.567.890", "ana@correo.com", "www.algo", "=1+1", "")], _int("constructor"), _int("producto", "X", categoria="perfumes"))
    assert set(d["estados"]) == {"ignorado"} and d["hojas"] == {}


def test_que_se_busca_y_que_se_mira_sin_nada_de_la_persona(abrir):
    pag, m, _ = abrir("?ref=evidencia9-facebook", guardado={"chetek_registro_v1": '{"t":1,"cel":"595981000000"}'})
    pag.wait_for_timeout(600)
    for q in ("Samsung", "samsung ", "Nave Espacial", "0981 123 456", "ana@correo.com", "Juan Perez", "4.567.890"):
        pag.fill("#q", q)
        pag.press("#q", "Enter")
        pag.wait_for_timeout(150)
    assert _interes(m) == [("busqueda", "samsung", ""), ("sin-resultado", "nave espacial", "")]
    pag.click("#cats button >> nth=0")
    pag.fill("#q", "Samsung A17")
    pag.click("#sug a >> nth=0")
    pag.wait_for_timeout(200)
    assert _interes(m)[2:] == [("categoria", "celulares", "celulares"), ("busqueda", "samsung a17", ""), ("producto", "Samsung A17 128GB", "celulares")]
    for x in m:
        if x["tipo"] == "interes":
            assert set(x) <= {"tipo", "clase", "detalle", "categoria"}


def test_escribir_sin_apretar_enter_y_no_encontrar_nada_cuenta(abrir):
    pag, m, _ = abrir()
    pag.wait_for_timeout(600)
    pag.click("#q")
    pag.keyboard.type("nave espacial", delay=20)
    pag.wait_for_timeout(2400)
    assert _interes(m) == [("sin-resultado", "nave espacial", "")]


def test_llegar_directo_a_un_producto_lo_cuenta_recien_al_tocar(abrir):
    pag, m, _ = abrir("?q=Samsung+A17+128GB")
    pag.wait_for_timeout(600)
    assert _interes(m) == []
    pag.mouse.wheel(0, 10)
    pag.wait_for_timeout(300)
    assert _interes(m) == [("producto", "Samsung A17 128GB", "celulares")]


def test_los_filtros_se_cuentan_con_su_nombre(abrir, monkeypatch):
    monkeypatch.setitem(globals(), "CSV", CSV.rstrip() + "\n" + "".join(
        f"{g},Motorola G{g} 128GB,celulares,{t},x,{c},,18 x Gs. {q},1782000,,https://x.test/{t}{g},propia,,,1,\n" for g in (5, 6, 7) for t, c, q in (("alex", 900000, 95000), ("tupi", 950000, 85000))))
    pag, m, _ = abrir()
    pag.wait_for_timeout(600)
    pag.mouse.wheel(0, 10)
    pag.click("#cats button >> nth=0")
    pag.click("#filtros [data-lista=marca]")
    pag.click(".hoja-f [data-v=motorola]")
    pag.click("#filtros [data-lista=orden]")
    pag.click(".hoja-f [data-v=barato]")
    pag.click("#filtros [data-lista=orden]")
    pag.click(".hoja-f [data-v=candado]")
    pag.wait_for_timeout(300)
    assert [d for c, d, _ in _interes(m) if c == "filtro"] == ["Marca: Motorola", "Orden: Menor cuota", "Orden: Menor contado (pide registro)"]


def test_la_mas_barata_de_cada_marca_cuenta_el_producto_y_el_plazo(abrir, monkeypatch):
    monkeypatch.setitem(globals(), "CSV", CSV.rstrip().replace("en_stock,aviso", "en_stock,aviso,planes") + "\n" + "".join(
        f"{i},{m} X{i} {256 if i == 9 else 128}GB,celulares,{t},{m} 4GB RAM {256 if i == 9 else 128}GB,{c},,{n} x Gs. {q},1782000,,https://x.test/{t}{i},propia,,,1,,{n}x{q}\n"
        for i, m in enumerate(("Motorola", "Xiaomi", "Honor", "Realme", "Oppo"), 5) for t, c, n, q in (("alex", 900000, 18, 95000), ("tupi", 950000, 12, 85000))))
    pag, m, _ = abrir()
    pag.wait_for_timeout(600)
    pag.click("#cats button >> nth=0")
    pag.click("#filtros [data-lista=tam]")
    pag.click(".hoja-f [data-v='128']")
    pag.wait_for_selector("#marcas a[data-id]")
    n = len(_interes(m))
    if True:
        pag.click("#marcas [data-plazo] >> nth=1")
        pag.wait_for_timeout(100)
        assert _interes(m)[n][1].startswith("Cada marca: ")
    pag.click("#marcas a[data-id] >> nth=0")
    pag.wait_for_timeout(200)
    assert _interes(m)[-1][0] == "producto" and "Tamaño: 128 GB" in str(_interes(m))


def test_la_politica_avisa_lo_que_se_busca():
    t = (RAIZ / "web" / "privacidad.html").read_text(encoding="utf-8")
    assert "qué palabras se escriben en el buscador" in t and "(no cuál)" not in t
