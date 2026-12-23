"""Páginas por categoría para Google (04/12/2026): /precios/<categoria>/ (hasta el 21/12, /cuotas/), p. ej. "Heladeras: precios en Paraguay".

HTML estático (Google lo lee sin JavaScript): título, descripción, la lista de productos con su cuota más baja y
enlaces a la página de cada producto. La tienda no se nombra por producto (eso queda para quien se registra).
"""
from __future__ import annotations

import html
import json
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
MAX_PRODUCTOS = 80  # fichas con cuota; el resto va abajo en una lista corta de enlaces, para que ninguno quede sin enlace (22/12)


def tiendas_web() -> dict[str, str]:
    """Nombres lindos de las tiendas, los mismos que usa la web (web/datos.js)."""
    js = (AQUI.parent / "web" / "datos.js").read_text(encoding="utf-8")
    bloque = js[js.index("const TIENDAS = {"):]
    bloque = bloque[:bloque.index("};")]
    return dict(re.findall(r'(\w+):\s*"([^"]+)"', bloque))


def nombre_visible(cat: str) -> str:
    """El nombre de la categoría como la gente la busca."""
    return NOMBRE_GOOGLE.get(cat) or CATEGORIAS.get(cat, (cat.title(),))[0]


def datos_estructurados(obj: dict) -> str:
    """JSON-LD para Google. Solo lo que ya se ve en la página: nunca la tienda ni un precio que pida registro."""
    texto = json.dumps({"@context": "https://schema.org", **obj}, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/ld+json">' + texto.replace("<", "\\u003c") + "</script>"


def migas(sitio: str, cat: str, producto: str = "") -> tuple[str, str]:
    """Migas de pan: (lo que se ve, los datos para Google). La página actual va última y sin enlace."""
    pasos = [("Inicio", "/"), (nombre_visible(cat), f"/precios/{cat}/")] + ([(producto, "")] if producto else [])
    items = [{"@type": "ListItem", "position": i, "name": n, **({"item": sitio + u} if i < len(pasos) else {})}
             for i, (n, u) in enumerate(pasos, 1)]
    visible = " › ".join([f'<a href="{u}">{html.escape(n)}</a>' for n, u in pasos[:-1]] + [f"<span>{html.escape(pasos[-1][0])}</span>"])
    return (f'<nav class="migas" aria-label="Estás en">{visible}</nav>',
            datos_estructurados({"@type": "BreadcrumbList", "itemListElement": items}))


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


def escribir_categorias(datos: Path, items: list[dict], sitio: str, fecha: str = "") -> list[str]:
    """items: {nombre, slug, categoria, cuota (n, monto) | None, precios, tiendas (códigos)}. Devuelve las URL."""
    nombres = tiendas_web()
    aviso = f"Precios al {'/'.join(reversed(fecha.split('-')))}. Pueden cambiar" if fecha else "Los precios pueden cambiar"
    hay = [c for c in CATEGORIAS if any(x["categoria"] == c for x in items)]
    urls = []
    for cat in hay:
        _, minus, todos = CATEGORIAS[cat]
        titulo_cat = nombre_visible(cat)
        lista = sorted((x for x in items if x["categoria"] == cat), key=_orden)
        tiendas = sorted({nombres.get(t, t) for x in lista for t in x["tiendas"]})
        cuotas = [x["cuota"][1] for x in lista if x["cuota"]]
        gancho = f"en cuotas desde {_gs(min(cuotas))} por mes" if cuotas else f"desde {_gs(min(min(x['precios']) for x in lista))}"
        titulo = titulo_categoria(titulo_cat, len(tiendas))
        desc = (f"{titulo_cat} {gancho}. Compará gratis los precios de {len(lista)} productos en "
                f"{len(tiendas)} tiendas de Paraguay: {', '.join(tiendas[:8])} y más.")
        url = f"{sitio}/precios/{cat}/"
        filas = []
        for x in lista[:MAX_PRODUCTOS]:
            g = (f"Cuotas desde <b>{_gs(x['cuota'][1])}</b> por mes ({x['cuota'][0]} cuotas)" if x["cuota"]
                 else f"Desde <b>{_gs(min(x['precios']))}</b> al contado")
            filas.append(f'<a class="prod fila" href="/p/{html.escape(x["slug"])}/"><h3>{html.escape(x["nombre"])}</h3>'
                         f'<div>{g} · en {x["n_tiendas"]} tienda{"s" if x["n_tiendas"] > 1 else ""}</div></a>')
        resto = sorted(lista[MAX_PRODUCTOS:], key=lambda x: x["nombre"].lower())
        mas = "" if not resto else (f'\n  <h2 class="titmas">Más {html.escape(minus)}</h2>\n  <ul class="mas-prod">\n' + chr(10).join(
            f'<li><a href="/p/{html.escape(x["slug"])}/">{html.escape(x["nombre"])}</a></li>' for x in resto) + "\n  </ul>")
        migas_html, migas_datos = migas(sitio, cat)
        lista_datos = datos_estructurados({"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i, "url": f"{sitio}/p/{x['slug']}/", "name": x["nombre"]}
            for i, x in enumerate(lista[:MAX_PRODUCTOS], 1)]})
        otras = " · ".join(f'<a href="/precios/{c}/">{html.escape(nombre_visible(c))}</a>' for c in hay if c != cat)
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
{migas_datos}
{lista_datos}
</head>
<body>
<header class="cab corta"><div class="in">
  <a class="marca" href="/">Chetek<span>.</span></a>
  <p>¿Dónde está el mejor precio? Descubrilo gratis: comparamos los precios de las principales tiendas de Paraguay.</p>
</div></header>
<main class="cont">
  {migas_html}
  <h1 class="titcat">{html.escape(titulo_cat)}: precios en Paraguay</h1>
  <p class="nota">{html.escape(titulo_cat)} {html.escape(gancho)}. Comparamos {len(lista)} {html.escape(minus)} en {len(tiendas)} tiendas por vos, gratis. Tocá {"una" if todos == "todas las" else "uno"} para ver en qué tienda está más barato.</p>
  <a class="btn" href="/?cat={cat}">Buscar entre {todos} {html.escape(minus)}</a>
  <div class="lista-cat">
{chr(10).join(filas)}
  </div>{mas}
  <div class="pie">
    Comparamos: {html.escape(", ".join(tiendas))}.<br>
    Precios de: {otras}<br>
    {aviso}: confirmá siempre en la tienda.<br>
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
