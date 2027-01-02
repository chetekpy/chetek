"""Página propia de cada producto: datos/p/<slug>/index.html.

  python herramientas/paginas_producto.py CARPETA_DATOS

CARPETA_DATOS es la rama `datos` (con reporte/comparacion.csv). Cada página tiene su og:image (p/<slug>/og.jpg, que
escribe el agente de redes) para que la publicación de enlace de Facebook salga con imagen grande y tocable.
Las direcciones no cambian entre semanas (p/indice.json recuerda cada slug) y las páginas de productos que ya no
están en el reporte se dejan como estaban: la página avisa de qué fecha era el precio.
"""
import csv
import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from string import Template

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from chetek.normalize import nombre_para_mostrar  # noqa: E402
from paginas_categoria import CATEGORIAS, datos_estructurados, escribir_categorias, migas  # noqa: E402

SITIO = "https://chetekcompara.com"
PIE_VIEJO = 'Precios tomados de las páginas web de cada tienda<span id="fecha"></span>. Pueden cambiar: confirmá siempre en la tienda.'
PIE = '<span id="fecha">Los precios pueden cambiar</span>: confirmá siempre en la tienda.'
# Textos que cambiaron: también se ponen al día en las páginas de productos que ya no se comparan.
CAMBIOS = [(PIE_VIEJO, PIE), ("y que Chetek y su grupo te ofrezcan sus servicios", "y que te ofrezcan servicios"),
           ("y que Chetek y su grupo me ofrezcan sus servicios", "y que me ofrezcan servicios")]
PLANTILLA = Path(__file__).resolve().parent / "plantilla_producto.html"
PORTADA = Path(__file__).resolve().parent.parent / "web" / "index.html"


def partes_portada() -> dict[str, str]:
    """Los pedazos que la página del producto comparte con la portada (<!--fin-->...<!--/fin-->): están en un solo lugar."""
    return dict(re.findall(r"<!--(\w+)-->\n(.*?)\n<!--/\1-->", PORTADA.read_text(encoding="utf-8"), re.S))


def slug(nombre: str) -> str:
    s = unicodedata.normalize("NFD", nombre)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:80].strip("-") or "producto"


def gs(n: int) -> str:
    return "Gs. " + f"{n:,}".replace(",", ".")


