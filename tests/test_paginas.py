import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "herramientas"))
import paginas_producto  # noqa: E402
from paginas_producto import generar_paginas, slug  # noqa: E402

CAB = ["grupo", "categoria", "producto", "tienda", "titulo_tienda", "contado", "precio_lista", "plan_cuota_mas_baja",
       "total_financiado", "recargo_pct", "planes", "url", "tipo_cuotas", "bancos_cuotas", "imagen", "en_stock"]


def _reporte(base: Path, filas, fecha="2026-12-03"):
    (base / "reporte").mkdir(parents=True, exist_ok=True)
    with open(base / "reporte" / "comparacion.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CAB)
        for grupo, cat, prod, tienda, contado, imagen, stock in filas:
            w.writerow([grupo, cat, prod, tienda, prod, contado, "", "", "", "", "", "https://t/" + tienda,
                        "", "", imagen, stock])
    (base / "reporte" / "info.json").write_text(json.dumps({"fecha": fecha}))


def test_slug_estable():
    assert slug("Samsung Galaxy A17 128GB") == "samsung-galaxy-a17-128gb"
    assert slug('TV LG 50" 4K Ñandutí / Smart') == "tv-lg-50-4k-nanduti-smart"
    assert len(slug("x" * 200)) == 80


def test_pagina_con_og_y_precio_de_gancho(tmp_path):
    _reporte(tmp_path, [("g1", "celulares", "Samsung A17", "olier", 1500000, "", "1"),
                        ("g1", "celulares", "Samsung A17", "alex", 1290000, "https://a/f.jpg", "1")])
    m = generar_paginas(tmp_path)
    assert m == {"Samsung A17": "samsung-a17"}
    html = (tmp_path / "p" / "samsung-a17" / "index.html").read_text(encoding="utf-8")
    assert '<meta property="og:image" content="https://chetekcompara.com/p/samsung-a17/og.jpg">' in html
    assert "desde Gs. 1.290.000" in html
    assert '<base href="/">' in html


def test_texto_fijo_para_google(tmp_path):
    _reporte(tmp_path, [("g1", "celulares", "Samsung A17", "olier", 1500000, "", "1"), ("g1", "celulares", "Samsung A17", "alex", 1290000, "", "1"),
                        ("g1", "celulares", "Samsung A17", "koala", 1000000, "", "0"),
                        ("g2", "heladeras", "Heladera <B>", "olier", 900000, "", "1"), ("g2", "heladeras", "Heladera <B>", "alex", 900000, "", "1")])
    m = generar_paginas(tmp_path)
    fijo = lambda n: (tmp_path / "p" / m[n] / "index.html").read_text(encoding="utf-8").split('<p class="extra" id="fijo">')[1].split("</p>")[0]
    assert fijo("Samsung A17") == ("Samsung A17: comparamos su precio en 3 tiendas de Paraguay. Al contado hay Gs. 210.000 de diferencia entre 2 de ellas. "
                                   "Precios del 03/12/2026, confirmá siempre en la tienda.")
    assert fijo("Heladera <B>").startswith("Heladera &lt;B&gt;: comparamos su precio en 2 tiendas de Paraguay. Al contado cuesta lo mismo.")


def test_gancho_ignora_tiendas_sin_stock(tmp_path):
    _reporte(tmp_path, [("g1", "celulares", "Samsung A17", "olier", 1500000, "", "1"),
                        ("g1", "celulares", "Samsung A17", "alex", 1000000, "", "0")])
    generar_paginas(tmp_path)
    html = (tmp_path / "p" / "samsung-a17" / "index.html").read_text(encoding="utf-8")
    assert "desde Gs. 1.500.000" in html and "1.000.000" not in html


def test_nombre_raro_queda_escapado(tmp_path):
    nombre = 'Heladera <X> "408L" </script>'
    _reporte(tmp_path, [("g1", "heladeras", nombre, "olier", 3000000, "", ""),
                        ("g1", "heladeras", nombre, "alex", 3100000, "", "")])
    generar_paginas(tmp_path)
    html = (tmp_path / "p" / "heladera-x-408l-script" / "index.html").read_text(encoding="utf-8")
    assert "<X>" not in html and "&lt;X&gt;" in html
    assert html.count("</script>") == html.count("<script")  # el nombre no cierra ningún <script>


def test_slug_repetido_suma_numero_y_se_recuerda(tmp_path):
    _reporte(tmp_path, [("g1", "celulares", "Moto G 5G", "olier", 1, "", ""),
                        ("g2", "celulares", "Moto G-5G", "alex", 2, "", "")])
    assert generar_paginas(tmp_path) == {"Moto G 5G": "moto-g-5g", "Moto G-5G": "moto-g-5g-2"}
    _reporte(tmp_path, [("g2", "celulares", "Moto G-5G", "alex", 2, "", "")])
    assert generar_paginas(tmp_path) == {"Moto G-5G": "moto-g-5g-2"}


def test_producto_que_ya_no_esta_conserva_su_pagina(tmp_path):
    _reporte(tmp_path, [("g1", "celulares", "A", "olier", 1, "", ""), ("g2", "celulares", "B", "olier", 2, "", "")],
             fecha="2026-11-30")
    generar_paginas(tmp_path)
    _reporte(tmp_path, [("g1", "celulares", "A", "olier", 1, "", "")], fecha="2026-12-03")
    generar_paginas(tmp_path)
    assert (tmp_path / "p" / "b" / "index.html").exists()
    indice = json.loads((tmp_path / "p" / "indice.json").read_text(encoding="utf-8"))
    assert indice["b"]["fecha"] == "2026-11-30" and indice["a"]["fecha"] == "2026-12-03"


def test_sitemap_y_descripcion_para_google(tmp_path):
    """04/12: mapa del sitio para Google y descripción con el gancho de cada página."""
    _reporte(tmp_path, [("g1", "celulares", "Samsung A17", "olier", 1500000, "", "1"),
                        ("g1", "celulares", "Samsung A17", "alex", 1290000, "", "1")], fecha="2026-12-03")
    generar_paginas(tmp_path)
    mapa = (tmp_path / "p" / "sitemap.xml").read_text(encoding="utf-8")
    assert mapa.startswith('<?xml version="1.0" encoding="UTF-8"?>')
    assert "<loc>https://chetekcompara.com/</loc>" in mapa and "<loc>https://chetekcompara.com/olfita/</loc>" in mapa
    assert "<loc>https://chetekcompara.com/p/samsung-a17/</loc><lastmod>2026-12-03</lastmod>" in mapa
    html = (tmp_path / "p" / "samsung-a17" / "index.html").read_text(encoding="utf-8")
    assert '<meta name="description" content="Samsung A17: desde Gs. 1.290.000 al contado en 2 tiendas de Paraguay.' in html
    assert '<link rel="canonical" href="https://chetekcompara.com/p/samsung-a17/">' in html


def test_paginas_por_categoria(tmp_path):
    """04/12: /precios/<categoría>/ en HTML estático para Google, con enlaces a cada producto y en el mapa del sitio."""
    _reporte(tmp_path, [("g1", "heladeras", "Heladera A", "olier", 3000000, "", "1"),
                        ("g1", "heladeras", "Heladera A", "alex", 3100000, "", "1"),
                        ("g2", "celulares", "Cel B", "olier", 1000000, "", "1")], fecha="2026-12-03")
    generar_paginas(tmp_path)
    html = (tmp_path / "precios" / "heladeras" / "index.html").read_text(encoding="utf-8")
    assert "<title>Heladeras: precios en Paraguay, 2 tiendas | Chetek</title>" in html
    assert 'href="/p/heladera-a/"' in html and "Alex, Olier" in html
    assert 'href="/precios/celulares/"' in html  # enlaza a las otras categorías
    mapa = (tmp_path / "p" / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://chetekcompara.com/precios/heladeras/</loc>" in mapa
    prod = (tmp_path / "p" / "heladera-a" / "index.html").read_text(encoding="utf-8")
    assert '<a href="/precios/heladeras/">Ver precios de todas las heladeras →</a>' in prod


def test_textos_sobre_los_precios(tmp_path):
    """Todas las páginas usan el aviso vigente, con la fecha de los precios."""
    import re

    (tmp_path / "reporte").mkdir()
    (tmp_path / "reporte" / "info.json").write_text('{"fecha": "2026-12-22"}', encoding="utf-8")
    (tmp_path / "reporte" / "comparacion.csv").write_text(
        "grupo,producto,categoria,tienda,titulo_tienda,contado,precio_lista,plan_cuota_mas_baja,total_financiado,recargo_pct,url,tipo_cuotas,bancos_cuotas,imagen,en_stock,aviso\n"
        "1,Samsung A17,celulares,alex,x,1000000,,12 x Gs. 100000,1200000,,https://x.test/1,propia,,,1,\n"
        "1,Samsung A17,celulares,bristol,x,1100000,,,,,https://x.test/2,,,,1,\n", encoding="utf-8")
    vieja = tmp_path / "p" / "producto-que-ya-no-esta" / "index.html"
    vieja.parent.mkdir(parents=True)
    vieja.write_text("".join(f"<p>{viejo}</p>" for viejo, _ in paginas_producto.CAMBIOS), encoding="utf-8")
    paginas_producto.generar_paginas(tmp_path)
    web = Path(paginas_producto.__file__).resolve().parent.parent / "web"
    paginas = [web / n for n in ("index.html", "visto.html", "privacidad.html", "404.html", "app.js", "caso.js", "datos.js")]
    paginas += list((tmp_path / "p").glob("*/index.html")) + list((tmp_path / "precios").glob("*/index.html"))
    assert len(paginas) == 10
    # Lo del grupo se cuenta solo en la política, también en las páginas de productos que ya no están (29/12/2026).
    for p in paginas + [web / "casos.html"]:
        assert p.name == "privacidad.html" or "su grupo" not in p.read_text(encoding="utf-8"), p
    for p in paginas:
        assert not re.search(r"precios tomados|páginas? web (pública )?de|que publican|publica cuotas|se toman de|dos veces por semana",
                             p.read_text(encoding="utf-8"), re.I), p
    assert "Precios al 22/12/2026. Pueden cambiar: confirmá siempre" in (tmp_path / "precios" / "celulares" / "index.html").read_text(encoding="utf-8")
