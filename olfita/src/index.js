// "Escribile a Olfita": programa de Cloudflare que contesta el WhatsApp de Chetek. Solo contesta; nunca escribe primero.
// El texto de las charlas se guarda solo si GUARDAR_CHARLAS = "si" (hace falta que la política publicada lo diga). Nunca va a los logs.
import { ventas } from "./ventas.js";
import { buscar, exacta, corregir, palabras, producto } from "./buscar.js";
import { responder, pideBaja, pideBorrar } from "./charla.js";
import { anotar, borrarCharlas, limpiarCharlas } from "./guardar.js";
import { interpretar } from "./ia.js";
import { leerLista, pideLista } from "./lista.js";
import { leerOrigen } from "./origen.js";
import { cargarPrecios } from "./precios.js";
import { RUTAS, aLaPagina, borrarRegistro, cambiarCorreo, confirmar, desdeLaPagina, leerCodigo, limpiarAltas } from "./registro.js";
import { normal, siglas } from "./texto.js";

// El plan gratis da 10 ms de proceso por mensaje. Preparar las búsquedas de texto la primera vez lleva unos 5: se hace acá,
// al arrancar el programa, que tiene su propio límite. No usa internet ni la base.
const nada = async () => ({ vacio: true });
for (const [texto, estado] of [["heladera Whirlpool hasta 100 mil por mes", {}], ["Sí, soy Marta", { espera: true }], ["BAJA", {}]]) {
  corregir(palabras(texto));
  responder({ tipo: "text", texto }, { celular: "", estado, nueva: true }, { buscar: nada, producto: async () => null });
}

const DIA = 86400000;
const hoy = (ahora) => new Date(ahora - 3 * 3600000).toISOString().slice(0, 10); // hora de Paraguay

