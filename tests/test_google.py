"""Mejoras para Google (22/12/2026): iPhone con su nombre, un enlace a cada producto, página 404 y datos estructurados."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
sys.path.insert(0, str(RAIZ / "tests"))
from chetek.match import agrupar  # noqa: E402
from chetek.models import Oferta  # noqa: E402
from paginas_categoria import CATEGORIAS, MAX_PRODUCTOS, NOMBRE_GOOGLE  # noqa: E402
from paginas_producto import generar_paginas  # noqa: E402
from revisar_enlaces import sin_enlace  # noqa: E402
from test_paginas import CAB, _reporte  # noqa: E402

SITIO = "https://chetekcompara.com"


def _o(tienda, titulo, precio=5_000_000):
    return Oferta(tienda, titulo, titulo, f"https://{tienda}/{titulo}", precio)


def _nombres(*titulos):
    return [g.nombre for g in agrupar([_o(f"t{i}", t) for i, t in enumerate(titulos)])]


def _leer(base, *partes):
    return base.joinpath(*partes, "index.html").read_text(encoding="utf-8")


def _ld(html):
    return {d["@type"]: d for d in map(json.loads, re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S))}


# ---- iPhone ----
def test_celular_de_apple_se_llama_iphone_aunque_la_tienda_no_lo_diga():
    assert _nombres("Celular Apple iPhone 16 128GB", "CELULAR APPLE 16 128GB") == ["iPhone 16 128GB"]


def test_airpods_siguen_siendo_apple():
    assert _nombres("Apple AirPods Pro 2")[0].startswith("Auricular Apple")


def test_otras_marcas_no_cambian():
    assert _nombres("Celular Samsung Galaxy A17 128GB") == ["Samsung A17 128GB"]


def test_iphone_conserva_la_direccion_de_antes(tmp_path):
    _reporte(tmp_path, [("g1", "celulares", "Apple 16 128GB", "olier", 4, "", "1"), ("g1", "celulares", "Apple 16 128GB", "alex", 5, "", "1")])
    generar_paginas(tmp_path)
    _reporte(tmp_path, [("g1", "celulares", "iPhone 16 128GB", "olier", 4, "", "1"), ("g1", "celulares", "iPhone 16 128GB", "alex", 5, "", "1")])
    assert generar_paginas(tmp_path) == {"iPhone 16 128GB": "apple-16-128gb"}
    html = _leer(tmp_path, "p", "apple-16-128gb")
    assert "<title>iPhone 16 128GB: precio en Paraguay | Chetek</title>" in html
    assert '<h1 class="diz" id="nombre"><span class="sobre">iPhone 16 128GB, en 2 tiendas</span>' in html and "Apple" not in html
    assert generar_paginas(tmp_path) == {"iPhone 16 128GB": "apple-16-128gb"}  # la semana siguiente también


def test_iphone_nuevo_estrena_direccion_con_iphone(tmp_path):
    _reporte(tmp_path, [("g1", "celulares", "iPhone 19 256GB", "olier", 4, "", "1")])
    assert generar_paginas(tmp_path) == {"iPhone 19 256GB": "iphone-19-256gb"}


@pytest.mark.skipif(not shutil.which("node"), reason="hace falta node")
def test_buscador_encuentra_por_iphone_y_por_apple():
    js = """
    globalThis.window = {}; require(process.argv[1]);
    const cab = "grupo,categoria,producto,tienda,titulo_tienda,contado,precio_lista,plan_cuota_mas_baja,total_financiado,recargo_pct,planes,url,tipo_cuotas,bancos_cuotas,imagen,en_stock";
    const f = (g, c, p, t) => `${g},${c},${p},alex,${t},5,,,,,,u,,,,1`;
    const csv = [cab, f("g1", "celulares", "iPhone 16 128GB", "IPHONE 16 128GB"), f("g2", "celulares", "iPhone 17 256GB", "CELULAR APPLE 17 256GB"),
                 f("g3", "celulares", "Samsung A16 128GB", "SAMSUNG A16")].join("\\n");
    globalThis.fetch = async (u) => ({ ok: true, headers: { get: () => u.endsWith("json") ? "json" : "text/plain" }, text: async () => u.includes("comparacion") ? csv : "", json: async () => ({}) });
    window.ChetekDatos.cargarListas().then(({ prods }) => {
      const b = (q) => prods.filter((p) => q.split(" ").every((w) => p.texto.includes(w))).map((p) => p.nombre);
      const D = window.ChetekDatos;
      console.log(JSON.stringify([b("iphone 16"), b("apple 16"), b("iphone 17"), b("apple 17"),
        D.mismoNombre("Apple 16 128GB", "iPhone 16 128GB"), D.mismoNombre("Apple 16 128GB", "iPhone 16 256GB")]));
    });"""
    r = subprocess.run(["node", "-e", js, str(RAIZ / "web" / "datos.js")], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [["iPhone 16 128GB"], ["iPhone 16 128GB"], ["iPhone 17 256GB"], ["iPhone 17 256GB"], True, False]


# ---- un enlace a cada producto ----
def _muchos(tmp_path, n):
    _reporte(tmp_path, [(f"g{i}", "pequenos", f"Licuadora Modelo {i:03d}", t, 100_000 + i, "", "1") for i in range(n) for t in ("alex", "olier")])
    generar_paginas(tmp_path)


def test_ningun_producto_del_mapa_queda_sin_enlace(tmp_path):
    n = MAX_PRODUCTOS + 45
    _muchos(tmp_path, n)
    html = _leer(tmp_path, "precios", "pequenos")
    enlaces = re.findall(r'<a [^>]*href="(/p/[^"]+)"', html)
    assert len(enlaces) == len(set(enlaces)) == n  # todos, y ninguno repetido
    assert html.count('class="prod fila"') == MAX_PRODUCTOS  # las fichas grandes siguen siendo las mismas
    assert sin_enlace(tmp_path) == []


def test_revisar_enlaces_detecta_un_producto_suelto(tmp_path):
    _muchos(tmp_path, 3)
    pagina = tmp_path / "precios" / "pequenos" / "index.html"
    pagina.write_text(pagina.read_text(encoding="utf-8").replace("/p/licuadora-modelo-001/", "/"), encoding="utf-8")
    assert sin_enlace(tmp_path) == ["/p/licuadora-modelo-001/"]


def test_categoria_chica_no_lleva_lista_extra(tmp_path):
    _muchos(tmp_path, 3)
    assert "mas-prod" not in _leer(tmp_path, "precios", "pequenos")


# ---- nombres que la gente busca ----
def test_descripcion_y_enlaces_usan_el_nombre_que_se_busca(tmp_path):
    _reporte(tmp_path, [("g1", "aires", "Aire X", "alex", 9, "", "1"), ("g2", "pequenos", "Licuadora Y", "alex", 9, "", "1"),
                        ("g3", "motos", "Moto Z", "alex", 9, "", "1")])
    generar_paginas(tmp_path)
    for cat in ("aires", "pequenos", "motos"):
        html = _leer(tmp_path, "precios", cat)
        assert "Climatización" not in html and "Pequeños electro<" not in html and "Pequeños electro " not in html
    assert '<meta name="description" content="Aires acondicionados desde' in _leer(tmp_path, "precios", "aires")
    assert '<a href="/precios/pequenos/">Electrodomésticos</a>' in _leer(tmp_path, "precios", "motos")


# ---- datos estructurados ----
def test_migas_de_pan_visibles_y_en_datos(tmp_path):
    _reporte(tmp_path, [("g1", "aires", 'Aire "X" </script>', "alex", 900, "", "1")])
    (slug,) = generar_paginas(tmp_path).values()
    prod = _leer(tmp_path, "p", slug)
    assert _ld(prod)["BreadcrumbList"]["itemListElement"] == [
        {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{SITIO}/"},
        {"@type": "ListItem", "position": 2, "name": "Aires acondicionados", "item": f"{SITIO}/precios/aires/"},
        {"@type": "ListItem", "position": 3, "name": 'Aire "X" </script>'}]
    assert '<a href="/">Inicio</a> › <a href="/precios/aires/">Aires acondicionados</a>' in prod
    cat = _leer(tmp_path, "precios", "aires")
    assert [x["name"] for x in _ld(cat)["BreadcrumbList"]["itemListElement"]] == ["Inicio", "Aires acondicionados"]
    assert '<a href="/">Inicio</a> › ' in cat


def test_lista_de_productos_en_la_categoria(tmp_path):
    _muchos(tmp_path, MAX_PRODUCTOS + 5)
    html = _leer(tmp_path, "precios", "pequenos")
    lista = _ld(html)["ItemList"]["itemListElement"]
    fichas = re.findall(r'<a class="prod fila" href="([^"]+)"', html)
    assert [x["url"] for x in lista] == [SITIO + h for h in fichas]
    assert [x["position"] for x in lista] == list(range(1, MAX_PRODUCTOS + 1))


def _con_cuota(tmp_path, tipo):
    import csv
    (tmp_path / "reporte").mkdir(parents=True)
    with open(tmp_path / "reporte" / "comparacion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CAB)
        for tienda, contado in (("alex", 1_290_000), ("olier", 1_500_000)):
            w.writerow(["g1", "celulares", "Samsung A17", tienda, "A17", contado, "", "12 x Gs. 160.000", 1_920_000, "", "", "u", tipo, "", "", "1"])
    generar_paginas(tmp_path)
    return _leer(tmp_path, "p", "samsung-a17")


def test_precio_en_datos_solo_si_el_contado_ya_esta_a_la_vista(tmp_path):
    html = _con_cuota(tmp_path, "tarjeta")  # sin crédito propio, la página muestra "Desde Gs. 1.290.000 al contado"
    assert "Desde Gs. 1.290.000 al contado" in html
    assert _ld(html)["Product"] == {"@context": "https://schema.org", "@type": "Product", "name": "Samsung A17",
                                    "offers": {"@type": "AggregateOffer", "priceCurrency": "PYG", "lowPrice": 1290000}}


def test_el_contado_que_pide_registro_no_se_filtra(tmp_path):
    html = _con_cuota(tmp_path, "propia")
    assert "Product" not in _ld(html)
    assert "1290000" not in html and "1.290.000" not in html
    html = re.sub(r'<p class="pie">Comparamos: .*?</p>', "", html)  # la lista fija de las tiendas, igual en todas las páginas
    assert "alex" not in html.lower() and "olier" not in html.lower()


# ---- página 404 ----
def test_404_lleva_al_buscador_y_a_todas_las_categorias():
    html = (RAIZ / "web" / "404.html").read_text(encoding="utf-8")  # con este archivo Cloudflare Pages responde 404
    assert '<form class="buscador" action="/" method="get">' in html and 'name="q"' in html
    for c, (titulo, *_) in CATEGORIAS.items():
        assert f'<a href="/precios/{c}/">{NOMBRE_GOOGLE.get(c, titulo)}</a>' in html
    # Se ve desde cualquier carpeta: nada de rutas relativas
    assert not re.findall(r'(?:href|src|action)="(?!/|data:)', html)


def test_precios_a_secas_no_cae_en_404():
    """/cuotas/ redirige a /precios/, que no tiene página propia."""
    reglas = [l.split() for l in (RAIZ / "web" / "_redirects").read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    assert ["/precios/", "/", "302"] in reglas and ["/cuotas/*", "/precios/:splat", "301"] in reglas


def test_paginas_internas_van_a_la_portada_y_la_web_no_pierde_nada():
    """Las de uso interno no se abren desde la web, y ninguna regla tapa lo que la página necesita para andar."""
    import re

    reglas = [l.split() for l in (RAIZ / "web" / "_redirects").read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    patrones = [re.compile("".join(".*" if t == "*" else "[^/]+" if t.startswith(":") else re.escape(t)
                                   for t in re.split(r"(\*|:[a-z]+)", r[0]))) for r in reglas]
    va = lambda u: any(p.fullmatch(u) for p in patrones)
    for u in ("/tupi-boton", "/tupi-boton.html", "/chacomer-boton", "/chacomer-boton.html", "/redes", "/redes/", "/redes.html",
              "/reporte/comparacion", "/reporte/comparacion.html", "/reporte/no-reconocidos.csv", "/reporte/chacomer-enlaces.csv",
              "/historial/2026-12-22.csv", "/tupi/precios.csv", "/redes/estado.json", "/redes/2026-12-03/dia.json"):
        assert va(u), u
    for u in ("/", "/olfita/", "/reporte/comparacion.csv", "/reporte/exclusivas.csv", "/reporte/info.json", "/p/indice.json", "/p/samsung-a17/",
              "/p/sitemap.xml", "/precios/heladeras/", "/visto", "/visto.json", "/privacidad", "/app.js", "/datos.js", "/foto",
              "/img/lupi.webp", "/m/cuota/og.jpg", "/redes/2026-12-03/10-enlace/ig.jpg", "/robots.txt"):
        assert not va(u), u
    assert "tupi" not in (RAIZ / "web" / "robots.txt").read_text(encoding="utf-8")
