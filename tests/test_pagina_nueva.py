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
    assert '$("ya").hidden = !reg' in APP and "if (!registrado()) return;" in APP


def test_olfita_es_la_misma_inspectora_en_todos_lados():
    portada = (WEB / "index.html").read_text(encoding="utf-8")
    assert "<h1>Soy Olfita, <span>inspectora de precios</span></h1>" in portada and "¿Qué te busco?" in portada
    assert "precios en Paraguay" in portada.split("</title>")[0]  # lo que lee Google sigue hablando de precios
    for texto in (portada, PLANTILLA.read_text(encoding="utf-8"), APP, (WEB / "caso.js").read_text(encoding="utf-8"), (WEB / "visto.html").read_text(encoding="utf-8")):
        assert "/img/inspectora-" in texto and "/img/olfita-" not in texto
        for img in re.findall(r"/img/(inspectora-\w+\.svg)", texto):
            assert (WEB / "img" / img).is_file()


def test_las_etiquetas_que_olfatea_no_llevan_ningun_dato():
    olfatear = APP[APP.index("function olfatear(p)"):APP.index("// Compartir por WhatsApp")]
    assert '${"<i></i>".repeat(n)}' in olfatear
    assert not re.search(r"tienda|monto|contado|oferta", olfatear)
    assert set(re.findall(r"\bp\.(\w+)", olfatear)) == {"cuotaGancho", "nConStock", "id"}
    assert int(re.search(r"DURA = (\d+)", olfatear)[1]) < 1500
