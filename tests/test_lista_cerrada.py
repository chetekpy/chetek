"""La lista cerrada (plan 12): el índice que baja la página no dice qué tienda tiene qué precio, las ofertas van aparte
en cajones, y el pase y la firma de la subida no se dejan falsificar. Corre con Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
COLUMNAS = ["grupo", "categoria", "producto", "tienda", "titulo_tienda", "contado", "precio_lista", "plan_cuota_mas_baja",
            "total_financiado", "recargo_pct", "planes", "url", "tipo_cuotas", "bancos_cuotas", "imagen", "en_stock", "aviso"]


def node(codigo, *args):
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    r = subprocess.run(["node", "--input-type=module", "-e", codigo, *args], capture_output=True, text=True, cwd=RAIZ)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module")
def armado(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("datos")
    (carpeta / "reporte").mkdir()

    def fila(grupo, nombre, tienda, contado, cuota):
        f = dict(grupo=grupo, categoria="celulares", producto=nombre, tienda=tienda, titulo_tienda=nombre, contado=contado,
                 plan_cuota_mas_baja=f"12 x Gs. {cuota:,}".replace(",", "."), total_financiado=12 * cuota, tipo_cuotas="propia",
                 url=f"https://{tienda}.example/{grupo}", en_stock="1")
        return ",".join(str(f.get(c, "")) for c in COLUMNAS)

    comparables, solas = [",".join(COLUMNAS)], [",".join(COLUMNAS)]
    for i in range(520):
        comparables.append(fila(f"g{i}", f"Celular Prueba {i}", "tiendabarata", 1000000 + i * 1000, 111000 + i))
        comparables.append(fila(f"g{i}", f"Celular Prueba {i}", "tiendacara", 1777000 + i * 1000, 99000 + i))
    for i in range(5):
        solas.append(fila(f"g{900 + i}", f"Celular Solo {i}", "tiendasola", 3333000 + i, 310000 + i))
    (carpeta / "reporte" / "comparacion.csv").write_text("\n".join(comparables), encoding="utf-8")
    (carpeta / "reporte" / "exclusivas.csv").write_text("\n".join(solas), encoding="utf-8")
    (carpeta / "reporte" / "info.json").write_text(json.dumps({"fecha": "2026-12-29"}), encoding="utf-8")
    return node("""
import { armar } from "./herramientas/armar_indice.mjs";
import { cajon, CAJONES } from "./web/functions/_comun.js";
const { v, indice, indiceUnicas, cajones } = await armar(process.argv[1]);
console.log(JSON.stringify({ v, indice, indiceUnicas, cajones: Object.fromEntries(cajones), cajonDe: Object.fromEntries(["g7", "ug900"].map((i) => [i, cajon(i)])), CAJONES }));
""", str(carpeta))


def test_el_indice_no_dice_que_tienda_tiene_que_precio(armado):
    texto = json.dumps([armado["indice"], armado["indiceUnicas"]])
    assert "example" not in texto  # ningún enlace a la tienda
    p = next(e for e in armado["indice"]["prods"] if e["n"] == "Celular Prueba 7")
    assert sorted(p["t"]) == ["tiendabarata", "tiendacara"]  # se sabe en cuáles está...
    assert "1784000" not in json.dumps(p) and "111007" not in json.dumps(p)  # ...pero no el precio de la que no gana
    assert p["g"][:2] == [12, 99007]  # la cuota más baja, que ya se veía sin registro
    assert "tiendaNombre" not in texto and "contado" not in texto
    sola = armado["indiceUnicas"]["prods"][0]
    assert "d" not in sola and "g" not in sola  # de una sola tienda no se muestra ningún precio sin registro


def test_las_ofertas_van_en_su_cajon(armado):
    c = armado["cajonDe"]["g7"]
    assert c.startswith("b") and len(c) == 5 and int(c[1:]) < armado["CAJONES"]
    filas = armado["cajones"][c]["g7"]["f"]
    assert sorted(f[COLUMNAS.index("tienda")] for f in filas) == ["tiendabarata", "tiendacara"]
    assert armado["cajones"][c]["g7"]["a"]  # la tienda de la cuota prometida, para quien llega de un anuncio
    sola = armado["cajones"][armado["cajonDe"]["ug900"]]["ug900"]
    assert len(sola["f"]) == 1 and "a" not in sola
    assert sum(len(x) for x in armado["cajones"].values()) == 525


def test_la_version_es_estable(armado):
    assert len(armado["v"]) == 12 and armado["indice"]["v"] == armado["indiceUnicas"]["v"] == armado["v"]


def test_el_pase_no_se_falsifica():
    r = node("""
import { darPase, leerPase, sitioPermitido } from "./web/functions/_comun.js";
import { vieneDeGitHub } from "./web/functions/api/cargar.js";
const ahora = Date.UTC(2026, 11, 31), pase = await darPase("clave", ahora), otro = pase.slice(0, -1) + (pase.endsWith("A") ? "B" : "A");
const u = (h) => new URL(`https://${h}/api/producto`);
console.log(JSON.stringify({
  bueno: !!(await leerPase("clave", pase, ahora)), tocado: !!(await leerPase("clave", otro, ahora)),
  otraClave: !!(await leerPase("otra", pase, ahora)), vencido: !!(await leerPase("clave", pase, ahora + 401 * 864e5)),
  vacio: !!(await leerPase("clave", "", ahora)),
  sitio: sitioPermitido(u("chetekcompara.com"), {}), copia: sitioPermitido(u("abc.chetek.pages.dev"), {}),
  extra: sitioPermitido(u("abc.chetek.pages.dev"), { SITIO_EXTRA: "abc.chetek.pages.dev" }),
  sinFirma: await vieneDeGitHub(""), firmaFalsa: await vieneDeGitHub("Bearer a.b.c"),
  firmaAjena: await vieneDeGitHub("Bearer " + [{ alg: "RS256", kid: "x" }, { iss: "https://token.actions.githubusercontent.com", aud: "chetek-lista", repository: "otro/repo", ref: "refs/heads/main", exp: 9e9 }, "x"].map((o) => btoa(JSON.stringify(o))).join(".")),
}));
""")
    assert r == dict(bueno=True, tocado=False, otraClave=False, vencido=False, vacio=False, sitio=True, copia=False, extra=True,
                     sinFirma=False, firmaFalsa=False, firmaAjena=False)


def test_las_ofertas_no_quedan_en_archivos_de_la_pagina():
    assert not (RAIZ / "web" / "functions" / "privado").exists() and not (RAIZ / "web" / "privado").exists()
    armar = (RAIZ / "herramientas" / "armar_indice.mjs").read_text(encoding="utf-8")
    assert armar.count("writeFileSync") == 3  # el import y los dos índices
    for flujo in ("recoleccion-semanal.yml", "publicar-web.yml"):
        texto = (RAIZ / ".github" / "workflows" / flujo).read_text(encoding="utf-8")
        assert "armar_indice.mjs ../datos --subir https://chetekcompara.com" in texto and "id-token: write" in texto
