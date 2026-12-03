"""Baja el catálogo oficial de Tokyo (tokyo.com.py, de NGO, el importador) a chetek/referencias/tokyo.json.

Cada tienda escribe distinto el mismo Tokyo ("TV TOKYO 32 SMART GOOGLE TOKHF32", "Smart TV Tokyo 32" HD Google TV
Frameless"...). El catálogo oficial da un nombre y un código fijos por modelo: con eso se agrupan (Stefan, 03/12/2026).
No trae precios útiles (están en 0): solo sirve de referencia. Correrlo a mano cuando Tokyo saque modelos nuevos:

  python herramientas/referencia_tokyo.py
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from chetek.http import Cliente  # noqa: E402

URL = "https://www.tokyo.com.py/wp-json/wc/store/v1/products"  # robots.txt lo permite
SALIDA = RAIZ / "chetek" / "referencias" / "tokyo.json"


def main() -> None:
    cliente, productos, pagina = Cliente(), [], 1
    while True:
        lote = cliente.get_json(f"{URL}?per_page=100&page={pagina}")
        productos += [{"sku": p["sku"], "nombre": " ".join(html.unescape(p["name"]).split()),
                       "categoria": html.unescape(p["categories"][0]["name"]) if p["categories"] else ""}
                      for p in lote]
        if len(lote) < 100:
            break
        pagina += 1
    productos.sort(key=lambda p: (p["categoria"], p["nombre"]))
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps(productos, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{len(productos)} productos -> {SALIDA}")


if __name__ == "__main__":
    main()
