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
// Clave para que el agente de redes lea el resumen semanal (solo fechas y origen, nunca nombres ni celulares).
const CLAVE_RESUMEN = "duWAKitRUKq8rdIQY50QgEt9";
const COLUMNAS = ["Fecha", "Nombre", "Celular", "WhatsApp", "Quiere alertas", "Aceptó política", "Producto que miraba", "Llegó desde", "Versión política", "Correo (Google)"];
// "Seguir con Google": mismo ID de cliente que GOOGLE_CLIENT_ID en web/config.js.
const GOOGLE_CLIENT_ID = "232041332201-e4pk7iac2i81650v44f000lvv0vj0g8t.apps.googleusercontent.com";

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
    if (hoja.getRange(1, COLUMNAS.length).getValue() === "") hoja.getRange(1, COLUMNAS.length).setValue(COLUMNAS[COLUMNAS.length - 1]);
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
      correoGoogle(p.gtoken),
    ]);
  } finally {
    lock.releaseLock();
  }
  return respuesta("ok");
}

// Resumen para el agente de redes: fecha, "Llegó desde" y producto que miraba, de cada registro. Sin datos personales.
function doGet(e) {
  const p = (e && e.parameter) || {};
  if (p.clave !== CLAVE_RESUMEN) return respuesta("ignorado");
  const hoja = SpreadsheetApp.openById(PLANILLA_ID).getSheetByName(HOJA);
  const n = hoja ? hoja.getLastRow() - 1 : 0;
  const filas = n > 0 ? hoja.getRange(2, 1, n, 8).getValues() : [];
  const registros = filas.filter((f) => f[0] instanceof Date)
    .map((f) => ({ fecha: Utilities.formatDate(f[0], "America/Asuncion", "yyyy-MM-dd"), origen: String(f[7] || "directo"), producto: String(f[6] || "") }));
  return ContentService.createTextOutput(JSON.stringify({ estado: "ok", registros })).setMimeType(ContentService.MimeType.JSON);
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

// Correo de quien entró con Google, solo si Google confirma que el token es válido, es para Chetek y el correo está
// verificado. Si algo falla, el registro se guarda igual, sin correo.
function correoGoogle(token) {
  if (!token || !GOOGLE_CLIENT_ID) return "";
  try {
    const r = UrlFetchApp.fetch("https://oauth2.googleapis.com/tokeninfo?id_token=" + encodeURIComponent(token), { muteHttpExceptions: true });
    if (r.getResponseCode() !== 200) return "";
    const d = JSON.parse(r.getContentText());
    if (d.aud !== GOOGLE_CLIENT_ID || String(d.email_verified) !== "true") return "";
    return texto(d.email, 120);
  } catch (e) {
    return "";
  }
}

// Evita que un texto empiece con =, +, - o @ (la planilla lo tomaría como fórmula).
function texto(s, max) {
  return String(s || "").replace(/[\r\n\t]+/g, " ").trim().slice(0, max).replace(/^[=+\-@]/, "'$&");
}

function respuesta(estado) {
  return ContentService.createTextOutput(JSON.stringify({ estado })).setMimeType(ContentService.MimeType.JSON);
}
