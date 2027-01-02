"""Diseño nuevo (23/12/2026): la portada, las páginas de producto y "¿Lo viste en redes?" comparten las mismas partes."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
from paginas_producto import PLANTILLA, partes_portada  # noqa: E402

WEB = RAIZ / "web"
APP = (WEB / "app.js").read_text(encoding="utf-8")


def _ids(html):
    html = re.sub(r"<svg.*?</svg>", "", html, flags=re.S)  # el dibujo de Olfita solo va en la portada
    return re.findall(r'\bid="(\w+)"', html)


def test_las_partes_que_usa_la_pagina_de_producto_existen():
    partes = partes_portada()
    assert set(partes) == {"lema", "cuerpo", "mas", "fin", "registro"}
    pagina = PLANTILLA.read_text(encoding="utf-8")
    for nombre, html in partes.items():
        assert f"${{{nombre}}}" in pagina
        pagina = pagina.replace(f"${{{nombre}}}", html)
    portada = (WEB / "index.html").read_text(encoding="utf-8")
    assert set(_ids(portada)) == set(_ids(pagina))
    assert len(_ids(pagina)) == len(set(_ids(pagina)))


def test_visto_tiene_lo_que_usa_el_registro_y_la_busqueda():
    html = (WEB / "visto.html").read_text(encoding="utf-8")
    assert {"q", "sug", "cats", "grilla", "masb", "nota", "titulo", "fecha", "modal", "form"} <= set(_ids(html))


def test_registro_celular_trampa_y_aceptacion():
    form = partes_portada()["registro"]
    for campo in ("nombre", "celular", "web", "gtoken"):
        assert f'name="{campo}"' in form
    assert "Al tocar el botón aceptás" in form and "/privacidad.html" in form and "checkbox" not in form


def test_lo_publicado_en_redes_esta_bien_escrito():
    for x in json.loads((WEB / "visto.json").read_text(encoding="utf-8")):
        datetime.strptime(x["desde"], "%Y-%m-%dT%H:%M")
        assert x["productos"] and all(re.fullmatch(r"[a-z0-9-]+", s) for s in x["productos"])


def test_chequear_un_precio_es_solo_para_registrados():
    assert '$("ya").hidden = !ve' in APP and "if (!seVe(P)) return;" in APP


def test_olfita_es_la_misma_inspectora_en_todos_lados():
    portada = (WEB / "index.html").read_text(encoding="utf-8")
    assert "<h1>Soy Olfita, <span>inspectora de precios</span></h1>" in portada and "¿Qué te busco?" in portada
    assert "precios en Paraguay" in portada.split("</title>")[0]  # lo que lee Google sigue hablando de precios
    for texto in (portada, PLANTILLA.read_text(encoding="utf-8"), APP, (WEB / "caso.js").read_text(encoding="utf-8"), (WEB / "visto.html").read_text(encoding="utf-8")):
        assert "/img/inspectora-" in texto and "/img/olfita-" not in texto
        for img in re.findall(r"/img/(inspectora-\w+\.svg)", texto):
            assert (WEB / "img" / img).is_file()


def _funcion(nombre):
    ini = APP.index(f"  function {nombre}(")
    return APP[ini:APP.index("\n  }\n", ini)]


def test_la_espera_no_delata_la_tienda():
    espera = _funcion("esperar")
    assert '${"<i></i>".repeat(n)}' in espera  # etiquetas iguales, sin datos
    assert '.sort((a, b) => a.localeCompare(b, "es"))' in espera and "nombres.length > 2" in espera
    assert not re.search(r"monto|contado|cuotaGancho|mejor|url", espera)
    assert re.search(r"\? 3500 : 2000", espera)


def test_la_espera_es_solo_para_quien_pide_y_dice_la_verdad():
    assert APP.count("olfatear(p, true)") == 1 and "olfatear(p, true)" in _funcion("elegir")
    assert "if (quieto ||" in _funcion("olfatear")
    dicho = _funcion("loRevisado")
    assert "tupi" in dicho and "ATRASADAS" in dicho
    assert not re.search(r"en vivo|tiempo real|ahora mismo|buscando", _funcion("esperar") + dicho, re.I)


def test_la_pregunta_no_recomienda_no_da_pistas_y_no_se_guarda():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert re.findall(r'<button class="bt" type="button" data-como="(\w+)">', html) == ["cuotas", "contado"]
    assert "const sePregunta = (p) => p.conStock && !p.unica && !!p.cuotaGancho && !deAnuncio(p);" in APP  # no mira si gana la misma tienda
    enviado = APP[APP.index("const datos = new URLSearchParams"):APP.index("try {", APP.index("const datos = new URLSearchParams"))]
    assert "ELEGIDO" not in enviado and "ELEGIDO" not in _funcion("anotarVista") and "ELEGIDO" not in _funcion("contarPaso")


def test_el_aviso_y_el_formulario_piden_lo_mismo():
    portada = (WEB / "index.html").read_text(encoding="utf-8")
    assert "<b>Gratis.</b> La primera vez te pido nombre y celular." in portada and '$("gratis").hidden = reg;' in APP
    for html in (portada, (WEB / "visto.html").read_text(encoding="utf-8")):
        assert "<b>Es gratis.</b> Dejame tu nombre y celular una sola vez." in html
        assert re.findall(r"<label[^>]*>([^<]+)<", html) == ["Nombre", "Celular"]
        assert 'aria-describedby="para"' in html and "ofrecerte servicios. No se lo pasamos a las tiendas sin tu permiso." in html
        assert html.index('id="para"') < html.index('class="acepta"') and "que te ofrezcan servicios" in html


def test_la_diferencia_aclara_entre_cuales_tiendas():
    f = _funcion("entreCuales")
    assert "n === total" in f and "tiendas con stock" in f and "de las ${total} tiendas" in f
    assert "${entreCuales(p)} hay" in _funcion("etiqueta")


def test_detras_de_la_revelacion_no_asoma_la_pagina():
    css, js = ((WEB / n).read_text(encoding="utf-8") for n in ("chetek.css", "caso.js"))
    assert "html.con-rev,.con-rev body{background:var(--sol)}" in css
    assert ".con-rev body>:not(.rev){visibility:hidden}" in css
    assert re.search(r"\.rev\.anda\{[^}]*background:var\(--sol\) ", css)  # Safari toma el color de fondo para sus barras
    assert 'raiz.classList.remove("con-rev", "con-caso"); borde.remove();' in js


def test_la_cantidad_de_tiendas_y_sus_nombres_son_los_que_se_leen():
    from chetek.tiendas import TIENDAS
    nombres = {t["nombre"] for t in TIENDAS.values()}
    for pagina in ("index.html", "visto.html", "casos.html"):
        html = (WEB / pagina).read_text(encoding="utf-8")
        lista = re.split(r", | y ", re.search(r"Comparamos: (.*?)\.</?", html).group(1))
        assert set(lista) == nombres and lista == sorted(lista, key=lambda n: n.lower().replace("é", "e").replace("ñ", "n"))
        assert f"los precios de {len(nombres)} tiendas" in html
    # Ninguna página (tampoco /olfita/) puede quedar con otro número: lo pone herramientas/version_web.py
    from herramientas.version_web import con_tiendas, paginas
    for f in paginas():
        html = f.read_text(encoding="utf-8")
        assert con_tiendas(html, list(nombres)) == html, f"{f.name}: correr herramientas/version_web.py"
    assert con_tiendas("Comparamos 28 tiendas de Paraguay", ["A", "B"]) == "Comparamos 2 tiendas de Paraguay"


def test_el_boton_de_olfita_sale_solo_si_contesta():
    """Escondido de fábrica: lo muestra app.js si el programa dice que está abierto. El mensaje es el permiso que lee olfita/."""
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert re.search(r'id="olf"[^>]*hidden', html) and re.search(r'id="olfa"[^>]*hidden', html)
    # El botón que muestra el precio va primero; el de Olfita, debajo y chico (Stefan, 1/1/2027).
    assert html.index('id="ver"') < html.index('id="olfa"') < html.index('id="luces"') < html.index('id="fijo"') < html.index('id="olf"') and 'class="bt olf"' not in html
    assert "let OLFITA = false;" in APP and "OLFITA = d.abierto === true" in APP
    assert "Acepto la política de privacidad: chetekcompara.com/privacidad" in APP
    cfg = (WEB / "config.js").read_text(encoding="utf-8")
    assert re.search(r'OLFITA_WSP: "(5959\d{8})?"', cfg)
    # La versión que se anota con cada registro es la que está publicada.
    v = re.search(r"Versión (\d+)", (WEB / "privacidad.html").read_text(encoding="utf-8"))[1]
    for f in ("app.js", "casos.js"):
        assert f'politica: "v{v}-' in (WEB / f).read_text(encoding="utf-8"), f
