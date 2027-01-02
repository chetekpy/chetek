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
REG = (WEB / "registro.js").read_text(encoding="utf-8")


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
    assert {"q", "sug", "cats", "grilla", "masb", "nota", "titulo", "fecha", "modal"} <= set(_ids(html))


def test_registro_celular_trampa_y_aceptacion():
    """Las pantallas las arma registro.js: así las páginas de producto ya publicadas también muestran las nuevas."""
    assert partes_portada()["registro"].strip().startswith('<div class="modal" id="modal" role="dialog" aria-modal="true"></div>')
    for campo in ("nombre", "correo", "celular", "web"):
        assert f'name="{campo}"' in REG
    assert "/privacidad.html" in REG and "checkbox" not in REG


def test_lo_publicado_en_redes_esta_bien_escrito():
    for x in json.loads((WEB / "visto.json").read_text(encoding="utf-8")):
        datetime.strptime(x["desde"], "%Y-%m-%dT%H:%M")
        assert x["productos"] and all(re.fullmatch(r"[a-z0-9-]+", s) for s in x["productos"])


def test_chequear_un_precio_es_solo_para_registrados():
    assert '$("ya").hidden = !reg' in APP and "if (!seVe()) return;" in APP


def test_olfita_es_la_misma_inspectora_en_todos_lados():
    portada = (WEB / "index.html").read_text(encoding="utf-8")
    assert "<h1>Soy Olfita, <span>inspectora de precios</span></h1>" in portada and "¿Qué te busco?" in portada
    assert "precios en Paraguay" in portada.split("</title>")[0]  # lo que lee Google sigue hablando de precios
    for texto in (portada + REG, PLANTILLA.read_text(encoding="utf-8"), APP, (WEB / "caso.js").read_text(encoding="utf-8"), REG):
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


def test_elegir_cuotas_o_contado_no_tapa_nada_y_no_se_guarda():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert re.findall(r'<button class="bt" type="button" data-como="(\w+)">', html) == ["cuotas", "contado"]
    assert html.index('<details id="todas"') < html.index('id="elige"') < html.index('id="lista"') and '$("elige").hidden = !reg ||' in APP
    assert "ELEGIDO" not in REG and "ELEGIDO" not in _funcion("anotarVista") and "ELEGIDO" not in _funcion("contarPaso")


def test_el_aviso_y_el_formulario_piden_lo_mismo():
    """Nombre y apellido, correo y número, una sola vez (Stefan, 2/1/2027); en otro equipo, solo el correo."""
    portada = (WEB / "index.html").read_text(encoding="utf-8")
    assert "<b>Gratis.</b> Te registrás una sola vez." in portada and '$("gratis").hidden = reg;' in APP
    form = REG[REG.index('id="form"'):REG.index('id="espera"')]
    assert re.findall(r"<label[^>]*>([^<]+)<", form) == ["Nombre y apellido", "Correo", "Número de WhatsApp"]
    assert re.findall(r"<label[^>]*>([^<]+)<", REG[REG.index('id="entrar"'):]) == ["Correo"]
    assert 'aria-describedby="para"' in form and "Guardamos tus datos para darte acceso y avisarte de ofertas. Podés darte de baja en cualquier momento." in form and "grupo" not in form
    # Lo demás va solo en la política (Stefan, 2/1/2027).
    politica = (WEB / "privacidad.html").read_text(encoding="utf-8")
    for dice in ("avisos de ofertas y bajas de precio", "correos promocionales", "ofrecerte sus servicios", "No los compartimos con las tiendas", "los productos que mirás", "pidas borrarlos", "BAJA"):
        assert dice in politica, dice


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


def test_el_whatsapp_de_olfita_es_solo_para_confirmar():
    """Stefan, 2/1/2027: Olfita no da precios por WhatsApp y su número no se promociona. Solo lo usa el registro."""
    for n in ("index.html", "visto.html", "lista.html"):
        html = (WEB / n).read_text(encoding="utf-8")
        assert "wa.me" not in html and 'id="olf"' not in html and 'id="olfa"' not in html, n
    assert "Escribile a Olfita" not in APP and "Mi código de registro es" in REG
    assert re.search(r'OLFITA_WSP: "(5959\d{8})?"', (WEB / "config.js").read_text(encoding="utf-8"))
    # La versión que se anota con cada registro es la que está publicada.
    v = re.search(r"Versión (\d+)", (WEB / "privacidad.html").read_text(encoding="utf-8"))[1]
    assert f'POLITICA = "v{v}-' in REG and f'politica: "v{v}-' in (WEB / "casos.js").read_text(encoding="utf-8")