def _productos(reporte: Path) -> dict[str, dict]:
    prods: dict[str, dict] = {}
    with open(reporte, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    # Outlet y últimas unidades no ganan (21/12), salvo que sea lo único en stock. Igual que web/datos.js.
    comunes = {r["producto"] for r in filas if r.get("en_stock") != "0" and not r.get("aviso")}
    for r in filas:
        p = prods.setdefault(r["producto"], {"nombre": r["producto"], "categoria": r["categoria"],
                                             "tiendas": set(), "precios": [], "imagen": "", "cuota": None})
        p["tiendas"].add(r["tienda"])
        if r.get("en_stock") != "0" and (r.get("aviso") in ("", None, "sincontado") or r["producto"] not in comunes):
            if r["contado"]:  # vacío: la tienda publica solo las cuotas
                p["precios"].append(int(float(r["contado"])))
            q = cuota(r)
            if q and (not p["cuota"] or q[::-1] < p["cuota"][::-1]):
                p["cuota"] = q
        if not p["imagen"] and r.get("imagen"):
            p["imagen"] = r["imagen"]
    return prods


def cuota(r: dict) -> tuple[int, int] | None:
    """(cuotas, monto) del plan más bajo de la fila, solo con crédito de la tienda (no tarjeta de banco)."""
    if r.get("tipo_cuotas") == "tarjeta":
        return None
    m = re.search(r"(\d+)\s*x\s*Gs\.?\s*([\d.]+)", r.get("plan_cuota_mas_baja") or "", re.I)
    return (int(m.group(1)), int(m.group(2).replace(".", ""))) if m else None


def titulo_google(nombre: str) -> str:
    """<title> de la ficha: lo que se busca en Paraguay es "<modelo> precio paraguay". El de Facebook (og:title) sigue
    con la cuota."""
    largo = f"{nombre}: precio en Paraguay | Chetek"
    return largo if len(largo) <= 70 else f"{nombre}: precio en Paraguay"


LUGAR_FIJO = '<p class="extra" id="fijo" hidden></p>'


def texto_fijo(nombre: str, n: int, precios: list[int], fecha: str) -> str:
    """Lo que Google lee de la comparación. n: tiendas; precios: el contado de las que cuentan. Nunca dice el contado ni la
    tienda. Es lo mismo que textoFijo() en web/app.js: si cambia uno, cambiar el otro."""
    k = len(precios)
    entre = f" entre {k} de ellas" if k < n else ""
    txt = f"{nombre}: " + ("por ahora lo encontramos en una sola tienda de Paraguay." if n == 1 else f"comparamos su precio en {n} tiendas de Paraguay.")
    if n > 1 and k > 1:
        dif = max(precios) - min(precios)
        txt += f" Al contado hay {gs(dif)} de diferencia{entre}." if dif else f" Al contado cuesta lo mismo{entre}."
    if fecha:
        a, m, d = fecha.split("-")
        txt += f" Precios del {d}/{m}/{a}, confirmá siempre en la tienda."
    return txt


def cuerpo_con_texto(cuerpo: str, texto: str) -> str:
    if cuerpo.count(LUGAR_FIJO) != 1:
        raise ValueError("falta el lugar del texto fijo en web/index.html")
    return cuerpo.replace(LUGAR_FIJO, f'<p class="extra" id="fijo">{html.escape(texto)}</p>')


def _js(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def generar_paginas(datos: Path, sitio: str = SITIO) -> dict[str, str]:
    datos = Path(datos)
    try:
        fecha = json.loads((datos / "reporte" / "info.json").read_text(encoding="utf-8")).get("fecha", "")[:10]
    except (OSError, ValueError):
        fecha = ""
    ruta_indice = datos / "p" / "indice.json"
    indice = json.loads(ruta_indice.read_text(encoding="utf-8")) if ruta_indice.exists() else {}
    por_nombre = {v["nombre"]: k for k, v in indice.items()}
    plantilla = Template(PLANTILLA.read_text(encoding="utf-8"))
    partes = partes_portada()
    hechos: dict[str, str] = {}
    items: list[dict] = []  # para las páginas por categoría
    for nombre, p in _productos(datos / "reporte" / "comparacion.csv").items():
        if not p["precios"]:
            continue  # sin stock en ninguna tienda: no hay precio de gancho que mostrar
        s = por_nombre.get(nombre)
        if not s and nombre.startswith("iPhone "):
            # Hasta el 22/12 se llamaban "Apple 16 128GB": conservan su dirección, que ya está en Google y en las redes.
            s = por_nombre.get("Apple " + nombre.removeprefix("iPhone "))
        if not s:
            base, n = slug(nombre), 1
            s = base
            while s in indice:
                n += 1
                s = f"{base}-{n}"
        indice[s] = {"nombre": nombre, "fecha": fecha}
        por_nombre[nombre] = s
        visto = nombre_para_mostrar(p["categoria"], nombre)  # el enlace y `nombre` no cambian
        desde = gs(min(p["precios"]))
        n_t = len(p["tiendas"])
        # 04/12: en Paraguay importa la cuota; es lo que Facebook muestra debajo de la imagen del enlace.
        titulo = (f"{visto}: precio desde {gs(p['cuota'][1])} por mes, ¿en qué tienda?"
                  if p["cuota"] else f"{visto}: precio desde {desde}, ¿en qué tienda?")
        carpeta = datos / "p" / s
        carpeta.mkdir(parents=True, exist_ok=True)
        gancho = f"Cuotas desde {gs(p['cuota'][1])} por mes" if p["cuota"] else f"Desde {desde} al contado"
        migas_html, datos_google = migas(sitio, p["categoria"], visto)
        if not p["cuota"]:  # el contado ya está a la vista ("Desde Gs. ..."); si hay cuota, pide registro y no se pone
            datos_google += "\n" + datos_estructurados({"@type": "Product", "name": visto, "offers": {
                "@type": "AggregateOffer", "priceCurrency": "PYG", "lowPrice": min(p["precios"])}})
        (carpeta / "index.html").write_text(plantilla.substitute(
            {**partes, "cuerpo": cuerpo_con_texto(partes["cuerpo"], texto_fijo(visto, n_t, p["precios"], fecha))},
            titulo=html.escape(titulo),
            titulo_google=html.escape(titulo_google(visto)),
            nombre=html.escape(visto),
            desde=html.escape(desde),
            migas=migas_html,
            datos_google=datos_google,
            gancho=html.escape(gancho),
            descripcion=html.escape(f"{visto}: {gancho[0].lower() + gancho[1:]} en {n_t} tienda{'s' if n_t > 1 else ''} de Paraguay. "
                                    "Mirá gratis en cuál está más barato, al contado y en cuotas."),
            tiendas=f"{n_t} tienda{'s' if n_t > 1 else ''}",
            og_imagen=html.escape(f"{sitio}/p/{s}/og.jpg"),
            og_url=html.escape(f"{sitio}/p/{s}/"),
            producto_js=_js({"nombre": nombre, "slug": s, "fecha": fecha}),
            categoria_url=f"/precios/{p['categoria']}/",
            categoria_txt=html.escape("Ver precios de {2} {1}".format(*CATEGORIAS.get(p["categoria"], ("", p["categoria"], "todos los")))),
        ), encoding="utf-8")
        hechos[nombre] = s
        items.append({"nombre": visto, "slug": s, "categoria": p["categoria"], "cuota": p["cuota"],
                      "precios": p["precios"], "tiendas": sorted(p["tiendas"]), "n_tiendas": n_t})
    # Los productos que ya no están en la comparación conservan su página: solo se les ponen al día el aviso del pie y el del botón.
    al_dia = set(hechos.values())
    for pag in (datos / "p").glob("*/index.html"):
        if pag.parent.name not in al_dia:
            texto = pag.read_text(encoding="utf-8")
            nuevo = texto
            for viejo, vigente in CAMBIOS:
                nuevo = nuevo.replace(viejo, vigente)
            if nuevo != texto:
                pag.write_text(nuevo, encoding="utf-8")
    ruta_indice.parent.mkdir(parents=True, exist_ok=True)
    escribir_sitemap(datos, hechos, fecha, sitio, escribir_categorias(datos, items, sitio, fecha))
    ruta_indice.write_text(json.dumps(indice, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    return hechos


def escribir_sitemap(datos: Path, hechos: dict[str, str], fecha: str, sitio: str = SITIO,
                     categorias: list[str] = ()) -> None:
    """p/sitemap.xml (04/12): la portada y las páginas de los productos que hoy tienen precio, para que Google las
    encuentre. Va dentro de p/ para que la guarden la recolección y el agente de redes; robots.txt lo anuncia."""
    mod = f"<lastmod>{fecha}</lastmod>" if fecha else ""
    urls = [f"<url><loc>{sitio}/</loc>{mod}</url>", f"<url><loc>{sitio}/olfita/</loc></url>"] + [f"<url><loc>{u}</loc>{mod}</url>" for u in categorias]
    urls += [f"<url><loc>{html.escape(f'{sitio}/p/{s}/')}</loc>{mod}</url>" for s in sorted(hechos.values())]
    (datos / "p").mkdir(parents=True, exist_ok=True)
    lineas = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">', *urls, "</urlset>", ""]
    (datos / "p" / "sitemap.xml").write_text(chr(10).join(lineas), encoding="utf-8")


if __name__ == "__main__":
    print(f"{len(generar_paginas(Path(sys.argv[1])))} páginas de producto generadas.")
