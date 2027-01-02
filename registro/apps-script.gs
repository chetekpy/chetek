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
// Huella (SHA-256) de la clave con la que el agente de redes lee el resumen semanal (solo fechas y origen, nunca nombres ni
// celulares). La clave no va acá: está en el secreto CLAVE_RESUMEN de GitHub. Con la huella no se puede averiguar la clave.
const HUELLA_RESUMEN = "42dc61e6c2251145cfed21d2a0effb54af3815aa4a2b3754b8bc8bd4f23cec7a";
const COLUMNAS = ["Fecha", "Nombre", "Celular", "WhatsApp", "Quiere alertas", "Aceptó política", "Producto que miraba", "Llegó desde", "Versión política", "Correo (Google)", "ID"];
// Usuario de Instagram que la persona deja para que la etiqueten en la publicación de su caso (28/12/2026). Va en su propia
// columna, después del ID (el ID tiene que seguir en COLUMNAS.length): así no entra en el resumen que lee el agente de redes.
const COLUMNA_USUARIO = COLUMNAS.length + 1;
// "Sí" cuando la persona mandó a Olfita el mensaje del registro desde ese mismo número (2/1/2027). Lo dice solo el programa de
// Olfita, que trae una clave al azar (secreto CLAVE_REGISTRO en Cloudflare). Acá va solo su huella SHA-256: sirve para reconocerla
// y no para averiguarla, así que no hay ningún secreto en este archivo. Las demás filas quedan vacías.
const HUELLA_CLAVE = "FALTA";
const huella = (t) => Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, t).map((b) => ((b + 256) % 256).toString(16).padStart(2, "0")).join("");
const COLUMNA_CONFIRMADO = COLUMNAS.length + 2;
// Cuántas personas llegan a cada paso, por día y por origen. Sin datos personales.
const HOJA_PASOS = "Embudo";
const COLUMNAS_PASOS = ["Fecha", "Llegó desde", "Entraron", "Abrieron el formulario", "Enviaron el formulario",
  "Tocaron la página", "Buscaron un producto", "Vieron los precios", "Tocaron Escribile a Olfita",
  "Enviaron el WhatsApp del registro", "Volvieron a la página", "Entraron con su correo"]; // las nuevas, siempre al final: otros programas leen por posición
const PASOS = ["visita", "formulario", "envio", "toco", "busco", "precio", "olfita", "mensaje", "volvio", "correo"];
// Personas distintas de cada día, aproximado: el navegador dice si es su primera vez (en total, en la semana o en el mes).
// No manda ni guarda ningún código de la persona.
const HOJA_PERSONAS = "Personas";
const COLUMNAS_PERSONAS = ["Fecha", "Llegó desde", "Ya registrada", "Personas", "Nuevas", "Primera vez en la semana", "Primera vez en el mes"];
// Hasta dónde llega cada persona en el formulario de /casos, por día y por origen. Se cuenta que escribió, nunca qué escribió.
const HOJA_CASOS = "Formulario de casos";
const COLUMNAS_CASOS = ["Fecha", "Llegó desde", "Escribieron el producto", "Escribieron el nombre", "Escribieron el celular", "Tocaron el botón",
  "Aviso: falta el producto", "Aviso: falta el nombre", "Aviso: revisar el celular", "Aviso: falló la conexión"];
const PASOS_CASOS = ["caso-producto", "caso-nombre", "caso-celular", "caso-boton", "caso-aviso-producto", "caso-aviso-nombre", "caso-aviso-celular", "caso-aviso-conexion"];
// Toques al enlace de cada tienda, por día. Números, sin datos de personas. Solo tiendas y categorías conocidas: lo demás
// se ignora. Al sumar una tienda en chetek/tiendas.py, sumarla también acá (una prueba lo controla).
const HOJA_SALIDAS = "Salidas";
const COLUMNAS_SALIDAS = ["Fecha", "Tienda", "Categoría", "Era la cuota más baja", "Era el contado más bajo", "Toques al enlace"];
const TIENDAS_SALIDAS = ["bristol", "gonzalito", "alex", "electroban", "gonzalezgimenez", "olier", "suenolar", "koala", "nissei", "inverfin",
  "chacomer", "electrojet", "tupi", "electromax", "wilmar", "rubendario", "gohome", "bigcenter", "mecal", "universo", "pits", "visuar",
  "centralshop", "hogarfeliz", "shoppingchina", "alemaniacell", "reimpex", "megaelectronicos",
  "electrostock", "tecnostore", "matalon", "xmarket", "artaza", "essenziale", "unicentro", "piramide",
  "sada", "lemirson", "acuotitas", "mercadodigital", "zulia", "sanrafael", "perezramirez", "grandshop", "tecnoboutique",
  "personal", "claro", "tigo",
  "misionera", "comforthouse", "jk", "casadaniela", "sauce", "tioiphonero", "megared", "hometienda", "ibitec",
  "rincon", "fullhogar", "electromuebles", "innovagame", "fazzil", "syopar", "americashop", "lahora", "computex"];
