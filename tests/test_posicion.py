"""Dónde queda la página al cerrar la revelación, y que cada producto se destape con un toque: medido en un navegador de verdad. Sin playwright o sin navegador, se saltea.
Para correrla: pip install playwright (usa el Edge o el Chrome ya instalado)."""
import mimetypes
from pathlib import Path
from urllib.parse import urlparse

import pytest

api = pytest.importorskip("playwright.sync_api")
WEB = Path(__file__).resolve().parent.parent / "web"
TIENDAS = ["alex", "bristol", "electromax", "gonzalezgimenez", "hogarfeliz", "nissei", "olier", "pits", "tupi", "visuar"]
CSV = "grupo,producto,categoria,tienda,titulo_tienda,contado,precio_lista,plan_cuota_mas_baja,total_financiado,recargo_pct,url,tipo_cuotas,bancos_cuotas,imagen,en_stock,aviso\n"
for g, nombre in enumerate(["Samsung A17 128GB", "Aire Tokyo Split 12000 BTU", "TV Tokyo 32 HD", "Heladera Whirlpool WRM46MK"], 1):
    for i, t in enumerate(TIENDAS):
        CSV += f"{g},{nombre},celulares,{t},x,{1000000 + i * 40000},,18 x Gs. {99000 - i * 1000},{18 * (99000 - i * 1000)},,https://x.test/{i},propia,,,1,\n"
MEDIR = "[scrollY, document.getElementById('todas').getBoundingClientRect().top, document.getElementById('todas').open]"


def servir(ruta):
    u = urlparse(ruta.request.url)
    if u.hostname != "chetek.test":  # nada sale a internet: la planilla contesta que sí y lo demás no existe
        return ruta.fulfill(status=200, body='{"estado":"ok"}', headers={"content-type": "application/json", "access-control-allow-origin": "*"}) if ruta.request.method == "POST" else ruta.abort()
    if u.path.endswith("comparacion.csv"):
        return ruta.fulfill(status=200, body=CSV, content_type="text/csv")
    f = WEB / ("index.html" if u.path == "/" else u.path.lstrip("/"))
    if not f.is_file():
        return ruta.fulfill(status=404, body="")
    ruta.fulfill(status=200, body=f.read_bytes(), content_type="text/javascript" if f.suffix == ".js" else mimetypes.guess_type(f.name)[0] or "text/plain")


@pytest.fixture(scope="module")
def navegador():
    with api.sync_playwright() as pw:
        for canal in ("msedge", "chrome"):
            try:
                n = pw.chromium.launch(channel=canal)
                break
            except api.Error:
                n = None
        if not n:
            pytest.skip("hace falta Edge o Chrome")
        yield n
        n.close()


@pytest.mark.parametrize("como", ["lista", "atras", "esc"])
@pytest.mark.parametrize("desde", ["arriba", "abajo"])
@pytest.mark.parametrize("registrada", [False, True])
@pytest.mark.parametrize("tamano", [(1536, 702), (390, 664)])
def test_donde_queda_la_pagina(navegador, tamano, registrada, desde, como):
    c = navegador.new_context(base_url="https://chetek.test", viewport={"width": tamano[0], "height": tamano[1]})
    c.route("**/*", servir)
    if registrada:
        c.add_init_script("""localStorage.setItem('chetek_registro_v1', '{"t":1,"cel":""}')""")
    pg = c.new_page()
    pg.goto("/")
    boton = "#elige [data-como=cuotas]" if registrada else "#ver"  # sin registro, un solo botón: "Mostrar precio y tienda"
    pg.wait_for_selector(boton)
    if desde == "abajo":
        pg.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
    pg.evaluate("s => document.querySelector(s).click()", boton)
    if not registrada:
        pg.fill("[name=nombre]", "Prueba Local")
        pg.fill("[name=celular]", "0981123456")
        pg.click("#enviar")
    pg.wait_for_selector(".rev:not(.anda) [data-b=tiendas]")
    pg.wait_for_timeout(1000)  # la página de abajo termina de moverse
    antes = pg.evaluate("scrollY")
    if como == "lista":
        pg.click("[data-b=tiendas]")
    elif como == "atras":
        pg.go_back()
    else:
        pg.keyboard.press("Escape")
    pg.wait_for_selector(".rev", state="detached")
    pg.wait_for_timeout(1500)
    y, lista, abierta = pg.evaluate(MEDIR)
    if como == "lista":
        assert abierta and -2 <= lista <= 60, f"la lista quedó a {lista} px del borde de arriba"
    else:
        assert abs(y - antes) <= 2, f"estaba en {antes} y quedó en {y}"
    assert pg.evaluate("history.scrollRestoration") == "auto"
    c.close()


def test_cada_producto_se_destapa_con_un_toque(navegador):
    c = navegador.new_context(base_url="https://chetek.test", viewport={"width": 390, "height": 664})
    enviado = []
    c.route("**/*", lambda r: (r.request.method == "POST" and enviado.append(r.request.post_data or ""), servir(r)))
    c.add_init_script("""localStorage.setItem('chetek_registro_v1', '{"t":1,"cel":"595981000000"}'); Object.defineProperty(navigator, 'webdriver', { get: () => false })""")
    pg = c.new_page()
    tapado = lambda: pg.locator("#caso .tapa").count() > 0 and pg.locator("#lista a").count() == 0 and pg.is_visible("#elige")
    abierto = lambda: pg.locator("#caso .tapa").count() == 0 and pg.locator("#lista a").count() == 10 and not pg.is_visible("#elige")

    def ir(nombre):
        pg.fill("#q", nombre)
        pg.click("#sug a >> nth=0")
        pg.wait_for_selector(".rastreo", state="detached")

    def destapar(como):
        pg.click(f"#elige [data-como={como}]")
        assert not pg.is_visible("#modal")  # nunca pide los datos de nuevo
        pg.wait_for_selector(".rev:not(.anda)")
        pg.keyboard.press("Escape")
        pg.wait_for_selector(".rev", state="detached")

    pg.goto("/")
    for nombre, como in (("Samsung A17", "cuotas"), ("Heladera Whirlpool", "contado")):
        ir(nombre)
        assert tapado() and "Alex" not in pg.inner_html("#caso") and "1.000.000" not in pg.inner_html("#caso")
        destapar(como)
        assert abierto()
    ir("Samsung A17")  # vuelve al primero: sigue abierto, con la lista
    assert abierto() and pg.is_visible("#lista")
    pg.reload()
    pg.wait_for_selector("#lista a")
    assert abierto()
    assert "cuotas" not in " ".join(enviado) and "destapado" not in " ".join(enviado)
    # cuando cambia la recolección se vuelve a tapar
    pg.evaluate("""() => { const d = JSON.parse(localStorage.chetek_destapados_v1); d.f = "2020-01-01"; localStorage.chetek_destapados_v1 = JSON.stringify(d); }""")
    pg.reload()
    pg.wait_for_selector("#elige [data-como=cuotas]")
    assert tapado()
    c.close()
