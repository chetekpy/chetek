"""Dónde queda la página al cerrar la revelación, medido en un navegador de verdad. Sin playwright o sin navegador, se saltea.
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
    pg.wait_for_selector("#elige [data-como=cuotas]")
    if desde == "abajo":
        pg.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
    pg.evaluate("document.querySelector('#elige [data-como=cuotas]').click()")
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
