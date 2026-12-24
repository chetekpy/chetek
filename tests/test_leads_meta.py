"""Registros del formulario de Meta (24/12/2026): Meta entrega de a 100 y hay que traer también lo que sigue."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

GS = (Path(__file__).resolve().parent.parent / "registro" / "apps-script.gs").read_text(encoding="utf-8")
META = """
const vm = require("vm"), fs = require("fs"), { gs, total, ya } = JSON.parse(fs.readFileSync(0, "utf8"));
const V = "https://graph.facebook.com/", filas = Array.from({ length: ya }, (_, i) => ["meta-" + i]), nuevas = [];
const leads = Array.from({ length: total }, (_, i) => ({ id: String(i), created_time: "2026-12-20T12:00:00+0000", ad_name: "Form lista", field_data: [] }));
const fetch = (u) => {
  const x = u.replace(/^https:\\/\\/graph\\.facebook\\.com\\/v[\\d.]+\\//, "");
  let r = { access_token: "P" };
  if (x.startsWith("https://")) r = { error: { message: "(#100) Tried accessing nonexisting field (created_time)" } };
  else if (x.includes("/leadgen_forms")) r = { data: [{ id: "F" }] };
  else if (x.startsWith("F/leads")) {
    const a = Number(new URL(u).searchParams.get("after") || 0), fin = Math.min(a + 100, total);
    r = { data: leads.slice(a, fin), paging: { cursors: { after: String(fin) } } };
    // El enlace de Meta puede venir con otra versión que la pedida.
    if (fin < total) r.paging.next = V + "v99.0/F/leads?access_token=X&limit=100&after=" + fin;
  }
  return { getContentText: () => JSON.stringify(r) };
};
const hoja = { getLastRow: () => 1 + filas.length, getRange: () => ({ getValues: () => filas, setValues: (v) => nuevas.push(...v) }) };
const c = { UrlFetchApp: { fetch }, PropertiesService: { getScriptProperties: () => ({ getProperty: () => "T" }) },
  LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) }, SpreadsheetApp: { openById: () => ({ getSheetByName: () => hoja }), flush() {} } };
vm.createContext(c); vm.runInContext(gs, c); c.traerLeadsMeta();
console.log(JSON.stringify(nuevas.map((f) => f[f.length - 1])));
"""


@pytest.mark.parametrize("total,ya", [(100, 0), (101, 100), (145, 100), (250, 0), (145, 145)])
def test_trae_todos_los_registros_sin_repetir(total, ya):
    if not shutil.which("node"):
        pytest.skip("hace falta Node")
    p = subprocess.run(["node", "-e", META], input=json.dumps({"gs": GS, "total": total, "ya": ya}), capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    assert sorted(json.loads(p.stdout)) == sorted(f"meta-{i}" for i in range(ya, total))
