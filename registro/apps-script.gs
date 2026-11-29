/**
 * Chetek: guarda los registros de la página web en esta planilla de Google.
 * Proyecto de Apps Script (script.new) con el ID de la planilla abajo. Después: Implementar → Nueva implementación → App web,
 * "Ejecutar como: yo" y "Quién tiene acceso: cualquier persona". La dirección que da va en web/config.js (REGISTRO_URL).
 * Los datos quedan solo en esta planilla privada; nunca en el repositorio.
 */
const PLANILLA_ID = "1HAkb_BosQvp-OCPOpgdyID3aGUQwX_G3ajhU0AzrS_c"; // planilla "Chetek registros"
const HOJA = "Registros";
const HOJA_VISTAS = "Productos vistos";
const COLUMNAS_VISTAS = ["Fecha", "Celular", "WhatsApp", "Producto", "Categoría", "Llegó desde"];
const COLUMNAS = ["Fecha", "Nombre", "Celular", "WhatsApp", "Quiere alertas", "Aceptó política", "Producto que miraba", "Llegó desde", "Versión política"];

function doPost(e) {
  const p = (e && e.parameter) || {};
  const cel = String(p.celular || "").replace(/\D/g, "");
  if (p.tipo === "vista") return anotarVista(p, cel);
  if (p.web || !/^5959\d{8}$/.test(cel) || p.acepto !== "si") return respuesta("ignorado");
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(HOJA) || libro.insertSheet(HOJA);
    if (hoja.getLastRow() === 0) { hoja.appendRow(COLUMNAS); hoja.setFrozenRows(1); }
    hoja.appendRow([
      new Date(),
      texto(p.nombre, 80),
      "'0" + cel.slice(3),
      "https://wa.me/" + cel,
      p.alertas === "si" ? "Sí" : "No",
      "Sí",
      texto(p.producto, 120),
      texto(p.origen, 60),
      texto(p.politica, 20),
    ]);
  } finally {
    lock.releaseLock();
  }
  return respuesta("ok");
}

// Cada producto que abre una persona ya registrada (pestaña "Productos vistos").
function anotarVista(p, cel) {
  if (p.web || !/^5959\d{8}$/.test(cel) || !p.producto) return respuesta("ignorado");
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(HOJA_VISTAS) || libro.insertSheet(HOJA_VISTAS);
    if (hoja.getLastRow() === 0) { hoja.appendRow(COLUMNAS_VISTAS); hoja.setFrozenRows(1); }
    hoja.appendRow([new Date(), "'0" + cel.slice(3), "https://wa.me/" + cel, texto(p.producto, 120), texto(p.categoria, 40), texto(p.origen, 60)]);
  } finally {
    lock.releaseLock();
  }
  return respuesta("ok");
}

// Evita que un texto empiece con =, +, - o @ (la planilla lo tomaría como fórmula).
function texto(s, max) {
  return String(s || "").replace(/[\r\n\t]+/g, " ").trim().slice(0, max).replace(/^[=+\-@]/, "'$&");
}

function respuesta(estado) {
  return ContentService.createTextOutput(JSON.stringify({ estado })).setMimeType(ContentService.MimeType.JSON);
}
