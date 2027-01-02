// Registro único de la página y Olfita sin precios (2/1/2027). Datos inventados, sin WhatsApp ni internet.
import { test, before, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { leerWeb, armarSQL } from "../armar_indice.mjs";
import { leerCodigo, leerCorreo, leerNombreCompleto } from "../src/registro.js";
import olfita from "../src/index.js";

const comoD1 = (q) => {
  const prepare = (sql) => { const con = (v) => ({ bind: (...x) => con(x), all: async () => ({ results: q.prepare(sql).all(...v) }), first: async () => q.prepare(sql).get(...v) ?? null, run: async () => { q.prepare(sql).run(...v); } }); return con([]); };
  return { prepare, batch: async (l) => { const r = []; for (const s of l) r.push(await s.all()); return r; } };
};
const YO = "595981000111", OTRO = "595982000222", SITIO = "https://chetekcompara.com";
let q, env, enviados, planilla, n = 0;

before(async () => { // los datos de la web, en datos-prueba/, como en olfita.test.mjs
  q = new DatabaseSync(":memory:");
  q.exec(readFileSync(new URL("../esquema.sql", import.meta.url), "utf8"));
  q.exec(armarSQL(await leerWeb(new URL("../../datos-prueba", import.meta.url).pathname.replace(/^\/([A-Z]:)/, "$1").replaceAll("%20", " "))));
});
beforeEach(() => {
  for (const t of ["personas", "mensajes", "uso", "charlas", "altas", "registros", "sesiones"]) q.exec(`DELETE FROM ${t}`);
  enviados = []; planilla = [];
  env = { DB: comoD1(q), META_APP_SECRET: "s", META_TOKEN: "x", META_NUMERO_ID: "1", META_VERSION: "v27.0", REGISTRO_URL: "https://planilla.test/", POLITICA: "v17", CLAVE_REGISTRO: "clave-prueba", SOLO_REGISTRO: "si", GUARDAR_CHARLAS: "si", TOPE_MES: "1000", TOPE_BOTON: "900", TOPE_PERSONA: "20", PAUSA: "0" };
  globalThis.fetch = async (url, op) => {
    if (String(url).startsWith("https://graph.facebook.com/")) { const c = JSON.parse(op.body); if (!c.status) enviados.push(c); return new Response("{}"); }
    if (url === env.REGISTRO_URL) { planilla.push(Object.fromEntries(op.body)); return new Response('{"estado":"ok"}'); }
    throw new Error("Pedido inesperado: " + url);
  };
});
async function pedir(req) { const tareas = [], r = await olfita.fetch(req, env, { waitUntil: (p) => tareas.push(p) }); await Promise.all(tareas); return r; }
const pagina = async (ruta, datos, origen = SITIO) => (await pedir(new Request("https://o.test" + ruta, { method: "POST", headers: { Origin: origen }, body: new URLSearchParams(datos) }))).json();
async function escribir(texto, { de = YO, mas } = {}) {
  const m = { ...(de.includes(".") ? { from_user_id: de } : { from: de }), id: `m${++n}`, type: "text", text: { body: texto }, ...mas };
  const cuerpo = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "1" }, messages: [m], contacts: [{ profile: { name: "Perfil" } }] } }] }] });
  await pedir(new Request("https://o.test/whatsapp", { method: "POST", body: cuerpo, headers: { "x-hub-signature-256": "sha256=" + createHmac("sha256", "s").update(cuerpo).digest("hex") } }));
  return enviados.at(-1);
}
const DATOS = { nombre: "Ana Prueba", correo: "Ana@Ejemplo.com", celular: YO, acepto: "si", producto: "Samsung A17 128GB", ruta: "/p/samsung-a17-128gb/", origen: "instagram", politica: "v17" };
const msj = (c) => `Hola Olfita, quiero registrarme en Chetek. Mi código de registro es ${c}`;
const enlace = (e) => new URL(e.interactive.action.parameters.url);
const pasos = () => planilla.filter((p) => p.tipo === "paso").map((p) => p.paso);

