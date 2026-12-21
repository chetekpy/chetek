/**
 * Chetek: correos de presentación desde chetekpy@gmail.com, de a poco, con Apps Script.
 * Proyecto aparte del de registros (script.new, cuenta chetekpy), que usa la planilla "Chetek correos" (PLANILLA_CORREOS).
 * Archivos del proyecto: este (Código.gs) y "plantilla" (HTML, copia de correo-funcionarios/plantilla.html).
 *
 * Planilla:
 *  - Hoja "Tanda": EMAIL, NOMBRE, PROFESION, REF, ENLACE, Enviado (fecha), Estado. Se pega la tanda armada con armar_tanda.py.
 *  - Hoja "Bajas": una dirección por fila (columna A). Quien responda "baja" va acá y no recibe nada más.
 * Los datos de las personas quedan solo en la planilla privada; nunca en el repositorio.
 *
 * Uso: probar() manda una prueba a la propia cuenta. activar() crea el disparador de cada hora; desactivar() lo borra.
 * Ritmo: 100 por día (el tope de Gmail para Apps Script), repartido de 8 a 20 h. Un candado evita dos envíos a la vez.
 * Si en el último día rebotó más del 10 % de lo enviado, se pausa solo (estado() lo muestra; reanudar() lo levanta).
 */
const PLANILLA_CORREOS = "1bcHR7NloG-FG9cHGaTEbaexP1zakAYHnZpq5zWCsgcs"; // planilla "Chetek correos"
const HOJA_TANDA = "Tanda";
const HOJA_BAJAS = "Bajas";
const RITMO = [100]; // por día de envío; después del último, sigue con el último valor
const HORA_DESDE = 8, HORA_HASTA = 20;
const ASUNTO = "{{NOMBRE}}, Olfita encontró dónde está la cuota más baja";
const IMAGEN_URL = "https://chetekcompara.com/img/correo-olfita-lupi.jpg";
const BAJA = "mailto:chetekpy@gmail.com?subject=BAJA&body=No%20quiero%20recibir%20m%C3%A1s%20correos%20de%20Chetek.";
const REBOTE_MAX = 0.10;

function enviarHora() {
  const ahora = new Date();
  const hora = Number(Utilities.formatDate(ahora, "America/Asuncion", "H"));
  if (hora < HORA_DESDE || hora >= HORA_HASTA) return;
  const candado = LockService.getScriptLock();
  if (!candado.tryLock(1000)) return; // ya hay otro envío corriendo
  const hoja = SpreadsheetApp.openById(PLANILLA_CORREOS).getSheetByName(HOJA_TANDA);
  const datos = hoja.getDataRange().getValues();
  const col = indices(datos[0]);
  const hoy = dia(ahora);
  const dias = new Set(), enviadosHoy = [];
  for (let i = 1; i < datos.length; i++) {
    const f = datos[i][col.Enviado];
    if (f instanceof Date) { dias.add(dia(f)); if (dia(f) === hoy) enviadosHoy.push(i); }
  }
  const props = PropertiesService.getScriptProperties();
  if (props.getProperty("pausa")) return;
  // Freno por rebotes: si en el último día volvió más del 10 % de lo enviado, se pausa.
  const enviados24 = datos.slice(1).filter((r) => r[col.Enviado] instanceof Date && ahora - r[col.Enviado] < 864e5).length;
  if (enviados24 >= 20) {
    const rebotes = GmailApp.search("from:mailer-daemon newer_than:1d subject:Failure").length; // sin los "Delay" (casilla llena)
    if (rebotes / enviados24 > REBOTE_MAX) {
      props.setProperty("pausa", "PAUSADO: " + rebotes + " rebotes de " + enviados24 + " (" + hoy + ")");
      return;
    }
  }
  const nroDia = dias.has(hoy) ? dias.size : dias.size + 1;
  const tope = RITMO[Math.min(nroDia, RITMO.length) - 1];
  const horasQuedan = HORA_HASTA - hora;
  const cupo = Math.min(Math.max(1, Math.ceil((tope - enviadosHoy.length) / horasQuedan)), tope - enviadosHoy.length,
    MailApp.getRemainingDailyQuota());
  if (cupo <= 0) return;
  const bajas = leerBajas();
  const html = HtmlService.createHtmlOutputFromFile("plantilla").getContent();
  const imagen = UrlFetchApp.fetch(IMAGEN_URL).getBlob().setName("olfita-lupi.jpg");
  let n = 0;
  for (let i = 1; i < datos.length && n < cupo; i++) {
    const r = datos[i];
    if (r[col.Enviado]) continue;
    const correo = String(r[col.EMAIL]).trim().toLowerCase();
    if (!correo || bajas.has(correo)) { hoja.getRange(i + 1, col.Estado + 1).setValue("baja"); continue; }
    try {
      GmailApp.sendEmail(correo, llenar(ASUNTO, r, col), textoPlano(r, col), {
        name: "Equipo Chetek",
        htmlBody: llenar(html, r, col),
        inlineImages: { olfita: imagen },
      });
      hoja.getRange(i + 1, col.Enviado + 1, 1, 2).setValues([[new Date(), "enviado"]]);
      n++;
      Utilities.sleep(1500 + Math.floor(Math.random() * 2500)); // hasta ~50 por vuelta dentro de los 6 min
    } catch (err) {
      hoja.getRange(i + 1, col.Estado + 1).setValue("error: " + String(err).slice(0, 80));
    }
  }
}

