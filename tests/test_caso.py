"""La revelación y "Compartir mi caso" (web/caso.js): qué se dice en cada caso y que lo compartido no delate nada."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"
CORRER = r"""
const e = JSON.parse(require("fs").readFileSync(0, "utf8")); global.window = {};
(0, eval)(e.datos.replace("window.ChetekDatos = {", "window.ChetekDatos = { armarProductos, parseCSV,"));
import("data:text/javascript;base64," + Buffer.from(e.caso).toString("base64")).then(async (C) => {
  const D = window.ChetekDatos, p = (await D.armarProductos(await D.parseCSV(e.csv), e.unica))[0];
  console.log(JSON.stringify(C.leer(p, e.anuncio, e.como)));
});
"""


def leer(*ofertas, unica=False, anuncio=False, como="cuotas"):
    """ofertas: (tienda, contado, cuota, tipo, en_stock)"""
    if not shutil.which("node"):
        pytest.skip("hace falta node")
    filas = ["grupo,producto,categoria,tienda,titulo_tienda,contado,precio_lista,plan_cuota_mas_baja,total_financiado,recargo_pct,url,tipo_cuotas,bancos_cuotas,imagen,en_stock,aviso"]
    for t, contado, cuota, tipo, stock in ofertas:
        n, monto = (cuota or (0, 0))
        filas.append(f"1,Samsung A17,celulares,{t},x,{contado},,{f'{n} x Gs. {monto}' if cuota else ''},{n * monto if cuota else ''},,https://x,{tipo},,,{stock},")
    r = subprocess.run(["node", "-e", CORRER], capture_output=True, text=True, encoding="utf-8", input=json.dumps({
        "datos": (WEB / "datos.js").read_text(encoding="utf-8"), "caso": (WEB / "caso.js").read_text(encoding="utf-8"),
        "csv": "\n".join(filas), "unica": unica, "anuncio": anuncio, "como": como}))
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    if d:
        compartido = json.dumps([d["lam"], d["mensaje"]], ensure_ascii=False).lower()
        for t, contado, *_ in ofertas:
            assert t not in compartido and f"{contado:,}".replace(",", ".") not in compartido
    return d


DISTINTAS = [("gonzalezgimenez", 1300000, (18, 80000), "propia", 1), ("hogarfeliz", 1000000, (18, 95000), "propia", 1), ("alex", 1200000, (12, 130000), "propia", 1)]


def test_cada_eleccion_destapa_lo_suyo_y_lo_otro_queda_como_dato():
    d = leer(*DISTINTAS)
    assert d["quien"] == "González Giménez" and d["antes"] == "La cuota más baja está en" and "Hogar Feliz" in d["dato"]
    d = leer(*DISTINTAS, como="contado")
    assert d["quien"] == "Hogar Feliz" and d["detalle"] == "al contado" and "1.000.000" in d["precio"] and "González Giménez" in d["dato"]


def test_el_caso_habla_de_lo_que_eligio():
    d = leer(*DISTINTAS)  # la de 12 cuotas no se compara con las de 18, ni se menciona el contado
    assert "cuota más baja" in d["mensaje"] and "15.000 de diferencia|por mes, en 18 cuotas" in d["lam"]["medio"]
    assert "contado" not in json.dumps([d["lam"], d["mensaje"]])
    d = leer(*DISTINTAS, como="contado")
    assert d["lam"]["frase"].replace("|", " ") == "¡Encontré el precio más bajo!" and "300.000 de diferencia|al contado" in d["lam"]["medio"]
    # sin otra tienda con las mismas cuotas (las de tarjeta no cuentan), no hay diferencia que decir
    d = leer(("tupi", 1000000, (18, 80000), "propia", 1), ("alex", 1300000, (12, 130000), "propia", 1), ("nissei", 1400000, (18, 99000), "tarjeta", 1))
    assert d["lam"]["medio"] == "Chequeé 3 tiendas."


def test_empate_nombra_a_todas_y_si_son_muchas_las_cuenta():
    dos = [("tupi", 1000000, (18, 80000), "propia", 1), ("alex", 1300000, (18, 80000), "propia", 1)]
    assert leer(*dos, ("olier", 1300000, (18, 90000), "propia", 1))["quien"] == "Tupi y Alex"
    assert leer(*dos)["quien"] == "La cuota es la misma"
    assert leer(*dos, ("pits", 1400000, (18, 80000), "propia", 1), ("olier", 1500000, (18, 80000), "propia", 1),
                ("koala", 1500000, (18, 90000), "propia", 1))["quien"] == "4 tiendas"


def test_casi_lo_mismo_hasta_3_por_ciento_y_50_mil_en_lo_que_eligio():
    o = [("tupi", 1000000, (18, 80000), "propia", 1), ("alex", 1020000, (18, 81000), "propia", 1)]
    d = leer(*o)
    assert d["quien"] == "La cuota es casi la misma" and "Tupi" in d["detalle"] and "más baja" not in json.dumps(d["lam"], ensure_ascii=False)
    assert leer(*o, como="contado")["quien"] == "Cuestan casi lo mismo"
    # 3% de algo caro es mucha plata
    assert "parejo" not in leer(("tupi", 50000000, None, "", 1), ("alex", 51000000, None, "", 1))
    o[1] = ("alex", 1020000, (18, 99000), "propia", 1)
    assert "19.000 de diferencia|por mes" in leer(*o)["lam"]["medio"] and leer(*o, como="contado")["parejo"]
    # distinta cantidad de cuotas: no se dice que es la misma
    o[1] = ("alex", 1020000, (20, 80000), "propia", 1)
    assert "parejo" not in leer(*o)


def test_una_sola_tienda_y_una_sola_con_stock():
    d = leer(("tupi", 1000000, (18, 80000), "propia", 1), unica=True)
    assert d["quien"] == "Tupi" and d["lam"]["frase"] == "¡Lo encontré!"
    d = leer(("tupi", 1000000, None, "", 0), ("alex", 1300000, None, "", 1))
    assert d["quien"] == "Alex" and "una sola lo tiene" in d["lam"]["medio"]


def test_sin_cuotas_solo_tarjeta_y_sin_stock():
    d = leer(("tupi", 1000000, None, "", 1), ("alex", 1300000, None, "", 1))
    assert d["quien"] == "Tupi" and d["detalle"] == "al contado"
    d = leer(("tupi", 1000000, None, "", 1), ("nissei", 1300000, (18, 72222), "tarjeta", 1))
    assert d["quien"] == "Nissei" and d["precio"] == "18 cuotas"
    assert leer(("tupi", 1000000, None, "", 0), ("alex", 1300000, None, "", 0)) is None


def test_quien_llega_de_un_anuncio_ya_vio_la_cuota_y_descubre_el_contado():
    o = [("tupi", 1000000, (18, 99000), "propia", 1), ("alex", 1300000, (18, 80000), "propia", 1)]
    assert leer(*o)["quien"] == "Alex" and leer(*o, anuncio=True)["quien"] == "Tupi"


def test_lo_compartido_se_arma_sin_la_tienda():
    js = (WEB / "caso.js").read_text(encoding="utf-8")
    assert "lamina({ nombre: p.visible, imagen: p.imagen, lam: d.lam, fecha })" in js
    assert 'CIERRE = "¿Y vos, ya chequeaste con Olfita?"' in js and "Adivinás" not in js
    assert "¡Encontré el|precio más bajo!" in js and "¡Encontré la|cuota más baja!" in js and "const DURA = 2400, CORTA = 1500" in js


def test_el_intermediario_de_fotos_solo_sirve_a_las_tiendas():
    js = (WEB / "functions" / "foto.js").read_text(encoding="utf-8")
    assert 'u.protocol !== "https:"' in js and "!TIENDAS.has(u.hostname)" in js and 'redirect: "manual"' in js
