"""La marca ?v= está al día: si no, quien entró hace menos de 4 horas ve la página nueva con el programa viejo."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
import version_web  # noqa: E402


def test_la_marca_esta_al_dia():
    assert version_web.marcas() == {version_web.version()}, "correr: python herramientas/version_web.py"


def test_todo_se_pide_con_la_marca():
    for f in version_web.USAN:
        texto = f.read_text(encoding="utf-8")
        assert not re.search(r"""(src|href)=["']/?(config|datos|app|chetek)\.(js|css)["']""", texto), f.name
    app = (RAIZ / "web" / "app.js").read_text(encoding="utf-8")
    assert not re.search(r'"/(caso|datos|filtros)\.js"|"/chetek\.css"', app)
