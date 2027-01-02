"""Toques al enlace de cada tienda (23/12/2026): qué manda la página, qué acepta la planilla y el resumen."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "herramientas"))
import resumen_salidas as r  # noqa: E402

from chetek.report import CATEGORIAS  # noqa: E402
from chetek.tiendas import TIENDAS  # noqa: E402

GS = (RAIZ / "registro" / "apps-script.gs").read_text(encoding="utf-8")
GS = re.sub(r'HUELLA_CLAVE = "\w+"', f'HUELLA_CLAVE = "{hashlib.sha256(b"clave-prueba").hexdigest()}"', GS)  # la clave de las pruebas
PLANILLA = """
const vm = require("vm"), fs = require("fs"), { gs, pedidos } = JSON.parse(fs.readFileSync(0, "utf8"));
const hojas = {};
const hoja = () => { const f = []; return { f, getLastRow: () => f.length, appendRow: (x) => f.push([...x]), setFrozenRows() {},
  getRange: (i, j, n = 1, m = 1) => typeof i === "string" ? { setNumberFormat() {} } : {
    getValues: () => f.slice(i - 1, i - 1 + n).map((x) => x.slice(j - 1, j - 1 + m)),
    getValue: () => f[i - 1][j - 1], setValue: (v) => { f[i - 1][j - 1] = v; },
    setValues: (v) => v.forEach((x, k) => { f[i - 1 + k] = [...x]; }) } }; };
const libro = { getSheetByName: (n) => hojas[n], insertSheet: (n) => (hojas[n] = hoja()), getNumSheets: () => 1 };
const c = { SpreadsheetApp: { openById: () => libro, flush() {} }, LockService: { getScriptLock: () => ({ tryLock: () => true, waitLock() {}, releaseLock() {} }) },
  Utilities: { formatDate: () => "2027-01-05", DigestAlgorithm: {}, Charset: {}, computeDigest: (_, t) => [...new Int8Array(require("crypto").createHash("sha256").update(t).digest())] }, ContentService: { MimeType: {}, createTextOutput: (t) => ({ setMimeType: () => t }) } };
