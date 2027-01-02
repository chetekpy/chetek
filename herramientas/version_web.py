"""Pone al día la marca de versión (?v=...) con la que la página pide sus archivos.

Cloudflare hace que el navegador guarde los .js y el .css 4 horas. Sin la marca, quien entró hace un rato recibe la página
nueva con el programa viejo. La marca sale del contenido: correr esto cada vez que se toque uno de esos archivos
(tests/test_version_web.py avisa si quedó vieja).

También pone en las páginas cuántas tiendas comparamos y sus nombres, sacados de chetek/tiendas.py: al sumar una tienda no
hay que cambiar el número a mano.

    python herramientas/version_web.py
"""
import hashlib
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "web"
ARCHIVOS = ["config.js", "datos.js", "app.js", "registro.js", "caso.js", "filtros.js", "marcas.js", "electroban.js", "chetek.css"]  # los que llevan la marca
USAN = [WEB / "index.html", WEB / "olfita" / "index.html", WEB / "visto.html", WEB / "app.js", WEB / "datos.js", RAIZ / "herramientas" / "plantilla_producto.html", WEB / "casos.html"]
MARCA = re.compile(r'(\?v=|(?:VERSION = |version: )")[0-9a-f]{8}')


CANTIDAD = re.compile(r"([Cc]ompar(?:amos|o) (?:los precios de )?)\d+ tiendas")  # "Comparo": lo dice Olfita en /olfita/
NOMBRES = re.compile(r"(Comparamos: ).*?(\.</)")


def con_tiendas(html: str, nombres: list[str]) -> str:
    """La página con la cantidad y los nombres de las tiendas al día."""
    orden = sorted(nombres, key=lambda n: n.lower().replace("é", "e").replace("ñ", "n"))
    html = CANTIDAD.sub(lambda m: f"{m[1]}{len(orden)} tiendas", html)
    return NOMBRES.sub(lambda m: f"{m[1]}{', '.join(orden[:-1])} y {orden[-1]}{m[2]}", html)


def paginas() -> list[Path]:
    return [*WEB.glob("*.html"), *WEB.glob("olfita/*.html")]


def _leer(f: Path) -> str:
    return f.read_text(encoding="utf-8")


def version() -> str:
    """Huella de los archivos, sin contar la marca misma."""
    return hashlib.sha256("\0".join(MARCA.sub(r"\1", _leer(WEB / n)) for n in ARCHIVOS).encode()).hexdigest()[:8]


def marcas() -> set[str]:
    return {m.group(0)[-8:] for f in USAN for m in MARCA.finditer(_leer(f))}


if __name__ == "__main__":
    sys.path.insert(0, str(RAIZ))
    from chetek.tiendas import TIENDAS
    for f in paginas():
        antes = _leer(f)
        if (nuevo := con_tiendas(antes, [t["nombre"] for t in TIENDAS.values()])) != antes:
            f.write_bytes(nuevo.encode())
    v = version()
    for f in USAN:
        f.write_bytes(MARCA.sub(lambda m: m.group(1) + v, _leer(f)).encode())
    print("Versión de la página:", v)
