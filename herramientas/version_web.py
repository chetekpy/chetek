"""Pone al día la marca de versión (?v=...) con la que la página pide sus archivos.

Cloudflare hace que el navegador guarde los .js y el .css 4 horas. Sin la marca, quien entró hace un rato recibe la página
nueva con el programa viejo. La marca sale del contenido: correr esto cada vez que se toque uno de esos archivos
(tests/test_version_web.py avisa si quedó vieja).

    python herramientas/version_web.py
"""
import hashlib
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
ARCHIVOS = ["config.js", "datos.js", "app.js", "caso.js", "chetek.css"]  # los que llevan la marca
USAN = [WEB / "index.html", WEB / "visto.html", WEB / "app.js", WEB / "datos.js", RAIZ / "herramientas" / "plantilla_producto.html", WEB / "casos.html"]
MARCA = re.compile(r'(\?v=|(?:VERSION = |version: )")[0-9a-f]{8}')


def _leer(f: Path) -> str:
    return f.read_text(encoding="utf-8")


def version() -> str:
    """Huella de los archivos, sin contar la marca misma."""
    return hashlib.sha256("\0".join(MARCA.sub(r"\1", _leer(WEB / n)) for n in ARCHIVOS).encode()).hexdigest()[:8]


def marcas() -> set[str]:
    return {m.group(0)[-8:] for f in USAN for m in MARCA.finditer(_leer(f))}


if __name__ == "__main__":
    v = version()
    for f in USAN:
        f.write_bytes(MARCA.sub(lambda m: m.group(1) + v, _leer(f)).encode())
    print("Versión de la página:", v)
