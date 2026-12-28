"""Arma web/tupi-boton.html con el botón (marcador) de herramientas/tupi-boton.js. Correr tras cambiar el .js."""
import html
import re
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent.parent


def marcador(archivo: str = "tupi-boton.js") -> str:
    js = (RAIZ / "herramientas" / archivo).read_text(encoding="utf-8")
    js = "\n".join(l for l in js.splitlines() if not l.strip().startswith("//"))
    js = re.sub(r"\s*\n\s*", " ", js).strip()
    return "javascript:" + quote(js, safe="(){}[];,.:=!&|'\"+-*/<>?^$\\@~ ")


PAGINA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Chetek · botón para guardar precios de Tupi</title>
<link rel="stylesheet" href="estilo.css">
<style>
.paso{{background:#fff;border:1px solid var(--borde);border-radius:12px;padding:16px;margin-top:14px}}
.boton-marcador{{display:inline-block;padding:12px 18px;border-radius:10px;background:#e8590c;color:#fff;font-weight:700;text-decoration:none;cursor:grab}}
li{{margin:6px 0}}
</style>
</head>
<body>
<header class="cab"><div class="in"><div class="marca">Chetek<span>.</span></div><p>Botón para guardar los precios de Tupi desde tu navegador.</p></div></header>
<main class="cont">
  <div class="paso" style="margin-top:-34px">
    <h2 style="margin-top:0">1. Poné el botón en tu barra de favoritos (una sola vez)</h2>
    <ol>
      <li>Si no ves la barra de favoritos arriba, apretá <b>Ctrl + Shift + B</b>.</li>
      <li>Arrastrá este botón naranja con el mouse hasta esa barra y soltalo:</li>
    </ol>
    <p><a class="boton-marcador" href="{href}">Guardar precios Tupi</a></p>
    <p class="nota">Si tocás el botón acá no pasa nada: funciona solo en las páginas de Tupi.</p>
  </div>
  <div class="paso">
    <h2 style="margin-top:0">2. Solo si la PC no pudo leer Tupi (antes de la recolección)</h2>
    <p class="nota">Normalmente tu PC lee Tupi sola los martes y viernes a la mañana. Usá el botón solo si eso falló.</p>
    <ol>
      <li>Abrí la planilla <b>Chetek - precios Tupi</b> en otra pestaña.</li>
      <li>Abrí una página de Tupi con productos (mejor las de la lista de abajo).</li>
      <li>Bajá hasta el final de la página, despacio, hasta que dejen de aparecer productos.</li>
      <li>Tocá <b>Guardar precios Tupi</b> en la barra de favoritos. Tiene que salir un aviso que empieza con <b>"Chetek: copié"</b>. Si no sale ese aviso, no se copió nada: no pegues.</li>
      <li>No copies la dirección de la página: el botón ya copia los productos por vos.</li>
      <li>En la planilla, hacé clic en la primera celda vacía de la columna A y apretá <b>Ctrl + V</b>.</li>
      <li>Repetí con la siguiente categoría.</li>
    </ol>
    <ul>
{categorias}
    </ul>
    <p class="nota">El botón solo copia lo que ya estás viendo en la pantalla. No entra a otras páginas ni cambia nada en Tupi.
    Los precios de la planilla valen 4 días; después el comparador los deja de usar.</p>
  </div>
</main>
</body>
</html>
"""

CATEGORIAS = [
    ("Celulares", "https://www.tupi.com.py/categoria/443/celulares/"),
    ("Televisores", "https://www.tupi.com.py/categoria/461/televisores/"),
    ("Heladeras", "https://www.tupi.com.py/categoria/209/heladeras/"),
    ("Congeladores", "https://www.tupi.com.py/categoria/206/congeladores-y-freezers/"),
    ("Cocinas y hornos", "https://www.tupi.com.py/categoria/36/cocinas-y-hornos/"),
    ("Microondas", "https://www.tupi.com.py/categoria/202/microondas/"),
    ("Lavavajillas", "https://www.tupi.com.py/categoria/194/lavavajillas/"),
    ("Pequeños electrodomésticos", "https://www.tupi.com.py/categoria/39/pequenos-electrodomesticos-de-cocina/"),
    ("Ventiladores", "https://www.tupi.com.py/categoria/182/ventiladores/"),
    ("Aspiradoras", "https://www.tupi.com.py/categoria/186/aspiradoras/"),
    ("Planchas", "https://www.tupi.com.py/categoria/190/planchas/"),
    ("Lavarropas automáticos", "https://www.tupi.com.py/categoria/191/lavarropas-automaticos/"),
    ("Lavarropas semiautomáticos", "https://www.tupi.com.py/categoria/192/lavarropas-semiautomaticos/"),
    ("Lavasecarropas", "https://www.tupi.com.py/categoria/193/lavasecarropas/"),
    ("Aires acondicionados", "https://www.tupi.com.py/categoria/178/aires-acondicionados/"),
    ("Motos", "https://www.tupi.com.py/categoria/434/motos-a-combustion/"),
    ("Sommiers", "https://www.tupi.com.py/categoria/393/sommier/"),
    ("Muebles", "https://www.tupi.com.py/categoria/9/muebles/"),
]


def pagina() -> str:
    cats = "\n".join(f'      <li><a href="{u}" target="_blank" rel="noopener">{n}</a></li>' for n, u in CATEGORIAS)
    return PAGINA.format(href=html.escape(marcador(), quote=True), categorias=cats)


if __name__ == "__main__":
    (RAIZ / "web" / "tupi-boton.html").write_text(pagina(), encoding="utf-8")
    print("web/tupi-boton.html listo")
