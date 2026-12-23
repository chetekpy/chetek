"""Productos del mapa del sitio (p/sitemap.xml) que ninguna página de categoría enlaza: tiene que dar 0.

  python herramientas/revisar_enlaces.py CARPETA_DATOS

Google descubre un producto por el mapa, pero lo valora por los enlaces normales (HTML, sin JavaScript) que recibe.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def sin_enlace(datos: Path) -> list[str]:
    mapa = (Path(datos) / "p" / "sitemap.xml").read_text(encoding="utf-8")
    en_mapa = set(re.findall(r"<loc>https?://[^/]+(/p/[^<]+)</loc>", mapa))
    enlazados: set[str] = set()
    for categoria in re.findall(r"<loc>https?://[^/]+/(precios/[^<]+)</loc>", mapa):  # solo páginas que están en el mapa
        pagina = (Path(datos) / categoria / "index.html").read_text(encoding="utf-8")
        enlazados |= set(re.findall(r'<a\s[^>]*href="(/p/[^"]+)"', pagina))
    return sorted(en_mapa - enlazados)


if __name__ == "__main__":
    sueltos = sin_enlace(Path(sys.argv[1]))
    print(f"Productos del mapa sin enlace: {len(sueltos)}", *sueltos[:20], sep="\n  ")
    sys.exit(1 if sueltos else 0)
