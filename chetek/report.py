"""Reporte de comparación contado vs cuotas (HTML y CSV)."""
from __future__ import annotations

import csv
import html
import re
from datetime import datetime

from .juegos import PREFIJO as PREFIJO_JUEGO
from .hogar import es_ventilador
from .match import Grupo
from .models import Oferta
from .tiendas import TIENDAS


def gs(n: int | None) -> str:
    return "" if n is None else "Gs. " + f"{n:,}".replace(",", ".")


def _resumen_cuotas(o: Oferta) -> tuple[str, int | None, float | None]:
    p = o.cuota_minima
    if not p:
        return (o.nota_cuotas or "Sin cuotas publicadas", None, None)
    return (f"{p.n_cuotas} x {gs(p.monto_cuota)}", p.total, o.recargo(p))


def bancos_cuota_minima(o: Oferta) -> str:
    """Si la cuota más baja es con tarjeta, los bancos que la ofrecen (según la nota de la tienda)."""
    p = o.cuota_minima
    if not p or p.tipo != "tarjeta":
        return ""
    m = re.search(rf"\b{p.n_cuotas} cuotas \(([^)]*)\)", o.nota_cuotas or "")
    return m.group(1) if m else ""


CATEGORIAS = ("celulares", "televisores", "heladeras", "congeladores", "cocinas", "pequenos", "lavarropas", "aires", "motos", "sommiers", "muebles", "audio")


def comparables(grupos: list[Grupo]) -> list[Grupo]:
    gs_ = [g for g in grupos if len(g.tiendas) >= 2 and g.categoria in CATEGORIAS]
    return sorted(gs_, key=lambda g: (CATEGORIAS.index(g.categoria), -len(g.tiendas), g.nombre))


# Precio mínimo para no mostrar repuestos o accesorios como si fueran el producto (29/11: mostrar todo,
# aunque lo venda una sola tienda, en todas las categorías).
PRECIO_MINIMO_UNICA = {"celulares": 300_000, "televisores": 500_000, "heladeras": 800_000, "congeladores": 600_000, "cocinas": 100_000, "pequenos": 60_000, "lavarropas": 800_000, "aires": 1_000_000,
                       "motos": 2_000_000, "sommiers": 400_000, "muebles": 150_000, "audio": 100_000}
PRECIO_MINIMO_VENTILADOR = 80_000  # van con los aires (18/12/2026)
PRECIO_MINIMO_AURICULAR = 150_000  # auriculares solo de marca y desde Gs. 150.000 (08/12/2026)


def exclusivas(grupos: list[Grupo]) -> list[Grupo]:
    """Productos que vende una sola tienda (en stock y con precio del producto, no de un repuesto)."""
    out = []
    for g in grupos:
        if len(g.tiendas) != 1 or g.categoria not in CATEGORIAS:
            continue
        if all(o.sku_tienda.startswith(PREFIJO_JUEGO) for o in g.ofertas):
            continue  # un juego armado de piezas solo sirve para comparar con otra tienda
        if all(o.sin_contado for o in g.ofertas):
            continue
        o = min(g.ofertas, key=lambda o: o.precio_contado)
        minimo = PRECIO_MINIMO_AURICULAR if g.nombre.startswith("Auricular") else PRECIO_MINIMO_UNICA[g.categoria]
        if g.categoria == "aires" and es_ventilador(o.titulo):
            minimo = PRECIO_MINIMO_VENTILADOR
        if o.en_stock is False or o.precio_contado < minimo or len(o.titulo) > 80:
            continue
        out.append(g)
    return sorted(out, key=lambda g: (CATEGORIAS.index(g.categoria), g.nombre))


def escribir_no_reconocidos(ofertas: list[Oferta], ruta: str) -> int:
    """Ofertas de una categoría de Chetek a las que les falta un dato para compararlas (marca, capacidad...).
    Sirve para ver qué títulos no entiende el normalizador. Devuelve cuántas son."""
    from .match import falta_para_comparar
    from .normalize import atributos
    filas = []
    for o in ofertas:
        if o.sku_tienda.startswith(PREFIJO_JUEGO):
            continue
        a = atributos(o.titulo, o.marca, o.categoria_tienda)
        if a.categoria not in CATEGORIAS:
            continue
        falta = falta_para_comparar(a)
        if falta:
            filas.append([a.categoria, falta, o.tienda, o.titulo, o.precio_contado, o.url])
    filas.sort(key=lambda f: (CATEGORIAS.index(f[0]), f[1], f[2], f[3]))
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["categoria", "falta", "tienda", "titulo", "contado", "url"])
        w.writerows(filas)
    return len(filas)


