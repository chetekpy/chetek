"""Lo mínimo para Google en la web (07/12/2026): si se toca una página y se pierde algo de esto, el test falla."""
import re
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
sys.path.insert(0, str(RAIZ / "herramientas"))
from paginas_categoria import CATEGORIAS, LARGO_TITULO, titulo_categoria  # noqa: E402


def _bloqueadas() -> set[str]:
    """Páginas que robots.txt no deja leer a Google."""
    robots = (WEB / "robots.txt").read_text(encoding="utf-8")
    return {m.lstrip("/") for m in re.findall(r"^Disallow:\s*(\S+)", robots, re.M)}


def _indexables() -> list[Path]:
    bloqueadas = _bloqueadas()
    return [p for p in sorted(WEB.glob("*.html"))
            if p.name not in bloqueadas and 'name="robots" content="noindex"' not in p.read_text(encoding="utf-8")]


def _titulo(html: str) -> str:
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    return m.group(1).strip() if m else ""


def test_hay_paginas_para_revisar():
    nombres = [p.name for p in _indexables()]
    assert "index.html" in nombres and "privacidad.html" in nombres


@pytest.mark.parametrize("pagina", _indexables(), ids=lambda p: p.name)
def test_pagina_tiene_titulo_corto_y_descripcion(pagina):
    html = pagina.read_text(encoding="utf-8")
    titulo = _titulo(html)
    assert titulo, "falta <title>"
    assert len(titulo) <= LARGO_TITULO, f"título de {len(titulo)} caracteres (máximo {LARGO_TITULO}): {titulo}"
    assert re.search(r'<meta name="description" content="[^"]{50,}">', html), "falta meta description (o es muy corta)"


def test_portada_tiene_un_h1_y_canonical():
    html = (WEB / "index.html").read_text(encoding="utf-8")
    assert len(re.findall(r"<h1[\s>]", html)) == 1, "la portada tiene que tener un solo <h1>"
    assert '<link rel="canonical" href="https://chetekcompara.com/">' in html


def test_olfita_lleva_a_la_pagina():
    """Quien busca "Olfita" en Google tiene que encontrar la página, no solo las redes."""
    from chetek.tiendas import TIENDAS
    portada, html = ((WEB / f).read_text(encoding="utf-8") for f in ("index.html", "olfita/index.html"))
    assert _titulo(portada).startswith("Olfita") and portada.count('href="/olfita/"') == 2
    assert _titulo(html).startswith("Olfita") and len(_titulo(html)) <= LARGO_TITULO
    assert re.search(r'<meta name="description" content="[^"]{50,160}">', html)
    assert len(re.findall(r"<h1[\s>]", html)) == 1 and "noindex" not in html
    assert '<link rel="canonical" href="https://chetekcompara.com/olfita/">' in html
    assert f"los precios de {len(TIENDAS)} tiendas" in html


@pytest.mark.parametrize("cat", list(CATEGORIAS))
def test_titulo_de_categoria_entra_en_google(cat):
    for n in (1, 9, 20, 99):
        titulo = titulo_categoria(CATEGORIAS[cat][0], n) + " | Chetek"
        assert len(titulo) <= LARGO_TITULO, titulo