const CATEGORIAS_SALIDAS = ["celulares", "televisores", "heladeras", "congeladores", "cocinas", "pequenos", "lavarropas", "aires", "motos",
  "sommiers", "muebles", "audio"];
// Qué se busca y qué se mira, por día. Solo totales: sin celular, sin origen y sin nada que lo una a una visita.
// La página ya descarta lo que parece un dato de alguien; acá se vuelve a controlar lo que se escribió en el buscador.
const HOJA_INTERES = "Qué buscan";
const COLUMNAS_INTERES = ["Fecha", "Qué", "Detalle", "Categoría", "Veces"];
const CLASES_INTERES = { "busqueda": "Búsqueda", "sin-resultado": "Sin resultado", "producto": "Producto", "categoria": "Categoría", "filtro": "Filtro" };
const TOPE_INTERES = 1500; // filas nuevas por día: si alguien manda basura, no llena la planilla
// "Seguir con Google": mismo ID de cliente que GOOGLE_CLIENT_ID en web/config.js.
const GOOGLE_CLIENT_ID = "232041332201-e4pk7iac2i81650v44f000lvv0vj0g8t.apps.googleusercontent.com";

function doPost(e) {
  const p = (e && e.parameter) || {};
  const cel = String(p.celular || "").replace(/\D/g, "");
  if (p.tipo === "vista") return anotarVista(p, cel);
  if (p.tipo === "paso") return contarPaso(p);
  if (p.tipo === "salida") return contarSalida(p);
  if (p.tipo === "persona") return contarPersona(p);
  if (p.tipo === "interes") return contarInteres(p);
  if (p.web || !/^5959\d{8}$/.test(cel) || p.acepto !== "si") return respuesta("ignorado");
  const id = texto(p.id, 40);
  const confirmado = !!p.clave && huella(String(p.clave)) === HUELLA_CLAVE;
  const correo = confirmado ? texto(p.correo, 120) : correoGoogle(p.gtoken);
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
      usuario(p.usuario),
      confirmado ? "Sí" : "",
    ]);
    titularUsuario(hoja);
    if (confirmado && !hoja.getRange(1, COLUMNA_CONFIRMADO).getValue()) hoja.getRange(1, COLUMNA_CONFIRMADO).setValue("Confirmó por WhatsApp");
    SpreadsheetApp.flush();
  } finally {
    lock.releaseLock();
  }
  return respuesta("ok");
}

// Resumen para el agente de redes: fecha, "Llegó desde" y producto que miraba, de cada registro. Sin datos personales.
function doGet(e) {
  const p = (e && e.parameter) || {};
  if (huella(p.clave) !== HUELLA_RESUMEN) return respuesta("ignorado");
  const hoja = SpreadsheetApp.openById(PLANILLA_ID).getSheetByName(HOJA);
  const n = hoja ? hoja.getLastRow() - 1 : 0;
  const filas = n > 0 ? hoja.getRange(2, 1, n, 8).getValues() : [];
  const registros = filas.filter((f) => f[0] instanceof Date)
    .map((f) => ({ fecha: Utilities.formatDate(f[0], "America/Asuncion", "yyyy-MM-dd"), origen: String(f[7] || "directo"), producto: String(f[6] || "") }));
  return ContentService.createTextOutput(JSON.stringify({ estado: "ok", registros })).setMimeType(ContentService.MimeType.JSON);
}