function llenar(s, r, col) {
  return s
    .replace(/\{\{\s*(contact\.)?NOMBRE\s*\}\}/g, esc(r[col.NOMBRE]))
    .replace(/\{\{\s*(contact\.)?PROFESION\s*\}\}/g, esc(r[col.PROFESION]))
    .replace(/\{\{\s*(contact\.)?ENLACE\s*\}\}/g, esc(r[col.ENLACE]))
    .replace(/\{\{\s*(contact\.)?REF\s*\}\}/g, esc(r[col.REF]))
    .replace(/\{\{\s*unsubscribe\s*\}\}/g, BAJA)
    .replace(IMAGEN_URL, "cid:olfita");
}

function textoPlano(r, col) {
  return "Hola, " + r[col.NOMBRE] + ":\n\nTe presentamos a Olfita y su lupa Lupi: todas las semanas comparan los precios de las " +
    "principales tiendas de Paraguay y te muestran dónde está la cuota más baja.\n\nVer dónde está más barato: " + r[col.ENLACE] +
    "\n\nEquipo Chetek\nhttps://chetekcompara.com · https://www.instagram.com/chetekpy · https://www.facebook.com/chetekpy\n\n" +
    "Es un solo correo. Si no querés recibir nada más, respondé BAJA.";
}

function esc(v) {
  return String(v == null ? "" : v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function indices(cab) {
  const col = {};
  cab.forEach((c, i) => (col[String(c).trim()] = i));
  ["EMAIL", "NOMBRE", "PROFESION", "REF", "ENLACE", "Enviado", "Estado"].forEach((k) => {
    if (!(k in col)) throw new Error("Falta la columna " + k + " en la hoja " + HOJA_TANDA);
  });
  return col;
}

function leerBajas() {
  const h = SpreadsheetApp.openById(PLANILLA_CORREOS).getSheetByName(HOJA_BAJAS);
  const s = new Set();
  if (h && h.getLastRow() > 0) h.getRange(1, 1, h.getLastRow(), 1).getValues().forEach((f) => s.add(String(f[0]).trim().toLowerCase()));
  return s;
}

function dia(d) {
  return Utilities.formatDate(d, "America/Asuncion", "yyyy-MM-dd");
}

/** Manda el correo de la primera fila a la propia cuenta, para revisarlo. No marca nada como enviado. */
function probar() {
  const datos = SpreadsheetApp.openById(PLANILLA_CORREOS).getSheetByName(HOJA_TANDA).getDataRange().getValues();
  const col = indices(datos[0]);
  const r = datos[1];
  const html = HtmlService.createHtmlOutputFromFile("plantilla").getContent();
  const imagen = UrlFetchApp.fetch(IMAGEN_URL).getBlob().setName("olfita-lupi.jpg");
  GmailApp.sendEmail(Session.getActiveUser().getEmail(), "[PRUEBA] " + llenar(ASUNTO, r, col), textoPlano(r, col), {
    name: "Equipo Chetek", htmlBody: llenar(html, r, col), inlineImages: { olfita: imagen },
  });
}

function activar() {
  desactivar();
  ScriptApp.newTrigger("enviarHora").timeBased().everyHours(1).create();
}

function desactivar() {
  ScriptApp.getProjectTriggers().filter((t) => t.getHandlerFunction() === "enviarHora").forEach((t) => ScriptApp.deleteTrigger(t));
}

/** Muestra si el envío está pausado y cuántos se mandaron. */
function estado() {
  const datos = SpreadsheetApp.openById(PLANILLA_CORREOS).getSheetByName(HOJA_TANDA).getDataRange().getValues();
  const col = indices(datos[0]);
  const enviados = datos.slice(1).filter((r) => r[col.Enviado] instanceof Date).length;
  Logger.log((PropertiesService.getScriptProperties().getProperty("pausa") || "activo") + " · enviados " + enviados + " de " + (datos.length - 1));
}

function reanudar() {
  PropertiesService.getScriptProperties().deleteProperty("pausa");
}

/** Deja la planilla lista: la primera hoja se llama "Tanda" y existe la hoja "Bajas". */
function preparar() {
  const libro = SpreadsheetApp.openById(PLANILLA_CORREOS);
  if (!libro.getSheetByName(HOJA_TANDA)) libro.getSheets()[0].setName(HOJA_TANDA);
  if (!libro.getSheetByName(HOJA_BAJAS)) libro.insertSheet(HOJA_BAJAS);
  indices(libro.getSheetByName(HOJA_TANDA).getDataRange().getValues()[0]);
}
