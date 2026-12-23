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
    assert '$("ya").hidden = !reg' in APP and "if (!registrado()) return;" in APP
