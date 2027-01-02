"""Pedile un caso a Olfita (casos.html): qué manda la página y que no se escape ningún dato."""
import hashlib
import json
import re
from pathlib import Path

from test_salidas import RAIZ, navegador, planilla  # noqa: F401

WEB = Path(__file__).resolve().parent.parent / "web"
JS = (WEB / "casos.js").read_text(encoding="utf-8")
HTML = (WEB / "casos.html").read_text(encoding="utf-8")


def _caso(codigo, **kw):
    return {"id": f"caso-{codigo}", "celular": "595981000000", "acepto": "si", "producto": f"CASO {codigo} · Heladera", "origen": "casos-instagram", **kw}


def test_la_planilla_de_hoy_anota_los_casos_en_una_sola_lista_y_no_los_repite():
    d = planilla(_caso("K7Q4MA", nombre="Ana"), _caso("K7Q4MA", nombre="Ana"), _caso("ACDEFG"))
    assert d["estados"] == ["ok"] * 3 and list(d["hojas"]) == ["Registros"]
    assert [f[6] for f in d["hojas"]["Registros"][1:]] == ["CASO K7Q4MA · Heladera", "CASO ACDEFG · Heladera"]


def test_lo_publicado_no_lleva_datos_de_la_persona():
    j = json.loads((WEB / "casos.json").read_text(encoding="utf-8"))
    assert set(j) == {"cupo", "cuando", "casos"}
    for codigo, c in j["casos"].items():
        assert re.fullmatch(r"[A-Z0-9]{6}", codigo) and set(c) == {"producto", "video"}


def test_avisa_que_va_el_nombre_de_pila_y_aceptacion_a_la_vista():
    assert "solo con tu nombre de pila" in HTML and "checkbox" not in HTML and "permiso.checked" not in JS
    assert "Al tocar el botón aceptás" in HTML and "/privacidad.html" in HTML and 'name="web"' in HTML


def test_una_copia_de_prueba_no_escribe_en_la_planilla():
    assert "if (PRUEBA) return;" in JS and "location.origin !== CFG.SITIO_URL" in JS


def test_los_archivos_propios_llevan_su_marca():
    """casos.js y casos.css no entran en version_web.py: así, tocarlos no cambia la portada ni las fichas."""
    for n in ("casos.js", "casos.css"):
        assert f"{n}?c={hashlib.sha256((WEB / n).read_bytes()).hexdigest()[:8]}" in HTML, f"poner la marca nueva de {n} en casos.html"


def test_a_los_casos_se_llega_solo_desde_las_redes():
    for n in ("index.html", "visto.html", "app.js"):
        assert "/casos" not in (WEB / n).read_text(encoding="utf-8"), n


def test_el_usuario_de_instagram_va_en_su_columna():
    d = planilla(_caso("K7Q4MA", nombre="Ana", usuario="@ana.perez"), _caso("ACDEFG"))
    h = d["hojas"]["Registros"]
    assert h[0][10:] == ["ID", "Usuario de redes"] and [f[10:] for f in h[1:]] == [["caso-K7Q4MA", "ana.perez", ""], ["caso-ACDEFG", "", ""]]
    assert 'name="usuario"' in HTML and "(opcional)" in HTML and "etiquetarte" in HTML


def test_la_planilla_cuenta_los_pasos_del_formulario_aparte():
    paso = lambda p: {"tipo": "paso", "paso": p, "origen": "casos"}  # noqa: E731
    d = planilla(paso("visita"), paso("caso-producto"), paso("caso-boton"), paso("caso-aviso-celular"), paso("caso-boton"), paso("caso-otro"))
    assert d["estados"] == ["ok"] * 5 + ["ignorado"]
    assert d["hojas"]["Embudo"][1:] == [["2027-01-05", "casos", 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]]
    h = d["hojas"]["Formulario de casos"]
    assert len(h[0]) == 10 and h[1:] == [["2027-01-05", "casos", 1, 0, 0, 2, 0, 0, 1, 0]]


def test_el_aviso_sale_junto_al_campo_y_se_cuenta_sin_datos(navegador):  # noqa: F811
    """En un celular con el teclado abierto (400 px a la vista): sin nombre, con el celular mal, sin conexión y al final bien."""
    import mimetypes
    from urllib.parse import parse_qsl, urlparse
    mandados, cortado = [], [True]

    def servir(ruta):
        q, u = ruta.request, urlparse(ruta.request.url)
        if q.method == "POST":  # nada llega a la planilla de verdad
            d = dict(parse_qsl(q.post_data or ""))
            mandados.append(d)
            if "tipo" not in d and cortado[0]:
                return ruta.abort()
            return ruta.fulfill(status=200, body='{"estado":"ok"}', headers={"Access-Control-Allow-Origin": "*"})
        f = RAIZ / "web" / ("casos.html" if u.path == "/casos" else u.path.lstrip("/"))
        if u.hostname != "chetekcompara.com" or not f.is_file():
            return ruta.fulfill(status=404, body="")
        ruta.fulfill(status=200, body=f.read_bytes(), content_type="text/javascript" if f.suffix == ".js" else mimetypes.guess_type(f.name)[0] or "text/plain")

    ctx = navegador.new_context(user_agent="Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile Safari/537.36", viewport={"width": 360, "height": 400})
    ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', { get: () => false });")
    ctx.route("**/*", servir)
    pag = ctx.new_page()
    pag.goto("https://chetekcompara.com/casos?ref=instagram")

    def aviso(campo, texto):
        pag.click("#enviar")
        pag.wait_for_function("t => document.getElementById('err').textContent.includes(t)", arg=texto)
        a, c = pag.locator("#err").bounding_box(), pag.locator(f"[name={campo}]").bounding_box()
        assert c["y"] >= 0 and 0 < a["y"] - (c["y"] + c["height"]) < 30 and a["y"] + a["height"] <= 400
        assert pag.locator("[aria-invalid]").get_attribute("name") == campo

    aviso("producto", "Escribí qué producto")
    pag.fill("[name=producto]", "Heladera")
    assert pag.locator("#err").text_content() == "" and pag.locator("[aria-invalid]").count() == 0
    aviso("nombre", "Escribí tu nombre")
    pag.fill("[name=nombre]", "Ana")
    pag.fill("[name=celular]", "0981 12345")
    aviso("celular", "Revisá el celular")
    pag.fill("[name=celular]", "0981 000 000")
    pag.click("#enviar")
    pag.wait_for_function("document.getElementById('err').textContent.includes('conexión')")
    assert pag.locator("#err").bounding_box()["y"] < pag.locator("#enviar").bounding_box()["y"]
    cortado[0] = False
    pag.click("#enviar")
    pag.wait_for_selector("#listo:not([hidden])")
    pag.wait_for_timeout(200)
    ctx.close()
    pasos = [d for d in mandados if d.get("tipo") == "paso"]
    assert all(set(d) == {"tipo", "paso", "origen"} and d["origen"] == "casos-instagram" for d in pasos)
    assert [d["paso"] for d in pasos] == ["visita", "formulario", "caso-boton", "caso-aviso-producto", "caso-producto", "caso-aviso-nombre", "caso-nombre",
                                          "caso-celular", "caso-aviso-celular", "caso-aviso-conexion", "envio"]