def escribir_csv(grupos: list[Grupo], ruta: str) -> None:
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["grupo", "categoria", "producto", "tienda", "titulo_tienda", "contado", "precio_lista",
                    "plan_cuota_mas_baja", "total_financiado", "recargo_pct", "planes", "url",
                    "tipo_cuotas", "bancos_cuotas", "imagen", "en_stock", "aviso"])
        for g in grupos:
            for o in sorted(g.mejor_por_tienda().values(), key=lambda o: o.precio_contado):
                txt, total, rec = _resumen_cuotas(o)
                w.writerow([g.clave, g.categoria, g.nombre, o.tienda, o.titulo, "" if o.sin_contado else o.precio_contado, o.precio_lista or "",
                            txt, total or "", f"{rec * 100:.1f}" if rec is not None and not o.sin_contado else "",
                            " | ".join(f"{p.n_cuotas}x{p.monto_cuota}" for p in o.planes), o.url,
                            o.cuota_minima.tipo if o.cuota_minima else "", bancos_cuota_minima(o), o.imagen or "",
                            {True: "1", False: "0"}.get(o.en_stock, ""), o.aviso or ""])


def escribir_html(grupos: list[Grupo], ruta: str, resumen: dict) -> None:
    filas = []
    for g in grupos:
        mejores = {t: o for t, o in g.mejor_por_tienda().items() if not o.sin_contado}
        if not mejores:
            continue
        min_contado = min(o.precio_contado for o in mejores.values())
        totales = [t for t in (_resumen_cuotas(o)[1] for o in mejores.values()) if t]
        min_total = min(totales) if totales else None
        max_contado = max(o.precio_contado for o in mejores.values())
        ahorro = max_contado - min_contado
        filas.append(f'<tr class="grupo"><td colspan="5"><b>{html.escape(g.nombre)}</b>'
                     f' <span class="cat">{g.categoria}</span>'
                     f' <span class="ahorro">diferencia contado: {gs(ahorro)}</span></td></tr>')
        for o in sorted(mejores.values(), key=lambda o: o.precio_contado):
            txt, total, rec = _resumen_cuotas(o)
            c1 = ' class="mejor"' if o.precio_contado == min_contado else ""
            c2 = ' class="mejor"' if total and total == min_total else ""
            lista = f'<s>{gs(o.precio_lista)}</s> ' if o.precio_lista else ""
            rec_txt = f"{rec * 100:+.0f}%" if rec is not None else ""
            if o.cuota_minima and o.cuota_minima.tipo == "tarjeta":
                txt += " con tarjeta" + (f" ({bancos_cuota_minima(o)})" if bancos_cuota_minima(o) else "")
            filas.append(
                f'<tr><td><a href="{html.escape(o.url)}">{html.escape(TIENDAS[o.tienda]["nombre"])}</a>'
                f'<div class="t">{html.escape(o.titulo)}</div></td>'
                f'<td{c1}>{lista}{gs(o.precio_contado)}</td><td>{html.escape(txt)}</td>'
                f'<td{c2}>{gs(total)}</td><td>{rec_txt}</td></tr>')
    res = "".join(f"<li>{html.escape(TIENDAS[k]['nombre'])}: {html.escape(str(v))}</li>" for k, v in resumen.items())
    doc = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chetek: comparación de precios (prototipo)</title>
<style>
body{{font-family:system-ui,sans-serif;margin:24px;color:#1a1a1a;max-width:1100px}}
h1{{margin:0 0 4px}} .sub{{color:#555;margin-bottom:16px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
td,th{{border-bottom:1px solid #e5e5e5;padding:6px 8px;text-align:left;vertical-align:top}}
th{{background:#f5f5f5;position:sticky;top:0}}
tr.grupo td{{background:#eef3fb;padding-top:12px}}
.cat{{font-size:12px;color:#36c;margin-left:6px}} .ahorro{{font-size:12px;color:#555;margin-left:10px}}
.t{{font-size:12px;color:#777}} .mejor{{background:#e3f6e8;font-weight:600}} s{{color:#999}}
</style></head><body>
<h1>Chetek: comparación de precios</h1>
<div class="sub">Prototipo, generado {datetime.now().strftime('%d/%m/%Y %H:%M')} UTC. {len(grupos)} productos que están en 2 o más tiendas.
Verde = más barato al contado / menor total en cuotas. "Recargo" = total en cuotas vs. precio contado de esa tienda.</div>
<ul>{res}</ul>
<table><tr><th>Tienda</th><th>Contado</th><th>Cuota más baja</th><th>Total en cuotas</th><th>Recargo</th></tr>
{''.join(filas)}</table></body></html>"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(doc)
