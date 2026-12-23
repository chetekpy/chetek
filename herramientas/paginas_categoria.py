"""Páginas por categoría para Google (04/12/2026): /precios/<categoria>/ (hasta el 21/12, /cuotas/), p. ej. "Heladeras: precios en Paraguay".

HTML estático (Google lo lee sin JavaScript): título, descripción, la lista de productos con su cuota más baja y
enlaces a la página de cada producto. La tienda no se nombra por producto (eso queda para quien se registra).
"""
from __future__ import annotations

import html
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CATEGORIAS = {  # (título, en minúscula, "todos los" / "todas las")
    "celulares": ("Celulares", "celulares", "todos los"), "televisores": ("Televisores", "televisores", "todos los"),
    "heladeras": ("Heladeras", "heladeras", "todas las"),
    "congeladores": ("Congeladores", "congeladores", "todos los"),
    "cocinas": ("Cocinas y hornos", "cocinas y hornos", "todas las"),
    "pequenos": ("Pequeños electro", "pequeños electrodomésticos", "todos los"), "lavarropas": ("Lavarropas", "lavarropas", "todos los"),
    "aires": ("Climatización", "aires acondicionados y ventiladores", "todos los"), "motos": ("Motos", "motos", "todas las"),
    "sommiers": ("Sommiers", "sommiers", "todos los"), "muebles": ("Muebles", "muebles", "todos los"),
    "audio": ("Audio", "equipos de audio", "todos los"),
}
NOMBRE_GOOGLE = {"aires": "Aires acondicionados", "pequenos": "Electrodomésticos"}  # como se busca
MAX_PRODUCTOS = 80


def tiendas_web() -> dict[str, str]:
    """Nombres lindos de las tiendas, los mismos que usa la web (web/datos.js)."""
    js = (AQUI.parent / "web" / "datos.js").read_text(encoding="utf-8")
    bloque = js[js.index("const TIENDAS = {"):]
    bloque = bloque[:bloque.index("};")]
    return dict(re.findall(r'(\w+):\s*"([^"]+)"', bloque))


def _gs(n: int) -> str:
    return "Gs. " + f"{n:,}".replace(",", ".")


LARGO_TITULO = 60  # Google corta los títulos más largos (cuenta con " | Chetek")


def titulo_categoria(titulo_cat: str, n_tiendas: int) -> str:
    """Título de la página de categoría, sin " | Chetek". En Paraguay se busca "heladera precio paraguay" mucho más que
    "heladera en cuotas" (Google Trends, 19/12). Si no entra en LARGO_TITULO, se quita la cantidad de tiendas."""
    corto = f"{titulo_cat}: precios en Paraguay"
    titulo = f"{corto}, {n_tiendas} tiendas"
    return titulo if len(titulo + " | Chetek") <= LARGO_TITULO else corto


def _orden(x: dict):
    # Primero los que tienen cuotas, después los que están en más tiendas, y la cuota más baja primero.
    return (x["cuota"] is None, -x["n_tiendas"], x["cuota"][1] if x["cuota"] else min(x["precios"]))


def escribir_categorias(datos: Path, items: list[dict], sitio: str) -> list[str]:
    """items: {nombre, slug, categoria, cuota (n, monto) | None, precios, tiendas (códigos)}. Devuelve las URL."""
    nombres = tiendas_web()
    hay = [c for c in CATEGORIAS if any(x["categoria"] == c for x in items)]
    urls = []
    for cat in hay:
        titulo_cat, minus, todos = CATEGORIAS[cat]
        lista = sorted((x for x in items if x["categoria"] == cat), key=_orden)
        tiendas = sorted({nombres.get(t, t) for x in lista for t in x["tiendas"]})
        cuotas = [x["cuota"][1] for x in lista if x["cuota"]]
        gancho = f"en cuotas desde {_gs(min(cuotas))} por mes" if cuotas else f"desde {_gs(min(min(x['precios']) for x in lista))}"
        titulo = titulo_categoria(NOMBRE_GOOGLE.get(cat, titulo_cat), len(tiendas))
        desc = (f"{titulo_cat} {gancho}. Compará gratis los precios de {len(lista)} productos en "
                f"{len(tiendas)} tiendas de Paraguay: {', '.join(tiendas[:8])} y más.")
        url = f"{sitio}/precios/{cat}/"
        filas = []
        for x in lista[:MAX_PRODUCTOS]:
            g = (f"Cuotas desde <b>{_gs(x['cuota'][1])}</b> por mes ({x['cuota'][0]} cuotas)" if x["cuota"]
                 else f"Desde <b>{_gs(min(x['precios']))}</b> al contado")
            filas.append(f'<a class="prod fila" href="/p/{html.escape(x["slug"])}/"><h3>{html.escape(x["nombre"])}</h3>'
                         f'<div>{g} · en {x["n_tiendas"]} tienda{"s" if x["n_tiendas"] > 1 else ""}</div></a>')
        otras = " · ".join(f'<a href="/precios/{c}/">{CATEGORIAS[c][0]}</a>' for c in hay if c != cat)
        pagina = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)} | Chetek</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Chetek">
<meta property="og:title" content="{html.escape(titulo)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:image" content="{sitio}/m/cuota/og.jpg">
<meta property="og:url" content="{url}">
<link rel="stylesheet" href="/estilo.css">
</head>
<body>
<header class="cab corta"><div class="in">
  <a class="marca" href="/">Chetek<span>.</span></a>
  <p>¿Dónde está el mejor precio? Descubrilo gratis: comparamos los precios de las principales tiendas de Paraguay.</p>
</div></header>
<main class="cont">
  <h1 class="titcat">{html.escape(NOMBRE_GOOGLE.get(cat, titulo_cat))}: precios en Paraguay</h1>
  <p class="nota">{html.escape(titulo_cat)} {html.escape(gancho)}. Comparamos {len(lista)} {html.escape(minus)} en {len(tiendas)} tiendas por vos, gratis. Tocá {"una" if todos == "todas las" else "uno"} para ver en qué tienda está más barato.</p>
  <a class="btn" href="/?cat={cat}">Buscar entre {todos} {html.escape(minus)}</a>
  <div class="lista-cat">
{chr(10).join(filas)}
  </div>
  <div class="pie">
    Comparamos: {html.escape(", ".join(tiendas))}.<br>
    Precios de: {otras}<br>
    Precios tomados de las páginas web de cada tienda. Pueden cambiar: confirmá siempre en la tienda.<br>
    <a href="/privacidad.html">Política de privacidad</a>
  </div>
</main>
</body>
</html>
"""
        carpeta = datos / "precios" / cat
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "index.html").write_text(pagina, encoding="utf-8")
        urls.append(url)
    return urls