async function firmaValida(env, cuerpo, firma) {
  const hex = /^sha256=([0-9a-f]{64})$/.exec(firma || "");
  if (!hex || !env.META_APP_SECRET) return false;
  const clave = await crypto.subtle.importKey("raw", new TextEncoder().encode(env.META_APP_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["verify"]);
  return crypto.subtle.verify("HMAC", clave, Uint8Array.from(hex[1].match(/../g), (b) => parseInt(b, 16)), cuerpo);
}

// Quien usa nombre de usuario en WhatsApp puede llegar sin número: Meta manda un identificador como "PY.123abc".
const sinNumero = (id) => id.includes(".");

const aMeta = (env, cuerpo) => fetch(`https://graph.facebook.com/${env.META_VERSION}/${env.META_NUMERO_ID}/messages`, {
  method: "POST",
  headers: { Authorization: `Bearer ${env.META_TOKEN}`, "Content-Type": "application/json" },
  body: JSON.stringify({ messaging_product: "whatsapp", ...cuerpo }),
});

// Tildes azules y "escribiendo…": gratis, no cuenta como mensaje. Si falla, no importa.
const escribiendo = (env, id) => aMeta(env, { status: "read", message_id: id, typing_indicator: { type: "text" } }).catch(() => {});

// m: { texto } y, si lleva, enlace { t, url }, botones [{ id, t }] o lista { boton, filas: [{ id, t, d }] }. WhatsApp acepta uno solo por mensaje.
function interactivo({ texto, enlace, botones, lista, pideNumero }) {
  const body = { text: texto };
  if (pideNumero) return { type: "request_contact_info", body, action: { name: "request_contact_info" } };
  if (lista) return texto.length > 4096 ? null : { type: "list", body, action: { button: lista.boton, sections: [{ rows: lista.filas.map(({ id, t, d }) => ({ id, title: t, ...(d ? { description: d.slice(0, 72) } : {}) })) }] } };
  if (texto.length > 1024) return null;
  if (enlace) return { type: "cta_url", body, action: { name: "cta_url", parameters: { display_text: enlace.t, url: enlace.url.trim().replace(/\s/g, "%20") } } };
  if (botones) return { type: "button", body, action: { buttons: botones.map(({ id, t }) => ({ type: "reply", reply: { id, title: t } })) } };
  return null;
}

// Lo mismo sin botones, por si WhatsApp los rechaza: nadie se queda sin respuesta.
const comoTexto = ({ texto, enlace, botones, lista }) => texto + (enlace ? `\n\n${enlace.url}` : botones ? "\n\nRespondé *SÍ* o *NO*." : lista?.filas[0].id.startsWith("r:") ? `\n\n${lista.filas.map((f) => `• ${f.t}`).join("\n")}` : "");

async function enviar(env, para, m) {
  const destino = sinNumero(para) ? { recipient_type: "individual", recipient: para } : { to: para }, interactive = interactivo(m);
  if (interactive) {
    const r = await aMeta(env, { ...destino, type: "interactive", interactive });
    if (r.ok) return;
    if (r.status !== 400) throw new Error(`Meta respondió ${r.status}`);
    console.error("Meta rechazó los botones:", interactive.type);
  }
  const r = await aMeta(env, { ...destino, type: "text", text: { body: comoTexto(m), preview_url: false } });
  if (!r.ok) throw new Error(`Meta respondió ${r.status}`);
}

// Misma planilla y misma dirección que el formulario de la web. Devuelve true solo si la planilla confirmó.
async function avisarPlanilla(env, datos) {
  try {
    // La clave prueba ante la planilla que el número se confirmó por WhatsApp. No se guarda con los pendientes.
    const r = await fetch(env.REGISTRO_URL, { method: "POST", body: new URLSearchParams(datos.verificado ? { ...datos, clave: env.CLAVE_REGISTRO || "" } : datos) });
    return r.ok && /\bok\b/.test(await r.text());
  } catch { return false; }
}

async function mandarPendientes(env, celular, pendientes) {
  const faltan = [];
  for (const p of pendientes) if (!(await avisarPlanilla(env, p))) faltan.push(p);
  if (faltan.length === pendientes.length) return;
  await env.DB.prepare("UPDATE personas SET pendiente = ? WHERE celular = ?").bind(faltan.length ? JSON.stringify(faltan) : null, celular).run();
}

// Un botón o un renglón tocado llega con el id que le pusimos: se lee como si la persona lo hubiera escrito.
function leerMensaje(m) {
  const tocado = m.interactive?.button_reply || m.interactive?.list_reply;
  return tocado ? { tipo: "text", texto: tocado.id, tocado: tocado.title } : { tipo: m.type, texto: m.text?.body };
}

// Lo que se escribe mientras Olfita "olfatea" y no pide nada: no se contesta, el resultado ya está por llegar.
const DE_PASO = /^(|si+|ok|okey|dale|bueno|listo|genial|perfecto|hola|gracias|muchas gracias|(te )?espero|ja(ja)*)( olfita)?$/;

async function atender(env, m, ahora, perfil, ultimo = true) {
  const db = env.DB, celular = String(m.from || "").replace(/\D/g, "") || (/^[A-Z]{2}\.[\w.]{1,140}$/.test(m.from_user_id) ? m.from_user_id : "");
  if (!celular || !m.id) return;
  // Meta puede mandar dos veces el mismo mensaje.
  // Va todo en un solo pedido a la base: el plan gratis da 10 ms de proceso por mensaje.
  const dia = hoy(ahora), mes = dia.slice(0, 7);
  const [nuevo, rp, ru] = await db.batch([
    db.prepare("INSERT OR IGNORE INTO mensajes (id, fecha) VALUES (?, ?) RETURNING id").bind(m.id, ahora),
    db.prepare("SELECT * FROM personas WHERE celular = ?").bind(celular),
    db.prepare("SELECT respuestas FROM uso WHERE mes = ?").bind(mes),
  ]);
  if (!nuevo.results.length) return;
  const fila = rp.results[0], usadas = ru.results[0]?.respuestas || 0;
  const delDia = fila?.dia === dia ? fila.respuestas_dia : 0;

  // El registro de la página va antes que los topes: aunque no queden respuestas gratis, el número se confirma y la página se abre.
  const codigo = m.type === "text" ? leerCodigo(m.text?.body) : "";
  const compartido = m.type === "contacts" && m.contacts?.[0]?.origin === "contact_request" ? String(m.contacts[0].phones?.[0]?.wa_id || m.contacts[0].phones?.[0]?.phone || "").replace(/\D/g, "") : "";
  const numero = compartido || (sinNumero(celular) ? "" : celular);
  const hecho = codigo || compartido ? await confirmar(env, { codigo, numero, id: celular }, ahora)
    : m.type === "text" && numero && /@/.test(m.text?.body) ? await cambiarCorreo(env, { texto: m.text.body, numero, id: m.id }, ahora) : null;
  if (hecho) return atenderRegistro(env, m, hecho, { celular, numero, fila, dia, mes, puede: usadas < +env.TOPE_MES && delDia < +env.TOPE_PERSONA, delDia }, ahora);

  if (usadas >= +env.TOPE_MES || delDia >= +env.TOPE_PERSONA) return;

  const otraCharla = !fila || ahora - fila.ultimo >= DIA;
  const persona = { celular, registrada: fila?.registrada, estado: fila?.estado && fila.estado !== BORRADO ? JSON.parse(fila.estado) : {}, nombre: fila?.registrada ? fila.nombre : undefined, perfil, nueva: !fila, otraCharla, turno: delDia };
  const msg = leerMensaje(m), dicho = msg.texto, llega = msg.tipo === "text" && !msg.tocado ? leerOrigen(dicho) : {};
  if (llega.origen) msg.texto = llega.texto;
  msg.llega = !!llega.origen;
  msg.lista = pideLista(llega.origen, normal(msg.texto));
  // WhatsApp da la hora en segundos: hasta dos después de la pregunta nadie alcanzó a leerla y contestar.
  msg.temprano = !msg.tocado && +m.timestamp * 1000 <= persona.estado.caso?.desde + 1000;
  const origen = fila?.origen || llega.origen || null; // vale el primero: de dónde conoció a Olfita
  if (persona.estado.hasta > ahora && msg.tipo === "text" && DE_PASO.test(normal(msg.texto))) return anotar(env, celular, [{ id: m.id, fecha: ahora, quien: "persona", msg: { ...msg, texto: dicho } }]);
  // Solo el registro (Stefan, 2/1/2027): los precios se ven en la página. La baja y el borrado de datos siguen contestándose.
  const soloRegistro = env.SOLO_REGISTRO === "si", pide = normal(msg.texto);
  if (soloRegistro && !(msg.tipo === "text" && (pideBaja(pide) || pideBorrar(pide)))) return mandarALaPagina(env, m, { celular, fila, dia, mes, delDia, perfil, origen, msg: { ...msg, texto: dicho } }, ahora);
  const leido = escribiendo(env, m.id), eb = ventas(env.ELECTROBAN_WSP, db);
  const r = delDia === +env.TOPE_PERSONA - 1
    ? { texto: "Por hoy ya olfateamos un montón 🐾 Mañana seguimos. Mientras, podés mirar en https://chetekcompara.com", estado: persona.estado }
    : await responder(msg, persona, {
      buscar: (t, conIA, rango) => buscar(db, t, conIA ? (x) => interpretar(env, x) : null, rango),
      exacta: (t) => exacta(db, t),
      producto: (id) => producto(db, id),
      lista: (solo) => leerLista(db, solo),
      contacto: env.CONTACTO === "si",
      ventas: eb,
    });

  if (soloRegistro && r.baja) r.texto = r.texto.split("\n\n")[0];
  if (r.callado) return void await Promise.all([leido, anotar(env, celular, [{ id: m.id, fecha: ahora, quien: "persona", msg: { ...msg, texto: dicho } }])]);
  if (r.estado?.caso && !r.estado.caso.desde) r.estado.caso.desde = ahora;

  // "Me voy a olfatear…" va antes del resultado, si queda lugar en los topes.
  const siguen = (r.siguen || []).slice(0, Math.max(0, +env.TOPE_MES - usadas - 1)), cuantos = 1 + siguen.length;
  const previo = r.previo && usadas + cuantos + 1 <= +env.TOPE_MES && delDia + cuantos + 1 < +env.TOPE_PERSONA ? r.previo : "";
  const respuestas = cuantos + (previo ? 1 : 0);
  // Entre 10 y 15 segundos (Stefan, 29/12/2026). Meta ya recibió su "ok", y Cloudflare deja seguir hasta 30 después de contestarle.
  const pausa = previo && ultimo ? +(env.PAUSA ?? 12000) : 0;
  if (previo) r.estado = { ...r.estado, hasta: ahora + pausa };

  const base = { celular, origen: "olfita-whatsapp" + (origen ? "-" + origen : "") };
  let aviso = null;
  if (r.registrar) aviso = { ...base, nombre: r.registrar.nombre, producto: r.registrar.producto, alertas: "si", acepto: "si", politica: env.POLITICA, id: m.id.slice(-40) };
  else if (r.aviso) aviso = { ...base, tipo: "vista", producto: r.aviso, categoria: "aviso" };
  else if (r.vista && !fila?.baja) aviso = { ...base, tipo: "vista", producto: r.vista.nombre, categoria: r.vista.categoria };

  if (sinNumero(celular)) aviso = null; // la planilla anota por celular

  // El registro se guarda acá antes de contestar: si la planilla falla, se reintenta y no se pierde.
  const pendientes = fila?.pendiente ? JSON.parse(fila.pendiente) : [];
  if (aviso) pendientes.push(aviso);
  const registrada = r.borrar ? null : r.registrar ? ahora : fila?.registrada ?? null;
  // El contacto queda hasta que la persona pida borrarlo (Stefan, 29/12/2026). Sin fecha en "registrada" no dio permiso: no mandarle ofertas.
  const nombre = r.borrar ? null : r.registrar ? r.registrar.nombre : fila?.registrada ? fila.nombre : r.estado?.nombre || fila?.nombre || (perfil || "").slice(0, 60) || null;
  const baja = r.baja ? 1 : r.registrar ? 0 : fila?.baja ?? 0;
  await db.batch([
    db.prepare(`INSERT INTO personas (celular, nombre, registrada, baja, estado, pendiente, dia, respuestas_dia, ultimo, origen) VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10)
      ON CONFLICT(celular) DO UPDATE SET nombre=?2, registrada=?3, baja=?4, estado=?5, pendiente=?6, dia=?7, respuestas_dia=?8, ultimo=?9, origen=?10`)
      .bind(celular, nombre, registrada, baja, r.borrar ? BORRADO : JSON.stringify(r.estado || {}), pendientes.length ? JSON.stringify(pendientes) : null, dia, delDia + respuestas, ahora, r.borrar ? null : origen),
    db.prepare(`INSERT INTO uso (mes, respuestas, charlas, registros) VALUES (?1, ?4, ?2, ?3)
      ON CONFLICT(mes) DO UPDATE SET respuestas = respuestas + ?4, charlas = charlas + ?2, registros = registros + ?3`)
      .bind(mes, otraCharla ? 1 : 0, r.registrar ? 1 : 0, respuestas),
    ...(r.borrar ? borrarRegistro(db, celular) : []),
  ]);
  const queFue = r.borrar ? "borrar datos" : r.baja ? "baja" : r.registrar ? "registro" : r.resultado;
  const dePersona = r.borrar ? borrarCharlas(env, celular) : anotar(env, celular, [{ id: m.id, fecha: ahora, quien: "persona", msg: { ...msg, texto: dicho }, producto: r.registrar?.producto || r.vista?.nombre || r.pedido, resultado: queFue }]);
  let salidas = [], van = 0;
  const mandar = async (z) => { const y = eb ? eb.cambiar(z) : z, x = { ...y, texto: siglas(y.texto), ...(y.lista ? { lista: { ...y.lista, filas: y.lista.filas.map((f) => ({ ...f, t: siglas(f.t) })) } } : {}) }; await enviar(env, celular, x); salidas.push({ id: `${m.id}:${++van}`, fecha: Date.now(), quien: "olfita", msg: { tipo: "text", texto: x.texto } }); };
  // La planilla se anota durante la espera, así entra todo en el tiempo que da Cloudflare.
  const anotado = pendientes.length ? mandarPendientes(env, celular, pendientes).catch(() => {}) : null;
  try {
    await leido;
    if (previo) {
      await mandar({ texto: previo }).catch(() => {});
      // Se anota antes de esperar: si en la espera pide borrar sus datos, después no queda nada por escribir.
      if (salidas.length) await anotar(env, celular, salidas);
      salidas = [];
      await escribiendo(env, m.id);
      await new Promise((ok) => setTimeout(ok, pausa));
      // Si en la espera pidió otra cosa, ya se le contestó eso: el resultado viejo no se cruza.
      const sigue = await db.prepare("SELECT json_extract(estado, '$.hasta') AS hasta FROM personas WHERE celular = ?").bind(celular).first().catch(() => null);
      if (sigue && sigue.hasta !== ahora + pausa) return;
    }
    await mandar({ ...r, texto: previo ? r.texto.replace(/^¡Hola!.*\n\n/, "") : r.texto });
    for (const s of siguen) await mandar(s);
  } finally {
    await anotado;
    await dePersona;
    if (!r.borrar && salidas.length) await anotar(env, celular, salidas);
  }
}

const sumarUso = (db, mes, respuestas, registros) => db.prepare(`INSERT INTO uso (mes, respuestas, charlas, registros) VALUES (?1, ?2, 1, ?3)
  ON CONFLICT(mes) DO UPDATE SET respuestas = respuestas + ?2, charlas = charlas + 1, registros = registros + ?3`).bind(mes, respuestas, registros);

async function atenderRegistro(env, m, { responde, registrado, avisos = [] }, { celular, numero, fila, dia, mes, puede, delDia }, ahora) {
  const db = env.DB;
  const quien = numero || celular, pendientes = fila?.pendiente ? JSON.parse(fila.pendiente) : [], van = puede ? 1 : 0;
  pendientes.push(...avisos);
  const antes = quien === celular ? fila : await db.prepare("SELECT * FROM personas WHERE celular = ?").bind(quien).first();
  await db.batch([
    db.prepare(`INSERT INTO personas (celular, nombre, registrada, baja, estado, pendiente, dia, respuestas_dia, ultimo, origen) VALUES (?1,?2,?3,?4,'{}',?5,?6,?7,?8,?9)
      ON CONFLICT(celular) DO UPDATE SET nombre=?2, registrada=?3, baja=?4, estado='{}', pendiente=?5, dia=?6, respuestas_dia=?7, ultimo=?8, origen=?9`)
      .bind(quien, registrado?.nombre ?? antes?.nombre ?? null, registrado ? ahora : antes?.registrada ?? null, registrado ? 0 : antes?.baja ?? 0, pendientes.length ? JSON.stringify(pendientes) : null, dia, delDia + van, ahora, antes?.origen ?? "pagina"),
    sumarUso(db, mes, van, registrado ? 1 : 0),
  ]);
  const filas = [{ id: m.id, fecha: ahora, quien: "persona", msg: { tipo: "text", texto: compartioNumero(m) ? "(compartió su número)" : m.text.body }, resultado: registrado ? "registro" : "trámite del registro" }];
  try {
    if (puede) { await enviar(env, celular, responde); filas.push({ id: `${m.id}:1`, fecha: Date.now(), quien: "olfita", msg: { tipo: "text", texto: responde.texto } }); }
  } finally {
    await Promise.all([pendientes.length ? mandarPendientes(env, quien, pendientes).catch(() => {}) : null, anotar(env, quien, filas)]);
  }
}
const compartioNumero = (m) => m.type === "contacts";

// A cualquier otra cosa: el enlace al producto que nombra o, si no se entiende cuál, a la página. Lo mismo no se repite en una hora:
// cada respuesta gasta del tope gratis del mes.
async function mandarALaPagina(env, m, { celular, fila, dia, mes, delDia, perfil, origen, msg }, ahora) {
  const db = env.DB, estado = fila?.estado && fila.estado !== BORRADO ? JSON.parse(fila.estado) : {};
  const pedido = msg.tipo === "text" ? String(msg.texto || "").replace(/\.?\s*acepto la pol[ií]tica de privacidad\b.*$/is, "").slice(0, 300) : "";
  const r = aLaPagina(pedido ? await buscar(db, pedido).catch(() => null) : null, palabras(pedido));
  const repite = estado.pagina > ahora - 3600000 && (!r.de || r.de === estado.de), van = repite ? 0 : 1;
  await db.batch([
    db.prepare(`INSERT INTO personas (celular, nombre, registrada, baja, estado, pendiente, dia, respuestas_dia, ultimo, origen) VALUES (?1,?2,NULL,0,?3,NULL,?4,?5,?6,?7)
      ON CONFLICT(celular) DO UPDATE SET nombre=COALESCE(nombre, ?2), estado=?3, dia=?4, respuestas_dia=?5, ultimo=?6, origen=?7`)
      .bind(celular, (perfil || "").slice(0, 60) || null, JSON.stringify(repite ? { pagina: estado.pagina, de: estado.de } : { pagina: ahora, de: r.de }), dia, delDia + van, ahora, origen),
    ...(van ? [sumarUso(db, mes, 1, 0)] : []),
  ]);
  const filas = [{ id: m.id, fecha: ahora, quien: "persona", msg, producto: r.de }];
  try {
    if (van) { const texto = siglas(r.texto); await enviar(env, celular, { ...r, texto }); filas.push({ id: `${m.id}:1`, fecha: Date.now(), quien: "olfita", msg: { tipo: "text", texto } }); }
  } finally { await anotar(env, celular, filas); }
}

const BORRADO = '{"borrado":true}'; // el estado de quien pidió borrar sus datos
// Quien escribió por última vez con una política anterior y no aceptó: se borra a los 30 días, como le decía esa política.
const POLITICA_15 = Date.UTC(2026, 11, 29, 15, 42); // cuando se publicó

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    // La web pregunta si mostrar el botón: se esconde cerca del tope gratis del mes.
    if (url.pathname === "/estado" && req.method === "GET") {
      const u = await env.DB.prepare("SELECT respuestas FROM uso WHERE mes = ?").bind(hoy(Date.now()).slice(0, 7)).first();
      return Response.json({ abierto: (u?.respuestas || 0) < +env.TOPE_BOTON }, { headers: { "Access-Control-Allow-Origin": "https://chetekcompara.com", "Cache-Control": "public, max-age=300" } });
    }
    if (RUTAS.has(url.pathname)) return desdeLaPagina(env, req, url, ctx, avisarPlanilla);
    if (url.pathname === "/precios" && req.method === "POST") return cargarPrecios(env, req, url);
    if (url.pathname !== "/whatsapp") return new Response("No encontrado", { status: 404 });
    if (req.method === "GET") {
      const q = url.searchParams;
      const bien = env.META_VERIFICACION && q.get("hub.mode") === "subscribe" && q.get("hub.verify_token") === env.META_VERIFICACION;
      return bien ? new Response(q.get("hub.challenge")) : new Response("No", { status: 403 });
    }
    if (req.method !== "POST") return new Response("No", { status: 405 });
    const cuerpo = await req.arrayBuffer();
    if (!(await firmaValida(env, cuerpo, req.headers.get("x-hub-signature-256")))) return new Response("No", { status: 401 });
    const datos = JSON.parse(new TextDecoder().decode(cuerpo));
    const mensajes = (datos.entry || []).flatMap((e) => e.changes || [])
      .filter((c) => c.value?.metadata?.phone_number_id === env.META_NUMERO_ID).flatMap((c) => (c.value.messages || []).map((m) => [m, c.value.contacts?.[0]?.profile?.name]))
      .filter(([m]) => !["reaction", "system", "unsupported"].includes(m.type));
    if (mensajes.length) {
      ctx.waitUntil((async () => {
        for (const [i, [m, perfil]] of mensajes.entries()) {
          try { await atender(env, m, Date.now(), perfil, i === mensajes.length - 1); } catch (err) { console.error("No se pudo contestar:", err.message); }
        }
      })());
    }
    return new Response("ok");
  },

  // Una vez por día: reintenta los avisos a la planilla y borra lo viejo.
  async scheduled(_evento, env, ctx) {
    ctx.waitUntil((async () => {
      const ahora = Date.now();
      const { results } = await env.DB.prepare("SELECT celular, pendiente FROM personas WHERE pendiente IS NOT NULL LIMIT 15").all();
      for (const p of results) await mandarPendientes(env, p.celular, JSON.parse(p.pendiente));
      await env.DB.batch([
        env.DB.prepare("DELETE FROM mensajes WHERE fecha < ?").bind(ahora - 7 * DIA),
        env.DB.prepare("DELETE FROM personas WHERE registrada IS NULL AND baja = 0 AND pendiente IS NULL AND ultimo < ?").bind(Math.min(ahora - 30 * DIA, POLITICA_15)),
        // Pidió borrar sus datos: al día siguiente se va también el número. Si pidió la baja queda, para no escribirle.
        env.DB.prepare("DELETE FROM personas WHERE estado = ? AND baja = 0 AND pendiente IS NULL AND ultimo < ?").bind(BORRADO, ahora - DIA),
        env.DB.prepare("UPDATE personas SET estado = NULL WHERE ultimo < ? AND estado <> ?").bind(ahora - 30 * DIA, BORRADO),
      ]);
      await env.DB.batch(limpiarAltas(env.DB, ahora));
      await limpiarCharlas(env, ahora);
    })());
  },
};