// Suma 1 al paso (entró, abrió el formulario, lo envió) en la fila de hoy y de ese origen.
function contarPaso(p) {
  const casos = PASOS_CASOS.indexOf(p.paso) >= 0;
  const pasos = casos ? PASOS_CASOS : PASOS, nombre = casos ? HOJA_CASOS : HOJA_PASOS;
  const i = pasos.indexOf(p.paso);
  if (i < 0) return respuesta("ignorado");
  const fecha = Utilities.formatDate(new Date(), "America/Asuncion", "yyyy-MM-dd");
  const origen = texto(p.origen, 60) || "directo";
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return respuesta("ocupado");
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(nombre) || libro.insertSheet(nombre, libro.getNumSheets());
    if (hoja.getLastRow() === 0) {
      hoja.getRange("A:B").setNumberFormat("@"); // texto, para que la fecha no cambie de formato
      hoja.appendRow(casos ? COLUMNAS_CASOS : COLUMNAS_PASOS);
      hoja.setFrozenRows(1);
    }
    // Pasos sumados después: se les pone el título la primera vez.
    const titulo = hoja.getRange(1, 3 + i);
    if (!titulo.getValue()) titulo.setValue((casos ? COLUMNAS_CASOS : COLUMNAS_PASOS)[2 + i]);
    const n = hoja.getLastRow() - 1;
    const filas = n > 0 ? hoja.getRange(2, 1, n, 2).getValues() : [];
    const j = filas.findIndex((f) => String(f[0]) === fecha && String(f[1]) === origen);
    if (j < 0) {
      hoja.getRange(n + 2, 1, 1, 2 + pasos.length).setValues([[fecha, origen, ...pasos.map((_, k) => (k === i ? 1 : 0))]]);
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

// Suma una persona a la fila de hoy, de ese origen y según si ya estaba registrada.
function contarPersona(p) {
  const sino = { si: 1, no: 0 }, datos = [p.nueva, p.semana, p.mes];
  if (!Object.hasOwn(sino, p.registrada) || datos.some((x) => !Object.hasOwn(sino, x))) return respuesta("ignorado");
  const fila = [Utilities.formatDate(new Date(), "America/Asuncion", "yyyy-MM-dd"), texto(p.origen, 60) || "directo", sino[p.registrada] ? "Sí" : "No"];
  const suma = [1, ...datos.map((x) => sino[x])];
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return respuesta("ocupado");
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(HOJA_PERSONAS) || libro.insertSheet(HOJA_PERSONAS, libro.getNumSheets());
    if (hoja.getLastRow() === 0) {
      hoja.getRange("A:C").setNumberFormat("@"); // texto, para que la fecha no cambie de formato
      hoja.appendRow(COLUMNAS_PERSONAS);
      hoja.setFrozenRows(1);
    }
    const n = hoja.getLastRow() - 1;
    const filas = n > 0 ? hoja.getRange(2, 1, n, 7).getValues() : [];
    const j = filas.findIndex((f) => fila.every((v, k) => String(f[k]) === v));
    const antes = j < 0 ? [0, 0, 0, 0] : filas[j].slice(3);
    hoja.getRange(j < 0 ? n + 2 : j + 2, 1, 1, 7).setValues([[...fila, ...suma.map((x, k) => x + (Number(antes[k]) || 0))]]);
    SpreadsheetApp.flush();
  } finally {
    lock.releaseLock();
  }
  return respuesta("ok");
}

// Suma 1 a la fila de hoy de esa búsqueda, producto, categoría o filtro.
function contarInteres(p) {
  const categoria = String(p.categoria || ""), escrito = p.clase === "busqueda" || p.clase === "sin-resultado";
  const detalle = texto(p.detalle, escrito ? 40 : 120);
  if (!Object.hasOwn(CLASES_INTERES, p.clase) || !detalle || (categoria && CATEGORIAS_SALIDAS.indexOf(categoria) < 0)) return respuesta("ignorado");
  if (escrito && (categoria || !/^[a-z0-9 .,"+\/-]+$/.test(detalle) || /www\.|\.com|\d(?:[\s.\/-]*\d){5,}/.test(detalle))) return respuesta("ignorado");
  const fila = [Utilities.formatDate(new Date(), "America/Asuncion", "yyyy-MM-dd"), CLASES_INTERES[p.clase], detalle, categoria];
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return respuesta("ocupado");
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(HOJA_INTERES) || libro.insertSheet(HOJA_INTERES, libro.getNumSheets());
    if (hoja.getLastRow() === 0) {
      hoja.getRange("A:D").setNumberFormat("@"); // texto, para que la fecha no cambie de formato
      hoja.appendRow(COLUMNAS_INTERES);
      hoja.setFrozenRows(1);
    }
    const n = hoja.getLastRow() - 1;
    const filas = n > 0 ? hoja.getRange(2, 1, n, 5).getValues() : [];
    const j = filas.findIndex((f) => fila.every((v, k) => String(f[k]) === v));
    if (j < 0) {
      if (filas.filter((f) => String(f[0]) === fila[0]).length >= TOPE_INTERES) return respuesta("ignorado");
      hoja.getRange(n + 2, 1, 1, 5).setValues([[...fila, 1]]);
    } else {
      hoja.getRange(j + 2, 5).setValue((Number(filas[j][4]) || 0) + 1);
    }
    SpreadsheetApp.flush();
  } finally {
    lock.releaseLock();
  }
  return respuesta("ok");
}

// Suma 1 a la fila de hoy de esa tienda y categoría (y si ahí estaba la cuota o el contado más bajo).
function contarSalida(p) {
  const sino = { si: "Sí", no: "No" };
  if (TIENDAS_SALIDAS.indexOf(p.tienda) < 0 || CATEGORIAS_SALIDAS.indexOf(p.categoria) < 0 || !Object.hasOwn(sino, p.cuota) || !Object.hasOwn(sino, p.contado)) return respuesta("ignorado");
  const fila = [Utilities.formatDate(new Date(), "America/Asuncion", "yyyy-MM-dd"), p.tienda, p.categoria, sino[p.cuota], sino[p.contado]];
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return respuesta("ocupado");
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(HOJA_SALIDAS) || libro.insertSheet(HOJA_SALIDAS, libro.getNumSheets());
    if (hoja.getLastRow() === 0) {
      hoja.getRange("A:E").setNumberFormat("@"); // texto, para que la fecha no cambie de formato
      hoja.appendRow(COLUMNAS_SALIDAS);
      hoja.setFrozenRows(1);
    }
    const n = hoja.getLastRow() - 1;
    const filas = n > 0 ? hoja.getRange(2, 1, n, 5).getValues() : [];
    const j = filas.findIndex((f) => fila.every((v, k) => String(f[k]) === v));
    if (j < 0) {
      hoja.getRange(n + 2, 1, 1, 6).setValues([[...fila, 1]]);
    } else {
      const celda = hoja.getRange(j + 2, 6);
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

// ---------------------------------------------------------------------------
// Registros del formulario instantáneo de Meta (anuncios de "Clientes potenciales").
// Cada 15 minutos lee los contactos nuevos de los formularios de la página y los anota en "Registros",
// con origen ads-form-<anuncio> (ej. "Form meme" → ads-form-meme) y el ID "meta-<id del contacto>" para no repetir.
// Token: Configuración del proyecto → Propiedades del script → META_TOKEN_LEADS (usuario del sistema chetek-n8n,
// con leads_retrieval, pages_show_list, pages_read_engagement, pages_manage_ads y ads_read). Nunca en el repositorio.
// Para encenderlo: ejecutar una vez activarLeadsMeta() desde el editor.
// ---------------------------------------------------------------------------
const PAGINA_META = "1443582385510517"; // página de Facebook de Chetek
const GRAPH_META = "https://graph.facebook.com/v27.0/";
// Versión de la política con que se armó cada formulario: los que preguntan el usuario de Instagram son desde la 12.
const POLITICA_FORM = "v6-2026-12", POLITICA_FORM_USUARIO = "v12-2026-12";

function activarLeadsMeta() {
  ScriptApp.getProjectTriggers().filter((t) => t.getHandlerFunction() === "traerLeadsMeta").forEach((t) => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger("traerLeadsMeta").timeBased().everyMinutes(15).create();
  traerLeadsMeta();
}

function graphMeta(ruta, token) {
  const r = UrlFetchApp.fetch(GRAPH_META + ruta + (ruta.indexOf("?") < 0 ? "?" : "&") + "access_token=" + encodeURIComponent(token), { muteHttpExceptions: true });
  const d = JSON.parse(r.getContentText());
  if (d.error) throw new Error("Meta: " + d.error.message);
  return d;
}

// Lee todos los formularios de la página y anota los contactos que todavía no están (por ID).
function traerLeadsMeta() {
  const tokenSistema = PropertiesService.getScriptProperties().getProperty("META_TOKEN_LEADS");
  if (!tokenSistema) throw new Error("Falta META_TOKEN_LEADS en las propiedades del script.");
  const tokenPagina = graphMeta(PAGINA_META + "?fields=access_token", tokenSistema).access_token;
  const formularios = graphMeta(PAGINA_META + "/leadgen_forms?fields=id,name&limit=100", tokenPagina).data || [];
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const libro = SpreadsheetApp.openById(PLANILLA_ID);
    const hoja = libro.getSheetByName(HOJA) || libro.insertSheet(HOJA);
    if (hoja.getLastRow() === 0) { hoja.appendRow(COLUMNAS); hoja.setFrozenRows(1); }
    const n = hoja.getLastRow() - 1;
    const ids = new Set(n > 0 ? hoja.getRange(2, COLUMNAS.length, n, 1).getValues().map((f) => String(f[0])) : []);
    const nuevas = [];
    formularios.forEach((form) => {
      const base = form.id + "/leads?fields=id,created_time,field_data,ad_name,is_organic&limit=100";
      let ruta = base;
      while (ruta) {
        const d = graphMeta(ruta, tokenPagina);
        (d.data || []).forEach((lead) => {
          const id = "meta-" + lead.id;
          if (ids.has(id)) return;
          ids.add(id);
          nuevas.push(filaLead(lead, id));
        });
        // Meta entrega de a 100: se pide la parte siguiente con su marcador, sin usar el enlace que manda (puede traer otra versión).
        const p = d.paging || {};
        ruta = p.next && p.cursors && p.cursors.after ? base + "&after=" + encodeURIComponent(p.cursors.after) : "";
      }
    });
    nuevas.sort((a, b) => a[0] - b[0]);
    if (nuevas.length) hoja.getRange(hoja.getLastRow() + 1, 1, nuevas.length, COLUMNA_USUARIO).setValues(nuevas);
    titularUsuario(hoja);
    SpreadsheetApp.flush();
  } finally {
    lock.releaseLock();
  }
}

// Convierte un contacto de Meta en una fila con las mismas columnas que los registros de la web.
// Meta nombra los campos según el idioma del formulario (full_name o nombre_completo, phone_number o número_de_teléfono)
// y manda también el parámetro de seguimiento (origen = ads-form): se reconocen por nombre.
function filaLead(lead, id) {
  const sinTilde = (s) => String(s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const campos = {};
  (lead.field_data || []).forEach((c) => { campos[sinTilde(c.name)] = (c.values || []).join(", "); });
  const clave = (re) => Object.keys(campos).find((k) => re.test(k));
  const kNombre = clave(/full_name|nombre(?!.*usuario)/);
  const kCel = clave(/phone|telefono|celular/);
  const kCorreo = clave(/email|correo/);
  const kOrigen = clave(/^origen$|^ref$/);
  const kUsuario = clave(/usuario/);
  let cel = String(campos[kCel] || "").replace(/\D/g, "");
  if (/^09\d{8}$/.test(cel)) cel = "595" + cel.slice(1);
  if (/^9\d{8}$/.test(cel)) cel = "595" + cel;
  const valido = /^5959\d{8}$/.test(cel);
  const producto = Object.keys(campos).filter((k) => [kNombre, kCel, kCorreo, kOrigen, kUsuario].indexOf(k) < 0).map((k) => campos[k]).filter(Boolean).join(", ");
  const anuncio = sinTilde(lead.ad_name || "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const base = campos[kOrigen] || "ads-form";
  const origen = lead.is_organic ? base + "-organico" : base + (anuncio ? "-" + anuncio.replace(/^form-/, "") : "");
  return [
    new Date(lead.created_time),
    texto(campos[kNombre], 80),
    valido ? "'0" + cel.slice(3) : texto(campos[kCel], 30),
    valido ? "https://wa.me/" + cel : "",
    "Sí", // el formulario promete avisar cuando baje lo que busca
    "Sí", // el formulario se envía aceptando la política de privacidad
    texto(producto, 120),
    origen,
    kUsuario ? POLITICA_FORM_USUARIO : POLITICA_FORM,
    texto(campos[kCorreo], 120),
    id,
    usuario(campos[kUsuario]),
  ];
}

// Evita que un texto empiece con =, +, - o @ (la planilla lo tomaría como fórmula).
function texto(s, max) {
  return String(s || "").replace(/[\r\n\t]+/g, " ").trim().slice(0, max).replace(/^[=+\-@]/, "'$&");
}

// "@ana.perez", "instagram.com/ana.perez/" y "ana.perez" quedan igual: ana.perez.
function usuario(s) {
  return texto(String(s || "").trim().replace(/^(https?:\/\/)?(www\.)?instagram\.com\//i, "").replace(/^@+\s*/, "").split("?")[0].replace(/\/+$/, ""), 60);
}

// Pone el título de la columna la primera vez.
function titularUsuario(hoja) {
  const t = hoja.getRange(1, COLUMNA_USUARIO);
  if (!t.getValue()) t.setValue("Usuario de redes");
}

// SHA-256 en hexadecimal.
function huella(s) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(s || ""), Utilities.Charset.UTF_8)
    .map((b) => ("0" + (b & 255).toString(16)).slice(-2)).join("");
}

function respuesta(estado) {
  return ContentService.createTextOutput(JSON.stringify({ estado })).setMimeType(ContentService.MimeType.JSON);
}
