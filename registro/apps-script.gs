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
const COLUMNAS = ["Fecha", "Nombre", "Celular", "WhatsApp", "Quiere alertas", "Aceptó política", "Producto que miraba", "Llegó desde", "Versión política", "Correo (Google)", "ID"];
// Cuántas personas llegan a cada paso, por día y por origen. Sin datos personales.
const HOJA_PASOS = "Embudo";
const COLUMNAS_PASOS = ["Fecha", "Llegó desde", "Entraron", "Abrieron el formulario", "Enviaron el formulario"];
const PASOS = ["visita", "formulario", "envio"];
// "Seguir con Google": mismo ID de cliente que GOOGLE_CLIENT_ID en web/config.js.
const GOOGLE_CLIENT_ID = "232041332201-e4pk7iac2i81650v44f000lvv0vj0g8t.apps.googleusercontent.com";

function doPost(e) {
  const p = (e && e.parameter) || {};
  const cel = String(p.celular || "").replace(/\D/g, "");
  if (p.tipo === "vista") return anotarVista(p, cel);
  if (p.tipo === "paso") return contarPaso(p);
  if (p.web || !/^5959\d{8}$/.test(cel) || p.acepto !== "si") return respuesta("ignorado");
  const id = texto(p.id, 40);
  const correo = correoGoogle(p.gtoken);
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(HOJA) || libro.insertSheet(HOJA);
    if (hoja.getLastRow() === 0) { hoja.appendRow(COLUMNAS); hoja.setFrozenRows(1); }
    if (hoja.getRange(1, COLUMNAS.length).getValue() === "") hoja.getRange(1, COLUMNAS.length).setValue(COLUMNAS[COLUMNAS.length - 1]);
    // La página reenvía el registro si no recibió la confirmación: con el mismo ID no se anota dos veces.
    const n = hoja.getLastRow() - 1;
    if (id && n > 0 && hoja.getRange(2, COLUMNAS.length, n, 1).getValues().some((f) => f[0] === id)) return respuesta("ok");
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
      correo,
      id,
    ]);
    SpreadsheetApp.flush();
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

// Suma 1 al paso (entró, abrió el formulario, lo envió) en la fila de hoy y de ese origen.
function contarPaso(p) {
  const i = PASOS.indexOf(p.paso);
  if (i < 0) return respuesta("ignorado");
  const fecha = Utilities.formatDate(new Date(), "America/Asuncion", "yyyy-MM-dd");
  const origen = texto(p.origen, 60) || "directo";
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return respuesta("ocupado");
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(HOJA_PASOS) || libro.insertSheet(HOJA_PASOS, libro.getNumSheets());
    if (hoja.getLastRow() === 0) {
      hoja.getRange("A:B").setNumberFormat("@"); // texto, para que la fecha no cambie de formato
      hoja.appendRow(COLUMNAS_PASOS);
      hoja.setFrozenRows(1);
    }
    const n = hoja.getLastRow() - 1;
    const filas = n > 0 ? hoja.getRange(2, 1, n, 2).getValues() : [];
    const j = filas.findIndex((f) => String(f[0]) === fecha && String(f[1]) === origen);
    if (j < 0) {
      hoja.getRange(n + 2, 1, 1, 5).setValues([[fecha, origen, ...PASOS.map((_, k) => (k === i ? 1 : 0))]]);
    } else {
      const celda = hoja.getRange(j + 2, 3 + i);
      celda.setValue(Number(celda.getValue()) + 1);
    }
    SpreadsheetApp.flush();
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