vm.createContext(c); vm.runInContext(gs, c);
const estados = pedidos.map((parameter) => JSON.parse(c.doPost({ parameter })).estado);
console.log(JSON.stringify({ estados, hojas: Object.fromEntries(Object.entries(hojas).map(([k, h]) => [k, h.f])) }));
"""


def planilla(*pedidos):
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    p = subprocess.run(["node", "-e", PLANILLA], input=json.dumps({"gs": GS, "pedidos": pedidos}), capture_output=True, text=True,
                       encoding="utf-8", check=True)
    return json.loads(p.stdout)


def _sal(**kw):
    return {"tipo": "salida", "tienda": "tupi", "categoria": "celulares", "cuota": "si", "contado": "no", **kw}


def test_la_planilla_suma_por_dia_tienda_categoria_y_si_ganaba():
    d = planilla(_sal(), _sal(), _sal(cuota="no"), _sal(tienda="alex"))
    assert d["estados"] == ["ok"] * 4 and list(d["hojas"]) == ["Salidas"]
    assert d["hojas"]["Salidas"][1:] == [["2027-01-05", "tupi", "celulares", "Sí", "No", 2], ["2027-01-05", "tupi", "celulares", "No", "No", 1],
                                         ["2027-01-05", "alex", "celulares", "Sí", "No", 1]]


def test_la_planilla_ignora_lo_desconocido():
    d = planilla(_sal(tienda="=1+1"), _sal(tienda=""), _sal(categoria="perfumes"), _sal(cuota="quizas"), _sal(contado="constructor"), {"tipo": "salida"})
    assert set(d["estados"]) == {"ignorado"} and d["hojas"] == {}


def test_lo_que_ya_contaba_sigue_igual():
    d = planilla({"tipo": "paso", "paso": "visita", "origen": "ig"}, {"tipo": "paso", "paso": "visita", "origen": "ig"})
    assert d["hojas"]["Embudo"][1] == ["2027-01-05", "ig", 2, 0, 0, 0, 0, 0, 0, 0, 0, 0]


def test_la_planilla_conoce_todas_las_tiendas_y_categorias():
    lista = lambda n: set(re.findall(r'"(\w+)"', re.search(rf"const {n} = \[(.*?)\]", GS, re.S).group(1)))
    assert set(TIENDAS) <= lista("TIENDAS_SALIDAS") and set(CATEGORIAS) == lista("CATEGORIAS_SALIDAS")


def test_resumen_por_mes_y_tienda():
    sal = ('Fecha,Tienda,Categoría,Era la cuota más baja,Era el contado más bajo,Toques al enlace\n2027-01-05,tupi,celulares,Sí,No,3\n'
           '2027-01-06,tupi,audio,No,Sí,2\n2026-12-31,tupi,audio,No,No,9\n2027-01-06,alex,audio,No,No,1\n')
    fila = lambda g, t, c, q="", tipo="propia", stock="1", aviso="": f"{g},{t},{c},{q},{tipo},{stock},{aviso}\n"
    comp = "grupo,tienda,contado,plan_cuota_mas_baja,tipo_cuotas,en_stock,aviso\n" + (
        fila(1, "tupi", 100, "12 x Gs. 10") + fila(1, "alex", 90, "12 x Gs. 11") + fila(1, "nissei", 95, "24 x Gs. 4", "tarjeta") + fila(1, "olier", 50, stock="0")
        + fila(2, "tupi", 80, aviso="outlet") + fila(2, "alex", 90) + fila(2, "nissei", 90))
    d = {f[1]: f[2:] for f in r.resumen(sal, comp, "2027-01")}
    assert d["Tupi"] == [5, 3, 2, 2, 1, 0, 1]  # la cuota de Nissei es con tarjeta; el outlet no gana
    assert d["Alex"] == [1, 0, 0, 2, 0, 2, 2]
    assert d["Nissei"] == [0, 0, 0, 2, 0, 1, 1] and d["Olier"] == [0, 0, 0, 1, 0, 0, 0]


# --- La página, en un navegador de verdad (como test_posicion.py) ---
CSV = """grupo,producto,categoria,tienda,titulo_tienda,contado,precio_lista,plan_cuota_mas_baja,total_financiado,recargo_pct,url,tipo_cuotas,bancos_cuotas,imagen,en_stock,aviso
1,Samsung A17 128GB,celulares,alex,x,1000000,,18 x Gs. 99000,1782000,,https://x.test/alex,propia,,,1,
1,Samsung A17 128GB,celulares,tupi,x,1100000,,18 x Gs. 89000,1602000,,https://x.test/tupi,propia,,,1,
"""


@pytest.fixture(scope="module")
def navegador():
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as p:
        for canal in ("msedge", "chrome", None):
            try:
                b = p.chromium.launch(channel=canal)
                break
            except Exception:
                continue
        else:
            pytest.skip("sin navegador")
        yield b
        b.close()


def tocar(navegador, sitio="https://chetekcompara.com", consulta="", falla=False, veces=1):
    """Entra ya registrada, abre la tabla y toca las tiendas. Devuelve (toques mandados, tiendas abiertas, dirección final)."""
    import mimetypes
    from urllib.parse import parse_qsl, urlparse
    mandados = []

    def servir(ruta):
        q = ruta.request
        u = urlparse(q.url)
        if q.method == "POST":  # nada llega a la planilla de verdad
            d = dict(parse_qsl(q.post_data or ""))
            if d.get("tipo") == "salida":
                mandados.append(d)
            return ruta.abort() if falla else ruta.fulfill(status=200, body='{"estado":"ok"}')
        if u.hostname == "x.test":
            return ruta.fulfill(status=200, body="tienda", content_type="text/html")
        if u.path.endswith("comparacion.csv"):
            return ruta.fulfill(status=200, body=CSV, content_type="text/csv")
        f = RAIZ / "web" / ("index.html" if u.path == "/" else u.path.lstrip("/"))
        if u.hostname != urlparse(sitio).hostname or not f.is_file():
            return ruta.fulfill(status=404, body="")
        ruta.fulfill(status=200, body=f.read_bytes(), content_type="text/javascript" if f.suffix == ".js" else mimetypes.guess_type(f.name)[0] or "text/plain")

    # sin la marca de navegador automático, que la página toma por robot
    ctx = navegador.new_context(user_agent="Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile Safari/537.36")
    ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', { get: () => false });"
                        "localStorage.setItem('chetek_registro_v1', JSON.stringify({ t: 1, s: 'llave-de-prueba' }));")
    ctx.route("**/*", servir)
    pag = ctx.new_page()
    pag.goto(f"{sitio}/{consulta}")
    pag.fill("#q", "Samsung A17")
    pag.click("#sug a >> nth=0")
    pag.wait_for_selector(".rastreo", state="detached")
    pag.wait_for_selector("#lista a")  # ya registrada: la lista está abierta
    abiertas = 0
    for _ in range(veces):
        for t in ("alex", "tupi"):
            with ctx.expect_page() as nueva:
                pag.click(f"#lista a[href$='/{t}']")
            assert nueva.value.url.endswith(t)
            nueva.value.close()
            abiertas += 1
    pag.wait_for_timeout(200)
    url = pag.url
    ctx.close()
    return mandados, abiertas, url


def test_un_toque_por_producto_y_tienda_sin_datos_personales(navegador):
    mandados, abiertas, _ = tocar(navegador, veces=2)
    assert abiertas == 4
    assert mandados == [{"tipo": "salida", "tienda": "alex", "categoria": "celulares", "cuota": "no", "contado": "si"},
                        {"tipo": "salida", "tienda": "tupi", "categoria": "celulares", "cuota": "si", "contado": "no"}]


def test_si_el_contador_falla_la_tienda_se_abre_igual(navegador):
    assert tocar(navegador, falla=True)[1] == 2


def test_no_cuenta_copias_de_prueba_ni_telefonos_del_equipo(navegador):
    assert tocar(navegador, sitio="https://prueba.chetek.pages.dev")[0] == []
    mandados, _, url = tocar(navegador, consulta="?equipo=1")
    assert mandados == [] and "equipo" not in url