test("registro completo: se confirma por WhatsApp, se abre la página y el enlace sirve una vez", async () => {
  const a = await pagina("/registro", DATOS);
  assert.equal(a.estado, "ok");
  assert.deepEqual(await pagina("/registro/estado", { secreto: a.secreto }), { estado: "esperando" });
  assert.equal(planilla.length, 0); // sin confirmar, nada llega a la planilla
  const r = await escribir(msj(a.codigo));
  assert.match(r.interactive.body.text, /¡Listo, Ana!.*\n\n.*\*ana@ejemplo\.com\*/s);
  assert.equal(r.interactive.action.parameters.display_text, "Volver a Chetek"); // Stefan, 2/1/2027
  const u = enlace(r);
  assert.equal(u.pathname, "/p/samsung-a17-128gb/"); assert.equal(u.searchParams.get("ref"), "instagram");
  const reg = planilla.find((p) => p.acepto);
  assert.deepEqual([reg.nombre, reg.correo, reg.celular, reg.clave, reg.politica], ["Ana Prueba", "ana@ejemplo.com", YO, "clave-prueba", "v17"]);
  const e = await pagina("/registro/estado", { secreto: a.secreto });
  assert.equal(e.estado, "listo"); assert.ok(e.s); assert.deepEqual(Object.keys(e).sort(), ["estado", "s"]);
  assert.equal((await pagina("/registro/enlace", { t: u.searchParams.get("entrar") })).estado, "listo");
  assert.equal((await pagina("/registro/enlace", { t: u.searchParams.get("entrar") })).estado, "vencido");
  assert.deepEqual(pasos(), ["mensaje", "volvio"]); // volver dos veces cuenta una
  assert.ok(!q.prepare("SELECT COALESCE(pendiente,'') || COALESCE(estado,'') AS x FROM personas").get().x.includes("clave-prueba"));
  assert.ok(q.prepare("SELECT registrada FROM personas").get().registrada);
});

test("entra con el correo desde otro equipo, sin que se vea ningún dato", async () => {
  assert.deepEqual(await pagina("/entrar", { correo: "ana@ejemplo.com" }), { estado: "nuevo" });
  await escribir(msj((await pagina("/registro", DATOS)).codigo));
  const e = await pagina("/entrar", { correo: " ANA@ejemplo.com " });
  assert.equal(e.estado, "listo"); assert.deepEqual(Object.keys(e).sort(), ["estado", "s"]);
  assert.deepEqual(await pagina("/registro", { ...DATOS, celular: OTRO }), { estado: "ya" });
  planilla = [];
  assert.deepEqual(await pagina("/vista", { s: e.s, producto: "TV", categoria: "televisores" }), { estado: "ok" });
  assert.deepEqual([planilla[0].tipo, planilla[0].celular], ["vista", YO]);
  assert.deepEqual(await pagina("/vista", { s: "inventada", producto: "TV" }), { estado: "salir" });
});

test("corrige su correo por el chat; quien no está registrado, no", async () => {
  await escribir(msj((await pagina("/registro", DATOS)).codigo));
  assert.match((await escribir("ana.nueva@ejemplo.com")).text.body, /ana\.nueva@ejemplo\.com/);
  assert.equal((await pagina("/entrar", { correo: "ana.nueva@ejemplo.com" })).estado, "listo");
  assert.equal((await pagina("/entrar", { correo: DATOS.correo })).estado, "nuevo");
  assert.match(JSON.stringify(await escribir("otro@ejemplo.com", { de: OTRO })), /whatsapp-olfita/);
  assert.equal((await pagina("/entrar", { correo: "otro@ejemplo.com" })).estado, "nuevo");
});

test("desde otro número no se registra, y la página se entera", async () => {
  const a = await pagina("/registro", DATOS), r = await escribir(msj(a.codigo), { de: OTRO });
  assert.match(r.interactive.body.text, /número distinto/); assert.ok(!JSON.stringify(r).includes(YO));
  assert.deepEqual(await pagina("/registro/estado", { secreto: a.secreto }), { estado: "otro" });
  assert.equal(q.prepare("SELECT COUNT(*) AS n FROM registros").get().n, 0);
  assert.ok(!planilla.some((p) => p.acepto));
  await escribir(msj(a.codigo)); // desde el bueno, después, sí
  assert.equal((await pagina("/registro/estado", { secreto: a.secreto })).estado, "listo");
});

test("WhatsApp con el número escondido: lo pide y termina cuando lo comparte", async () => {
  const a = await pagina("/registro", DATOS), de = "PY.abc123";
  assert.equal((await escribir(msj(a.codigo), { de })).interactive.type, "request_contact_info");
  const comparte = (origin, wa_id) => escribir("", { de, mas: { type: "contacts", text: undefined, contacts: [{ origin, phones: [{ wa_id }] }] } });
  await comparte("other", YO); // una tarjeta de contacto cualquiera no prueba nada
  assert.equal((await pagina("/registro/estado", { secreto: a.secreto })).estado, "numero");
  await comparte("contact_request", YO);
  assert.equal((await pagina("/registro/estado", { secreto: a.secreto })).estado, "listo");
});

test("un código vencido o inventado no registra, y lo no confirmado se borra", async () => {
  const a = await pagina("/registro", DATOS);
  assert.match((await escribir(msj("999999" === a.codigo ? "999998" : "999999"))).interactive.body.text, /ya no sirve/);
  q.exec(`UPDATE altas SET creada = creada - ${86400000 + 1}`);
  assert.match((await escribir(msj(a.codigo))).interactive.body.text, /ya no sirve/);
  const tareas = []; await olfita.scheduled({}, env, { waitUntil: (p) => tareas.push(p) }); await Promise.all(tareas);
  assert.equal(q.prepare("SELECT COUNT(*) AS n FROM altas").get().n, 0);
});

