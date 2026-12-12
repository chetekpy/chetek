"""Arma web/chacomer-boton.html con el botón (marcador) de herramientas/chacomer-boton.js. Correr tras cambiar el .js."""
import html
from pathlib import Path

from armar_tupi_boton import marcador

RAIZ = Path(__file__).resolve().parent.parent

PAGINA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Chetek · botón para copiar enlaces de Chacomer</title>
<link rel="stylesheet" href="estilo.css">
<style>
.paso{{background:#fff;border:1px solid var(--borde);border-radius:12px;padding:16px;margin-top:14px}}
.boton-marcador{{display:inline-block;padding:12px 18px;border-radius:10px;background:#1c7ed6;color:#fff;font-weight:700;text-decoration:none;cursor:grab}}
li{{margin:6px 0}}
</style>
</head>
<body>
<header class="cab"><div class="in"><div class="marca">Chetek<span>.</span></div><p>Botón para copiar enlaces de productos de Chacomer.</p></div></header>
<main class="cont">
  <div class="paso" style="margin-top:-34px">
    <h2 style="margin-top:0">1. Poné el botón en tu barra de favoritos (una sola vez)</h2>
    <ol>
      <li>Si no ves la barra de favoritos arriba, apretá <b>Ctrl + Shift + B</b>.</li>
      <li>Arrastrá este botón azul con el mouse hasta esa barra y soltalo:</li>
    </ol>
    <p><a class="boton-marcador" href="{href}">Copiar enlaces Chacomer</a></p>
    <p class="nota">Si tocás el botón acá no pasa nada: funciona solo en las páginas de Chacomer.</p>
  </div>
  <div class="paso">
    <h2 style="margin-top:0">2. Cuando quieras sumar productos de Chacomer</h2>
    <ol>
      <li>Abrí la planilla <b>Chetek - enlaces de Chacomer</b> en otra pestaña.</li>
      <li>Abrí una página de Chacomer con productos (mejor las de la lista de abajo). Esperá a que carguen las fotos.</li>
      <li>Tocá <b>Copiar enlaces Chacomer</b> en la barra de favoritos. Tiene que salir un aviso que empieza con <b>"Chetek: copié"</b>. Si no sale ese aviso, no se copió nada: no pegues.</li>
      <li>En la planilla, hacé clic en la primera celda vacía de la columna A y apretá <b>Ctrl + V</b>.</li>
      <li>Si la categoría tiene más páginas (abajo de todo: 2, 3, …), pasá a la siguiente y repetí.</li>
    </ol>
    <ul>
{categorias}
    </ul>
    <p class="nota">Alcanza con pegar cada producto una vez: Chetek vuelve a mirar su precio en cada recolección (martes y viernes).
    Si un enlace deja de funcionar, la columna B de la planilla lo avisa. El botón solo copia lo que ya estás viendo en
    la pantalla: no entra a otras páginas ni cambia nada en Chacomer.</p>
  </div>
</main>
</body>
</html>
"""

CATEGORIAS = [
    ("Motos", "https://www.chacomer.com.py/moto.html"),
    ("Electrodomésticos (incluye aires)", "https://www.chacomer.com.py/hogar/electrodomesticos.html"),
]


def pagina() -> str:
    cats = "\n".join(f'      <li><a href="{u}" target="_blank" rel="noopener">{n}</a></li>' for n, u in CATEGORIAS)
    return PAGINA.format(href=html.escape(marcador("chacomer-boton.js"), quote=True), categorias=cats)


if __name__ == "__main__":
    (RAIZ / "web" / "chacomer-boton.html").write_text(pagina(), encoding="utf-8", newline="\n")
    print("web/chacomer-boton.html listo")