test("sin respuestas gratis el registro igual se confirma, sin contestar ni cobrar", async () => {
  const a = await pagina("/registro", DATOS);
  env.TOPE_MES = "0"; await escribir(msj(a.codigo));
  assert.equal(enviados.length, 0);
  assert.equal((await pagina("/registro/estado", { secreto: a.secreto })).estado, "listo");
});

test("si la planilla falla, el registro no se pierde", async () => {
  const a = await pagina("/registro", DATOS), bien = globalThis.fetch;
  globalThis.fetch = async (url, op) => (url === env.REGISTRO_URL ? new Response("x", { status: 500 }) : bien(url, op));
  await escribir(msj(a.codigo));
  globalThis.fetch = bien;
  const t = []; await olfita.scheduled({}, env, { waitUntil: (p) => t.push(p) }); await Promise.all(t);
  assert.equal(planilla.filter((p) => p.acepto)[0].clave, "clave-prueba"); assert.deepEqual(pasos(), ["mensaje"]);
});

test("controla los datos, el origen del pedido, el freno y no cuenta al equipo", async () => {
  for (const [campo, v] of [["nombre", "Ana"], ["correo", "ana@ejemplo"], ["celular", "595211234567"]]) assert.equal((await pagina("/registro", { ...DATOS, [campo]: v })).campo, campo);
  assert.equal((await pagina("/registro", DATOS, "https://otra.test")).estado, "no");
  assert.equal((await pagina("/registro", { ...DATOS, acepto: "" })).estado, "no");
  const a = await pagina("/registro", { ...DATOS, equipo: "1", ruta: "https://mala.test/" });
  assert.equal(enlace(await escribir(msj(a.codigo))).host, "chetekcompara.com");
  await pagina("/registro/estado", { secreto: a.secreto }); assert.deepEqual(pasos(), []);
  env.FRENO = { limit: async () => ({ success: false }) };
  assert.equal((await pagina("/entrar", { correo: "a@b.com" })).estado, "despacio");
  assert.equal(leerCorreo("a..b@c.com"), ""); assert.equal(leerNombreCompleto("  José  Núñez "), "José Núñez"); assert.equal(leerNombreCompleto("J P"), "");
  assert.equal(leerCodigo("REGISTRO 482913"), "482913"); assert.equal(leerCodigo("0981000111"), ""); assert.equal(leerCodigo("tele de 482913"), "");
});

test("Olfita ya no da precios: manda al producto, a la búsqueda o a la página", async () => {
  const uno = await escribir("hola cuanto sale el samsung a17 128gb?");
  assert.equal(enlace(uno).searchParams.get("q"), "Samsung A17 128GB");
  assert.match(uno.interactive.body.text, /Encontré \*Samsung A17 128GB\*/);
  assert.equal(enlace(await escribir("y otro samsung tenes")).searchParams.get("q"), "samsung");
  assert.equal(enlace(await escribir("Hola Olfita, busco Xiaomi Redmi 15C 256GB. Acepto la política de privacidad: chetekcompara.com/privacidad")).searchParams.get("q").toLowerCase(), "xiaomi redmi 15c 256gb");
  const general = await escribir("hola", { de: OTRO });
  assert.equal(enlace(general).search, "?ref=whatsapp-olfita");
  const van = enviados.length; await escribir("gracias", { de: OTRO }); await escribir("", { de: OTRO, mas: { type: "audio", text: undefined } });
  assert.equal(enviados.length, van); // no repite lo mismo en una hora
  assert.doesNotMatch(JSON.stringify(enviados), /Gs\.|99000|99\.000|Alex|Olier/);
  assert.equal(planilla.length, 0); // y no registra a nadie
});

test("baja y borrar mis datos siguen andando; borrar desconecta los equipos", async () => {
  const a = await pagina("/registro", DATOS); await escribir(msj(a.codigo));
  const { s } = await pagina("/entrar", { correo: DATOS.correo });
  assert.equal((await escribir("BAJA")).text.body, "Listo: Chetek no te va a contactar más. Gracias por avisarme 🐾");
  assert.equal((await pagina("/vista", { s, producto: "TV" })).estado, "ok"); // la baja corta los avisos, no la entrada
  assert.match((await escribir("borrar mis datos")).text.body, /borré tus datos/);
  assert.deepEqual(await pagina("/vista", { s, producto: "TV" }), { estado: "salir" });
  assert.deepEqual(await pagina("/entrar", { correo: DATOS.correo }), { estado: "nuevo" });
});
