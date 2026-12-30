// Pruebas de Olfita con los datos reales de la web, sin WhatsApp, sin internet y sin instalar nada.
// Antes: copiar comparacion.csv, exclusivas.csv e info.json de la rama datos (reporte/) a datos-prueba/.
import { test, before, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { createHmac, createSign, generateKeyPairSync } from "node:crypto";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { leerWeb, armarFilas, armarSQL, detalle, gancho } from "../armar_indice.mjs";
import { lotes } from "../subir_precios.mjs";
import { buscar, corregir, palabras, tope } from "../src/buscar.js";
import { leerPermiso, leerNombre } from "../src/charla.js";
import { clave, EN_CATEGORIA, limites } from "../src/precios.js";
import { leerLista } from "../src/lista.js";
import { leerOrigen } from "../src/origen.js";
import olfita from "../src/index.js";
import { PRODUCTOS, ENLACES } from "../../web/electroban.js";
import { PEDIDOS } from "./pedidos.mjs";

// La misma forma de uso que D1, sobre SQLite.
function comoD1(sqlite) {
  const prepare = (sql) => {
    const con = (v) => {
      // El límite de D1 que SQLite no tiene.
      if (/GLOB|LIKE/.test(sql) && v.some((x) => /[*%]/.test(x) && Buffer.byteLength(String(x)) > 50)) throw new Error("LIKE or GLOB pattern too complex");
      return {
      bind: (...x) => con(x),
      all: async () => ({ results: sqlite.prepare(sql).all(...v) }),
      first: async () => sqlite.prepare(sql).get(...v) ?? null,
      run: async () => ({ meta: { changes: Number(sqlite.prepare(sql).run(...v).changes) } }),
      };
    };
    return con([]);
  };
  return { prepare, batch: async (l) => { const r = []; for (const s of l) r.push(await s.all()); return r; } };
}

const YO = "595981123456", SECRETO = "secreto-de-prueba";
let web, sqlite, env, enviados, planilla, planillaAnda, n = 0;

before(async () => {
  web = await leerWeb(new URL("../../datos-prueba", import.meta.url).pathname.replace(/^\/([A-Z]:)/, "$1").replaceAll("%20", " "));
  sqlite = new DatabaseSync(":memory:");
  sqlite.exec(readFileSync(new URL("../esquema.sql", import.meta.url), "utf8"));
  sqlite.exec(armarSQL(web));
});

beforeEach(() => {
  sqlite.exec("DELETE FROM personas; DELETE FROM mensajes; DELETE FROM uso; DELETE FROM charlas; DELETE FROM cargas;");
  enviados = []; planilla = []; planillaAnda = true;
  env = { DB: comoD1(sqlite), META_APP_SECRET: SECRETO, META_TOKEN: "x", META_VERIFICACION: "v", META_NUMERO_ID: "1", META_VERSION: "v27.0", REGISTRO_URL: "https://planilla.test/", POLITICA: "v8", TOPE_MES: "1000", TOPE_BOTON: "900", TOPE_PERSONA: "20", PAUSA: "0" };
  globalThis.fetch = async (url, op) => {
    if (String(url).startsWith("https://graph.facebook.com/")) { const c = JSON.parse(op.body); if (!c.status) enviados.push(c); return new Response("{}"); }
    if (url === env.REGISTRO_URL) {
      if (!planillaAnda) return new Response("caída", { status: 500 });
      planilla.push(Object.fromEntries(op.body)); return new Response("ok");
    }
    throw new Error("Pedido inesperado: " + url);
  };
});

async function mandar(texto, { de = YO, id = `m${++n}`, toca, tipo = toca ? "interactive" : "text", firma, perfil = "🌸", hora } = {}) {
  const cuerpo = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "1" }, messages: [{ ...(de.includes(".") ? { from_user_id: de } : { from: de }), id, type: tipo, ...(hora ? { timestamp: String(hora) } : {}), ...(toca ? { interactive: toca } : tipo === "text" ? { text: { body: texto } } : {}) }], contacts: [{ profile: { name: perfil } }] } }] }] });
  const tareas = [];
  const r = await olfita.fetch(new Request("https://o.test/whatsapp", { method: "POST", body: cuerpo, headers: { "x-hub-signature-256": firma ?? "sha256=" + createHmac("sha256", SECRETO).update(cuerpo).digest("hex") } }), env, { waitUntil: (p) => tareas.push(p) });
  await Promise.all(tareas);
  const m = enviados.at(-1);
  return { estado: r.status, texto: m?.text?.body ?? m?.interactive?.body.text, i: m?.interactive };
}
const cuerpos = (desde = 0) => enviados.slice(desde).map((m) => m.text?.body ?? m.interactive.body.text);
// Toca el renglón o el botón que diga eso en el último mensaje que los tenga.
async function tocar(que, op = {}) {
  const i = enviados.findLast((m) => m.interactive && m.interactive.type !== "cta_url").interactive, lista = i.type === "list";
  const f = (lista ? i.action.sections[0].rows : i.action.buttons.map((b) => b.reply)).find((x) => que.test(x.title));
  assert.ok(f, `No hay ${que}`);
  return mandar("", { ...op, toca: { [lista ? "list_reply" : "button_reply"]: f } });
}
const registros = () => planilla.filter((p) => p.acepto === "si");
const TIENDAS = () => Object.values(web.D.TIENDAS);

test("cada comparación tiene las mismas tiendas, precios y orden que la web", () => {
  const filas = new Map(sqlite.prepare("SELECT id, detalle, gancho FROM productos").all().map((f) => [f.id, { ...f, detalle: f.detalle.replaceAll("\u2060", "") }]));
  assert.equal(filas.size, web.productos.length);
  for (const p of web.productos) {
    const { detalle, gancho } = filas.get(clave(p.categoria, p.id));
    const lineas = detalle.split("\n").filter((l) => /^\d+\. \*/.test(l));
    assert.equal(lineas.length, p.ofertas.length, p.nombre);
    p.ofertas.forEach((o, i) => {
      assert.ok(lineas[i].startsWith(`${i + 1}. *${o.tiendaNombre}*${o.sinStock ? " (sin stock)" : o.aviso ? ` (${o.aviso.toLowerCase()})` : ""}: `), `${p.nombre}: ${lineas[i]}`);
      if (o.contado == null) { assert.match(lineas[i], /: no publica el contado · /, p.nombre); assert.doesNotMatch(lineas[i], /contado · sin cuotas|Gs\. 0/); }
      else assert.equal(+/Gs\. ([\d.]+) contado/.exec(lineas[i])[1].replaceAll(".", ""), Math.round(o.contado));
      if (!o.conTarjeta && o.tieneCuotas) assert.ok(lineas[i].includes(o.cuota.replace(" x ", " × ")));
    });
    assert.ok(detalle.length <= 3800);
    if (p.unica) assert.equal(gancho, "");
  }
});

test("30 pedidos reales encuentran lo que corresponde, sin IA", async () => {
  assert.equal(PEDIDOS.length, 30);
  const fallas = [];
  for (const [pedido, espera] of PEDIDOS) {
    const r = await buscar(env.DB, pedido, null);
    const nombres = r.filas.map((f) => f.nombre);
    const bien = espera === null ? !nombres.length : nombres.length && nombres.every((x) => espera.test(x));
    if (!bien) fallas.push(`${pedido} -> ${nombres.join(" | ") || "nada"}`);
  }
  assert.deepEqual(fallas, []);
});

test("una charla completa: muestra la cuota sin la tienda, pide permiso, registra y compara", async () => {
  const p = web.productos.find((x) => !x.unica && x.cuotaGancho && x.ofertas.length >= 5);
  let r = await mandar(`Hola Olfita, busco ${p.nombre}`);
  assert.equal(enviados.length, 1);
  assert.match(r.texto, /^¡Hola! Soy Olfita 🐾[\s\S]*¿A nombre de quién lo anoto\?$/);
  r = await mandar("Marta");
  assert.equal(enviados.length, 3); // avisa que sale a olfatear y después trae el resultado
  assert.match(cuerpos()[1], /^Caso asignado a \*Marta\*.*olfatear/);
  assert.equal(registros().length, 0);
  assert.equal(sqlite.prepare("SELECT respuestas FROM uso").get().respuestas, 3);
  assert.doesNotMatch(r.texto, /asistente|virtual/i);
  if (/Respondé con el número/.test(r.texto)) r = await mandar("1");
  assert.match(r.texto, /Es gratis[\s\S]*\n\nPolítica de privacidad: https:\/\/chetekcompara\.com\/privacidad$/);
  for (const t of TIENDAS()) assert.ok(!r.texto.includes(t), `Mostró la tienda ${t} sin registro`);
  assert.equal(registros().length, 0);
  r = await mandar("si, soy marta gómez");
  assert.match(r.texto, /^¡Gracias, Marta!/);
  assert.match(r.texto, /Cuota más baja, con crédito de la tienda: \*.*\nY? ?|Más barato al contado: \*/);
  assert.ok(r.texto.length < 900, `Resumen largo: ${r.texto.length}`);
  assert.match(r.texto, /\*TODAS\*/);
  const todas = (await mandar("Todas")).texto;
  assert.equal(todas.split("\n").filter((l) => /^\d+\. \*/.test(l)).length, p.ofertas.length);
  assert.equal(registros().length, 1);
  assert.deepEqual({ ...registros()[0], id: 0, producto: 0 }, { celular: YO, origen: "olfita-whatsapp", nombre: "Marta Gómez", producto: 0, alertas: "si", acepto: "si", politica: "v8", id: 0 });
  r = await mandar(`${p.nombre}`);
  assert.doesNotMatch(r.texto, /aceptás/);
});

test("solo un sí claro es permiso", () => {
  for (const t of ["Sí, soy Marta", "si soy marta", "Si acepto, me llamo Marta", "dale, marta", "SI. MARTA", "acepto soy Marta", "Sí! Marta 👍"]) assert.deepEqual([leerPermiso(t).si, leerPermiso(t).nombre], [true, "Marta"], t);
  for (const t of ["si", "Sí!", "acepto", "dale 👍", "ok gracias"]) assert.deepEqual(leerPermiso(t), { si: true }, t);
  for (const t of ["Marta", "soy Marta"]) assert.equal(leerPermiso(t).si, false, t);
  for (const t of ["si tienen el a26?", "si tienen el a26", "si pero no quiero que me llamen", "si no me escriben", "sino nada", "siempre", "bueno y cuanto sale", "?", "claro el celular", "si quiero ver", "no se"]) assert.ok(!(leerPermiso(t).si && leerPermiso(t).nombre) && !leerPermiso(t).si, t);
  for (const t of ["no", "No, gracias", "no acepto"]) assert.deepEqual(leerPermiso(t), { no: true }, t);
});

async function hastaPermiso(de = YO) {
  const p = web.productos.find((x) => !x.unica && x.cuotaGancho && x.ofertas.length >= 5);
  let r = await mandar(`busco ${p.nombre}`, { de });
  if (/A nombre de quién/.test(r.texto)) r = await mandar("Marta", { de });
  if (r.i?.action.sections?.[0].rows.at(-1).id === "r:todo") r = await tocar(/No sé/, { de });
  if (/Respondé con el número/.test(r.texto)) r = await mandar("1", { de });
  return r;
}

test("sin permiso no se registra: ni con el nombre del caso ni con un no", async () => {
  await hastaPermiso();
  assert.match((await mandar("Marta")).texto, /Me falta tu permiso/);
  assert.equal(registros().length, 0);
  assert.match((await mandar("si")).texto, /¡Gracias, Marta!/);
  assert.equal(registros().length, 1);
  await hastaPermiso("595971000001");
  assert.match((await mandar("no gracias", { de: "595971000001" })).texto, /no te registro/);
  assert.doesNotMatch(sqlite.prepare("SELECT estado FROM personas WHERE celular = '595971000001'").get().estado || "", /Marta/);
  await hastaPermiso("595971000002");
  assert.match((await mandar("si, soy pedro", { de: "595971000002" })).texto, /¡Gracias, Pedro!/);
  assert.equal(registros().length, 2);
});

test("sin nombre no hay caso: lo explica, no repite la frase, no se traba y se retoma con el nombre", async () => {
  await mandar("samsung a17 128gb");
  const dichas = [];
  for (const t of ["no", "no quiero decir mi nombre", "anonimo", "para que?", "2", "no", "hola"]) {
    const { texto } = await mandar(t);
    assert.match(texto, /nombre|apodo/, t);
    assert.doesNotMatch(texto, /Gs\./, t);
    assert.notEqual(texto, dichas.at(-1), t);
    dichas.push(texto);
  }
  assert.match(dichas[0], /sin nombre no me dejan abrir el caso/);
  assert.match((await mandar("flaca")).texto, /A17/);
  assert.match((await mandar("si")).texto, /¡Gracias, Flaca!/);
  const de = "595971000011";
  await mandar("samsung a17 128gb", { de });
  assert.match((await mandar("BAJA", { de })).texto, /no te va a contactar más/);
  const otro = "595971000012";
  await mandar("samsung a17 128gb", { de: otro });
  assert.match((await mandar("heladera whirlpool", { de: otro })).texto, /Cambio el caso[\s\S]*A nombre de quién/);
  assert.match((await mandar("a nombre de Rosa, gracias", { de: otro })).texto, /asignado a \*Rosa\*[\s\S]*tamaño/);
  const r = await mandar("Hola, soy Marta y busco samsung a17 128gb", { de: "595971000013" });
  assert.match(r.texto, /Marta[\s\S]*A17[\s\S]*Te muestro dónde/);
});

test("qué cuenta como nombre", () => {
  for (const [t, n] of [["Marta", "Marta"], ["soy marta", "Marta"], ["a nombre de Marta Gómez", "Marta Gómez"], ["Marta, gracias", "Marta"], ["hola, me llamo Ana María", "Ana María"], ["es para Titi", "Titi"], ["Ña Chola", "Ña Chola"], ["Marta 😊", "Marta"]]) assert.equal(leerNombre(t).nombre, n, t);
  for (const t of ["hola", "buenas tardes", "baja", "no", "nadie", "chau", "2", "¿para qué?", "cuanto sale"]) assert.equal(leerNombre(t).nombre, undefined, t);
});

test("en vez del permiso, otra búsqueda", async () => {
  await hastaPermiso();
  assert.doesNotMatch((await mandar("samsung")).texto, /Samsung!/);
  assert.equal(registros().length, 0);
});

test("celular de otro país: muestra la cuota, no pide datos", async () => {
  assert.match((await hastaPermiso("5491122223333")).texto, /solo a celulares de Paraguay/);
});

test("con nombre de usuario de WhatsApp (sin número): contesta igual, no pide datos ni anota", async () => {
  const id = "PY.13491208655302741918";
  assert.match((await hastaPermiso(id)).texto, /no me muestra tu número/);
  assert.equal(enviados.at(-1).recipient, id);
  assert.equal(enviados.at(-1).to, undefined);
  assert.match((await mandar("BAJA", { de: id })).texto, /chetekpy@gmail\.com con el celular que usaste/);
  assert.match((await mandar("borrar mis datos", { de: id })).texto, /borré tus datos de este chat/);
  assert.equal(planilla.length, 0);
});

test("baja, borrar datos, persona, robot, audio y otros temas", async () => {
  await hastaPermiso(); await mandar("si, soy marta");
  assert.match((await mandar("BAJA")).texto, /no te va a contactar más/);
  assert.match(planilla.at(-1).producto, /BAJA/);
  assert.equal(sqlite.prepare("SELECT baja FROM personas").get().baja, 1);
  assert.doesNotMatch((await mandar("avisame si baja el precio de la heladera")).texto, /no te va a contactar/);
  assert.match((await mandar("quiero que borren mis datos")).texto, /borré tus datos/);
  assert.deepEqual({ ...sqlite.prepare("SELECT nombre, registrada FROM personas").get() }, { nombre: null, registrada: null });
  assert.match((await mandar("quiero hablar con una persona")).texto, /chetekpy@gmail.com/);
  assert.match((await mandar("sos un robot?")).texto, /No soy una persona.*automáticas/);
  assert.match((await mandar("", { tipo: "audio" })).texto, /Escribime/);
  assert.match((await mandar("quien gano el partido de olimpia")).texto, /no encontré el rastro/);
});

test("firma falsa, mensaje repetido y reacciones", async () => {
  assert.equal((await mandar("hola", { firma: "sha256=" + "0".repeat(64) })).estado, 401);
  assert.equal((await mandar("hola", { firma: "" })).estado, 401);
  assert.equal(enviados.length, 0);
  await mandar("hola", { id: "igual" }); await mandar("hola", { id: "igual" });
  assert.equal(enviados.length, 1);
  await mandar("", { tipo: "reaction" });
  assert.equal(enviados.length, 1);
});

test("topes: 20 por persona por día, botón a las 900, silencio a las 1.000", async () => {
  for (let i = 0; i < 25; i++) await mandar("hola");
  assert.equal(enviados.length, 20);
  assert.match(enviados[19].text.body, /Mañana seguimos/);
  const estado = async () => (await (await olfita.fetch(new Request("https://o.test/estado"), env, {})).json()).abierto;
  sqlite.exec("UPDATE uso SET respuestas = 899"); assert.equal(await estado(), true);
  sqlite.exec("UPDATE uso SET respuestas = 900"); assert.equal(await estado(), false);
  await mandar("hola", { de: "595971000009" }); assert.equal(enviados.length, 21);
  sqlite.exec("UPDATE uso SET respuestas = 1000");
  await mandar("hola", { de: "595971000009" }); assert.equal(enviados.length, 21);
});

test("si la planilla falla, el registro no se pierde", async () => {
  await hastaPermiso(); planillaAnda = false;
  assert.match((await mandar("si, soy marta")).texto, /¡Gracias, Marta!/);
  assert.equal(registros().length, 0);
  planillaAnda = true;
  const t = []; await olfita.scheduled({}, env, { waitUntil: (p) => t.push(p) }); await Promise.all(t);
  assert.equal(registros().length, 1);
  assert.equal(sqlite.prepare("SELECT pendiente FROM personas").get().pendiente, null);
});

test("IA: ayuda si anda, no molesta si se cae, y nunca se muestra lo que dice", async () => {
  env.MODELO_IA = "m";
  const pedido = "nesesito una maquina que lave ropa sola";
  env.AI = { run: async () => ({ response: '{"busca":"lavarropas"}' }) };
  await mandar(pedido);
  assert.match((await mandar("Marta")).texto, /di con esto/);
  env.AI = { run: async () => { throw new Error("se acabó lo gratis"); } };
  assert.ok((await mandar(pedido)).texto);
  env.AI = { run: async () => ({ response: "El Samsung sale Gs. 5" }) };
  assert.doesNotMatch((await mandar(pedido)).texto, /Gs\. 5\b/);
});

test("tope de cuota", async () => {
  assert.deepEqual([tope("heladera hasta 150 mil por mes").monto, tope("tv menos de 200.000").por, tope("tv hasta 2.500.000").por, tope("tv de hasta 50 pulgadas")], [150000, "cuota", "contado", null]);
  const r = await buscar(env.DB, "heladera hasta 150 mil por mes", null);
  assert.ok(r.filas.length && r.filas.every((f) => +/× Gs\. ([\d.]+)/.exec(f.gancho)[1].replaceAll(".", "") <= 150000));
  assert.deepEqual(palabras("quiero un iphone15 de 128 gb en 12 cuotas"), ["iphone", "15", "128"]);
});

test("preguntas difíciles: contesta la verdad y no busca un producto", async () => {
  for (const t of ["de donde sacan los precios?", "¿Cómo consiguen esos precios?"]) assert.match((await mandar(t)).texto, /Son precios publicados/, t);
  for (const t of ["ustedes tienen acuerdo con las tiendas?", "son parte de otra empresa?", "ustedes son de Fulano?", "quien esta detras de chetek", "tienen empresas relacionadas?", "a que grupo pertenecen", "que empresa es chetek", "chetek y su grupo quienes son", "trabajan con otras empresas"]) assert.match((await mandar(t)).texto, /relación con otras empresas y con las tiendas[\s\S]*privacidad/, t);
  for (const t of ["es gratis?", "tiene costo?"]) assert.match((await mandar(t)).texto, /Es gratis/, t);
  for (const t of ["no quiero que me escriban más", "dejen de escribirme por favor", "Stop"]) assert.match((await mandar(t, { de: "595971000005" })).texto, /no te va a contactar más/, t);
  assert.doesNotMatch((await mandar("cuanto cuesta la heladera")).texto, /Es gratis/);
});

test("que la contacten: solo si lo pide, con un sí aparte, y apagado hasta definir quién llama", async () => {
  await hastaPermiso(); await mandar("si, soy marta");
  assert.match((await mandar("quiero comprarlo")).texto, /no vendo. Tocá el enlace/);
  env.CONTACTO = "si";
  assert.match((await mandar("quiero comprarlo")).texto, /¿Le paso tu nombre/);
  const antes = planilla.length;
  assert.match((await mandar("no")).texto, /no le paso nada/);
  assert.equal(planilla.length, antes);
  await mandar("quiero que me llamen");
  assert.match((await mandar("si")).texto, /le paso tu pedido/);
  assert.match(planilla.at(-1).producto, /PIDE QUE LO CONTACTEN/);
});

test("lo que falló en el ensayo del 26/12: Rosa es un nombre, y un número o un no sueltos no son una búsqueda", async () => {
  await hastaPermiso();
  assert.match((await mandar("2")).texto, /me falta tu permiso/);
  assert.match((await mandar("dale, rosa")).texto, /¡Gracias, Rosa!/);
  await hastaPermiso("595971000007");
  assert.doesNotMatch((await mandar("si, samsung", { de: "595971000007" })).texto, /Gracias/);
  await hastaPermiso("595971000009");
  assert.doesNotMatch((await mandar("planchas", { de: "595971000009" })).texto, /¡Hola, Planchas/);
  assert.equal(registros().length, 1);
  await mandar("heladeras", { de: "595971000008" }); await mandar("Ana", { de: "595971000008" });
  assert.match((await mandar("no gracias", { de: "595971000008" })).texto, /Está bien/);
  assert.match((await mandar("cuanto es el envio a encarnacion?", { de: "595971000008" })).texto, /Eso no lo sé/);
});

test("BAJA desde el primer mensaje: contesta, la anota y no la deshace una búsqueda", async () => {
  let i = 0;
  for (const t of ["BAJA", "Baja.", "baja!!", "Baja por favor", "quiero darme de baja", " BAJA "]) {
    const de = `59597100002${i++}`;
    assert.match((await mandar(t, { de })).texto, /no te va a contactar más/, t);
    assert.match(planilla.at(-1).producto, /PIDIÓ BAJA/, t);
    assert.equal(planilla.at(-1).celular, de);
    await mandar("samsung a17 128gb", { de });
    assert.equal(sqlite.prepare("SELECT baja FROM personas WHERE celular = ?").get(de).baja, 1, t);
  }
  planillaAnda = false;
  await mandar("BAJA", { de: "595971000030" });
  assert.ok(sqlite.prepare("SELECT pendiente FROM personas WHERE celular = '595971000030'").get().pendiente);
  planillaAnda = true;
  const t = []; await olfita.scheduled({}, env, { waitUntil: (p) => t.push(p) }); await Promise.all(t);
  assert.match(planilla.at(-1).producto, /PIDIÓ BAJA/);
});

test("la tienda que publica solo cuotas: nunca un contado inventado, compite por la cuota y lleva su fecha", () => {
  const { D } = web, o = (x) => ({ tieneCuotas: true, url: "", aviso: "", ...x });
  const tigo = o({ tienda: "tigo", tiendaNombre: "Tigo", contado: null, sinContado: true, cuota: "24 x Gs. 50.000", valeCuota: true, vale: false });
  const otra = o({ tienda: "alex", tiendaNombre: "Alex", contado: 900000, cuota: "24 x Gs. 50.000", valeCuota: true, vale: true });
  const p = { id: "gx", nombre: "Prueba X", categoria: "celulares", texto: "prueba x", conStock: true, ofertas: [otra, tigo], mejorContado: otra, dondeContado: "Alex", desde: 900000, cuotaGancho: { n: 24, monto: 50000, oferta: otra } };
  const t = detalle(p, D, "2026-12-29", { tigo: "2026-12-28" });
  assert.match(t, /Cuota más baja, con crédito de la tienda: 24 × Gs\. 50\.000 en Alex y Tigo/);
  assert.match(t, /2\. \*Tigo\*: no publica el contado · 24 × Gs\. 50\.000/);
  assert.match(t, /Precios del 29\/12\. Tigo, al 28\/12\./);
  // La única disponible es la que no publica contado.
  const sola = { ...p, id: "gy", conStock: false, ofertas: [tigo], mejorContado: tigo, desde: null, cuotaGancho: { n: 24, monto: 50000, oferta: tigo } };
  assert.equal(gancho(sola), "desde 24 × Gs. 50.000");
  assert.doesNotMatch(detalle(sola, D, "2026-12-29"), /Más barato al contado|no hay stock|Gs\. 0/);
  const db = new DatabaseSync(":memory:");
  db.exec(armarSQL({ D, productos: [sola], fecha: "2026-12-29", atrasadas: {} }));
  assert.equal(db.prepare("SELECT contado FROM productos").get().contado, null);
});

test("carga automática de precios: solo desde nuestro GitHub, completa o nada", async () => {
  const { privateKey, publicKey } = generateKeyPairSync("rsa", { modulusLength: 2048 }), otra = generateKeyPairSync("rsa", { modulusLength: 2048 }).privateKey;
  const b = (o) => Buffer.from(JSON.stringify(o)).toString("base64url");
  const bueno = { iss: "https://token.actions.githubusercontent.com", aud: "olfita", repository: "chetekpy/chetek", ref: "refs/heads/main",
    workflow_ref: "chetekpy/chetek/.github/workflows/precios-olfita.yml@refs/heads/main", nbf: Date.now() / 1000 - 5, exp: Date.now() / 1000 + 300 };
  const firmar = (mas = {}, secreta = privateKey) => { const c = `${b({ alg: "RS256", kid: "k1" })}.${b({ ...bueno, ...mas })}`; return `${c}.${createSign("RSA-SHA256").update(c).sign(secreta, "base64url")}`; };
  globalThis.fetch = async () => Response.json({ keys: [{ ...publicKey.export({ format: "jwk" }), kid: "k1" }] });
  const pedir = async (consulta, body, token = firmar()) => {
    const r = await olfita.fetch(new Request(`https://o.test/precios?${consulta}`, { method: "POST", body, headers: token ? { authorization: `Bearer ${token}` } : {} }), env, {});
    return { estado: r.status, texto: await r.text() };
  };
  for (const malo of [null, "a.b.c", firmar({}, otra), firmar({ aud: "x" }), firmar({ repository: "otro/chetek" }), firmar({ ref: "refs/heads/x" }), firmar({ exp: 1 }), firmar({ workflow_ref: "chetekpy/chetek/.github/workflows/x.yml@refs/heads/main" })]) {
    assert.equal((await pedir("paso=inicio", undefined, malo)).estado, 401);
  }
  const antes = sqlite.prepare("SELECT * FROM productos ORDER BY id").all(), filas = armarFilas(web), partes = lotes(filas);
  assert.ok(partes.length > 1);
  await pedir("paso=inicio"); await pedir("paso=lote", partes[0]);
  assert.equal((await pedir(`paso=fin&filas=${filas.length}`)).estado, 409);
  assert.equal(sqlite.prepare("SELECT COUNT(*) AS n FROM productos").get().n, antes.length);
  assert.equal((await pedir("paso=inicio&huella=abc")).texto, "ok");
  for (const l of partes) assert.equal((await pedir("paso=lote", l)).estado, 200);
  assert.match((await pedir(`paso=fin&filas=${filas.length}&huella=abc`)).texto, new RegExp(`^${filas.length} productos$`));
  assert.deepEqual(sqlite.prepare("SELECT * FROM productos ORDER BY id").all(), antes);
  // Las mismas no se repiten, y hay un tope por día para no gastar las escrituras de las charlas.
  assert.equal((await pedir("paso=inicio&huella=abc")).texto, "igual"); assert.equal((await pedir("paso=inicio&huella=otra")).texto, "ok"); assert.equal((await pedir("paso=inicio&huella=otra")).estado, 429);
  sqlite.exec("UPDATE cargas SET dia = '2026-01-01'"); assert.equal((await pedir("paso=inicio&huella=otra")).texto, "ok");
  // La lista del anuncio y las búsquedas de una categoría no leen la tabla entera.
  const vistas = [], db = comoD1(sqlite), espia = { ...db, prepare: (sql) => (vistas.push(sql), db.prepare(sql)) };
  assert.equal((await leerLista(espia)).length, 5); assert.ok((await buscar(espia, "celular samsung", null)).filas.length);
  for (const sql of vistas) assert.match(sqlite.prepare("EXPLAIN QUERY PLAN " + sql).all().map((x) => x.detail).join(), /SEARCH productos USING PRIMARY KEY \(id>\? AND id<\?\)/);
  // Cada categoría trae sus productos y ninguno de otra; y no hay índice que duplique lo escrito en cada carga.
  for (const { categoria, n } of sqlite.prepare("SELECT categoria, COUNT(*) AS n FROM productos GROUP BY categoria").all()) {
    assert.deepEqual({ ...sqlite.prepare(`SELECT COUNT(*) AS n, MIN(categoria) AS a, MAX(categoria) AS b FROM productos WHERE ${EN_CATEGORIA}`).get(...limites(categoria)) }, { n, a: categoria, b: categoria });
  }
  assert.equal(sqlite.prepare("SELECT COUNT(*) AS n FROM sqlite_master WHERE type = 'index' AND tbl_name = 'productos' AND sql IS NOT NULL").get().n, 0);
});

test("el resultado: uno o dos mensajes con su botón, datos de la web, y ningún contado que WhatsApp tome por teléfono", () => {
  for (const f of armarFilas(web)) {
    assert.doesNotMatch(f[7] + f[8], /Gs\. \d+\.\d{3}\.\d{3}/, f[1]);
    const p = web.productos.find((x) => clave(x.categoria, x.id) === f[0]), partes = JSON.parse(f[7].replaceAll("\u2060", "")), todo = partes.map((x) => x.texto).join("\n");
    assert.ok(partes.length <= 2 && partes.every((x) => !/https?:/.test(x.texto)), f[1]);
    for (const x of partes) if (x.enlace) assert.ok(x.texto.length < 960 && x.enlace.t.length <= 20 && /^https?:/.test(x.enlace.url), `${f[1]}: ${x.texto.length} ${x.enlace.t}`);
    if (p.unica) { assert.equal(partes[0].enlace?.url || "", p.ofertas[0].url || ""); continue; }
    if (p.cuotaGancho) {
      assert.ok(todo.includes(`*${p.cuotaGancho.n} × Gs. `) && todo.includes(p.cuotaGancho.oferta.tiendaNombre), todo);
      if (p.cuotaGancho.oferta.url) assert.equal(partes[0].enlace.url, p.cuotaGancho.oferta.url);
    }
    if (p.conStock) {
      assert.ok(todo.split("\n").find((l) => l.startsWith("Más barato al contado")).includes(`en *${p.dondeContado}*`), todo);
      if (p.mejorContado.url) assert.equal(partes.at(-1).enlace.url, p.mejorContado.url);
    }
  }
});

test("indaga: pregunta el tamaño, entiende lo tocado y lo escrito, y no se olvida de qué hablaban", async () => {
  const pregunta = async (de) => { await mandar("busco una heladera", { de }); return mandar("Marta", { de }); };
  let r = await pregunta(YO);
  assert.match(r.texto, /asignado a \*Marta\*[\s\S]*De qué tamaño/);
  assert.equal(r.i.type, "list");
  r = await tocar(/Mediana/);
  assert.match(cuerpos().at(-2), /me voy a olfatear/i);
  const litros = (t) => t.split("\n").filter((l) => /^\d\. /.test(l)).map((l) => { assert.match(l, /Heladera/); return +/([\d.]+) ?L\b/.exec(l)[1]; });
  assert.ok(litros(r.texto).length === 5 && litros(r.texto).every((l) => l >= 251 && l <= 350), r.texto);
  assert.ok((await mandar("samsung")).texto.split("\n").filter((l) => /^\d\. /.test(l)).every((l) => /Heladera Samsung/.test(l)));
  assert.doesNotMatch((await mandar("hasta 200 mil por mes")).texto, /Celular|TV|Aire|128GB/);
  r = await tocar(/^1\. /);
  assert.deepEqual(r.i.action.buttons.map((b) => b.reply.title), ["Sí, mostrame", "No, gracias"]);
  assert.equal(registros().length, 0);
  await tocar(/Sí/);
  assert.equal(registros().length, 1);
  for (const [i, [texto, a, b]] of [["300 litros", 260, 340], ["300", 260, 340], ["grande", 351, 450], ["muy grande", 451, 9999]].entries()) {
    const de = `59597200000${i}`;
    await pregunta(de);
    assert.ok(litros((await mandar(texto, { de })).texto).every((l) => l >= a && l <= b), texto);
  }
  await pregunta("595972000010");
  assert.match((await mandar("whirlpool", { de: "595972000010" })).texto, /1\. Heladera Whirlpool/);
  await pregunta("595972000011");
  assert.match((await mandar("mejor un televisor", { de: "595972000011" })).texto, /pulgadas/);
  await pregunta("595972000012");
  assert.match((await mandar("BAJA", { de: "595972000012" })).texto, /no te va a contactar más/);
});

test("el botón de la página sigue el libreto: pregunta el nombre, sale a olfatear y no vuelve a pedir el permiso", async () => {
  const texto = "Hola Olfita, busco Samsung A17 128GB. Acepto la política de privacidad: chetekcompara.com/privacidad";
  assert.match((await mandar(texto, { perfil: "Marta Gómez 🌸" })).texto, /Soy Olfita[\s\S]*Caso abierto[\s\S]*A nombre de quién/);
  assert.equal(registros().length, 0);
  await mandar("Marta");
  assert.match(cuerpos()[1], /\*Marta\*.*olfatear/); assert.match(cuerpos()[2], /¡Gracias, Marta![\s\S]*A17/); assert.equal(enviados.length, 3);
  assert.equal(registros().length, 1); assert.equal(registros()[0].nombre, "Marta");
  // Ya registrada, desde el botón otra vez: la saluda por su nombre, sale a olfatear y vuelve con las tiendas.
  await mandar(texto.replace("Samsung A17", "Samsung A07"));
  assert.match(cuerpos()[3], /Marta.*olfatear/); assert.match(cuerpos()[4], /A07/); assert.equal(registros().length, 1);
  // Sin la frase no cuenta como permiso.
  const de = "595971000032"; await mandar("Hola Olfita, busco Samsung A17 128GB", { de }); assert.match((await mandar("Beto", { de })).texto, /Te muestro dónde/);
  assert.equal(registros().length, 1);
});

test("TODAS lleva una lista para ir a cada tienda, y si WhatsApp rechaza los botones va como texto", async () => {
  await mandar("Hola Olfita, busco Samsung A17 128GB. Acepto la política de privacidad"); await mandar("Marta");
  let r = await mandar("todas");
  const filas = r.i.action.sections[0].rows;
  assert.ok(filas.length <= 10 && filas.every((f) => f.title.length <= 24));
  r = await tocar(new RegExp(`^${filas[2].title}$`));
  assert.equal(r.i.type, "cta_url");
  assert.equal((await mandar(filas[2].title)).i.action.parameters.url, r.i.action.parameters.url);
  const antes = globalThis.fetch;
  globalThis.fetch = async (u, op) => (/"interactive"/.test(op.body) ? new Response("{}", { status: 400 }) : antes(u, op));
  assert.ok((await mandar(filas[2].title)).texto.includes(r.i.action.parameters.url));
});

test("lo que se manda respeta los límites de WhatsApp", async () => {
  for (const t of ["heladera", "Marta", "no se", "1", "si", "todas", "tv", "50", "2", "celular", "hasta 150 mil", "1", "sommier", "1,60", "moto", "lavarropas", "aire"]) await mandar(t);
  for (const { interactive: i } of enviados.filter((m) => m.interactive)) {
    assert.ok(i.body.text.length <= (i.type === "list" ? 4096 : 1024));
    for (const f of i.action.sections?.[0].rows || []) assert.ok(f.title.length <= 24 && (f.description || "").length <= 72, f.title);
    if (i.action.button) assert.ok(i.action.button.length <= 20, i.action.button);
    for (const b of i.action.buttons || []) assert.ok(b.reply.title.length <= 20);
  }
});

test("errores de tipeo, lo que no se compara y saludos con nombre", async () => {
  assert.equal(corregir(["wirlpol", "electrolus", "lavaropas", "marciano", "a17"]).join(" "), "whirlpool electrolux lavarropas marciano a17");
  await mandar("eladera wirlpol"); // Mabel se parece a Mabe, pero es un nombre
  assert.match((await mandar("Mabel")).texto, /Caso asignado a \*Mabel\*[\s\S]*tamaño/);
  assert.match((await mandar("no se")).texto, /1\. Heladera Whirlpool/);
  const de = "595971000041";
  assert.match((await mandar("quiero una notebook", { de })).texto, /todavía no lo investigo/);
  assert.match((await mandar("hola, soy Mabel", { de })).texto, /Un gusto, Mabel/);
  assert.match((await mandar("mesa", { de })).texto, /1\. mesa/i);
});

test("si no hay nada por ese monto, sigue en el mismo tipo de producto", async () => {
  for (const t of ["lavarropas electrolux", "Juan"]) await mandar(t);
  assert.match((await mandar("hasta 100 mil")).texto, /1\. Lavarropa/);
});

test("lo que está solo al contado o sin stock no dice crédito, y el aviso de la tienda no se pierde", async () => {
  for (const { nombre } of sqlite.prepare("SELECT nombre FROM productos WHERE gancho LIKE '%contado' ORDER BY tiendas DESC LIMIT 3").all()) {
    sqlite.exec("DELETE FROM personas");
    await mandar(nombre); await mandar("Ana");
    const t = enviados.at(-1).interactive.type === "list" ? (await mandar("1")).texto : cuerpos().at(-1);
    assert.match(t, /al contado\*\./, t);
  }
  const con = sqlite.prepare("SELECT id, detalle FROM productos WHERE tiendas > 1 AND detalle LIKE '%(precio a confirmar)%' LIMIT 1").get();
  if (!con) return;
  const linea = /^(\d+)\. \*.+?\* \(precio a confirmar\)/m.exec(con.detalle)[1];
  sqlite.exec("DELETE FROM personas"); await mandar("hola soy Ana"); await mandar("", { toca: { list_reply: { id: "p:" + con.id, title: "x" } } });
  await mandar("si"); await mandar("todas");
  assert.match((await mandar(linea)).texto, /\(precio a confirmar\)/);
});

test("espera antes del resultado: lo que se dice de paso no la corta y un pedido nuevo no se cruza", async () => {
  await mandar("heladera whirlpool 403"); env.PAUSA = "250";
  const dormir = (ms) => new Promise((ok) => setTimeout(ok, ms));
  let a = mandar("Ana"); await dormir(80);
  assert.equal(enviados.length, 2); // el nombre y "me voy a olfatear", todavía sin resultado
  await mandar("ok"); assert.equal(enviados.length, 2);
  await a; assert.equal(enviados.length, 3); assert.match(cuerpos()[2], /403L/);

  sqlite.exec("DELETE FROM personas"); enviados.length = 0; env.PAUSA = "0";
  await mandar("heladera whirlpool 403"); env.PAUSA = "250";
  a = mandar("Ana"); await dormir(80);
  await mandar("mejor un lavarropas"); await a;
  assert.equal(enviados.length, 3); assert.match(cuerpos()[2], /kilos de ropa/);
  // La baja durante la espera también corta el resultado.
  await mandar("BAJA"); const antes = enviados.length;
  assert.match(cuerpos()[antes - 1], /no te va a contactar/);
});

test("después del resultado, una pregunta sobre ese producto no sale a buscar otra cosa", async () => {
  const de = "595971000044"; await mandar("hola, soy Marta y busco samsung a17 128gb", { de }); await mandar("si", { de });
  const id = () => JSON.parse(sqlite.prepare("SELECT estado FROM personas WHERE celular = ?").get(de).estado).id, era = id(); assert.ok(era);
  for (const t of ["Requisitos", "¿Qué requisitos piden?", "Pero toleran inforcom", "aceptan con informconf?", "estoy en Informconf", "y si soy morosa"]) assert.match((await mandar(t, { de })).texto, /^Yo no vendo, comparo precios de más de 40 tiendas\. Los requisitos del crédito los pone cada tienda/, t);
  for (const t of ["sin entrada", "quiero más información", "me pasas la dirección", "tienen en stock?", "otro color"]) assert.match((await mandar(t, { de })).texto, /Preguntale a la tienda/, t);
  sqlite.exec("UPDATE personas SET respuestas_dia = 0");
  for (const t of ["¿Cuánto es la cuota?", "y al contado cuánto es", "en efectivo", "a cuántas cuotas", "Precio?", "qué tiendas"]) assert.match((await mandar(t, { de })).texto, /A17/i, t);
  assert.equal(id(), era);
  // Si nombra otra cosa, sí la busca.
  assert.match((await mandar("heladera", { de })).texto, /heladera/); assert.match((await mandar("a17 en cuotas", { de })).texto, /A17/i);
});

test("quien pregunta antes de decir qué busca: Olfita aclara que no vende", async () => {
  const de = "595971000046"; await mandar("Buen día", { de });
  for (const t of ["Requisitos para cuotas", "aceptan con informconf?"]) assert.match((await mandar(t, { de })).texto, /^Yo no vendo, .*Los requisitos del crédito.*¿Qué producto investigamos\?$/s, t);
  for (const t of ["¿Son una tienda?", "dónde quedan", "ustedes venden?"]) assert.match((await mandar(t, { de })).texto, /^Yo no vendo, .*¿Qué producto investigamos\?$/s, t);
  assert.match((await mandar("quiero más información", { de })).texto, /^Yo no vendo/);
  for (const t of ["hacen envíos?", "qué garantía tienen", "tarjeta"]) assert.match((await mandar(t, { de })).texto, /Eso no lo sé/, t);
  assert.match((await mandar("samsung a17 128gb", { de })).texto, /A nombre de quién/);
});

test("dos mensajes seguidos: el segundo no pasa por nombre, porque salió antes de la pregunta", async () => {
  const de = "595971000041", s = () => Math.floor(Date.now() / 1000), nombre = () => sqlite.prepare("SELECT estado FROM personas WHERE celular = ?").get(de);
  await mandar("busco samsung a17 128gb", { de, hora: s() });
  const van = enviados.length;
  await mandar("requisitos", { de, hora: s() }); assert.equal(enviados.length, van);
  assert.ok(JSON.parse(nombre().estado).caso);
  // Si en cambio dice quién es, vale aunque llegue enseguida.
  assert.match((await mandar("soy Marta", { de, hora: s() })).texto, /Marta/);
  // Tampoco si lo pregunta más tarde, en lugar de decir su nombre.
  const luego = "595971000045";
  await mandar("busco samsung a17 128gb", { de: luego, hora: s() });
  for (const t of ["Requisitos", "aceptan informconf", "cuánto es la cuota", "son una tienda?"]) assert.match((await mandar(t, { de: luego, hora: s() + 9 })).texto, /nombre de quién/, t);
  assert.match((await mandar("Marta", { de: luego, hora: s() + 20 })).texto, /Marta/);
  const otro = "595971000042";
  await mandar("busco samsung a17 128gb", { de: otro, hora: s() });
  assert.match((await mandar("Marta", { de: otro, hora: s() + 5 })).texto, /Marta/);
  // Si el segundo es otro producto, cambia el caso.
  const mas = "595971000043";
  await mandar("busco samsung a17 128gb", { de: mas, hora: s() });
  assert.match((await mandar("heladera whirlpool", { de: mas, hora: s() })).texto, /Cambio el caso/);
});

test("quien viene del botón de la página queda registrado una sola vez aunque escriba en la espera", async () => {
  env.PAUSA = "200";
  await mandar("Hola Olfita, busco Samsung A17 128GB. Acepto la política de privacidad: chetekcompara.com/privacidad"); const a = mandar("Marta");
  await new Promise((ok) => setTimeout(ok, 60)); await mandar("hola"); await a;
  assert.equal(registros().length, 1); assert.equal(enviados.length, 3); assert.match(cuerpos()[2], /Marta[\s\S]*A17/);
});

const charlas = () => sqlite.prepare("SELECT * FROM charlas ORDER BY fecha, id").all();

test("las charlas no se guardan hasta prenderlo; prendido, queda todo lo que se dijo, una sola vez", async () => {
  await mandar("heladera whirlpool 403"); assert.equal(charlas().length, 0);
  sqlite.exec("DELETE FROM personas"); enviados.length = 0; env.GUARDAR_CHARLAS = "si";
  await mandar("heladera whirlpool 403", { id: "x1" }); await mandar("heladera whirlpool 403", { id: "x1" });
  await mandar("Ana"); await mandar("1"); await tocar(/^Sí/); await mandar("notebook"); await mandar("", { tipo: "audio" });
  await mandar("mi tarjeta es 4111 1111 1111 1111"); await mandar("BAJA");
  const c = charlas(), yo = c.filter((x) => x.quien === "persona"), ella = c.filter((x) => x.quien === "olfita");
  assert.equal(yo.length, 8); assert.ok(c.every((x) => x.celular === YO && x.fecha > 0));
  // Cada mensaje que salió, completo y con su texto.
  assert.deepEqual(ella.map((x) => x.texto).sort(), cuerpos().sort());
  const de = (t) => yo.find((x) => x.texto === t || x.tocado === t);
  assert.equal(de("Ana").resultado, "encontrado"); assert.match(de("1").producto, /403L/);
  assert.equal(de("Sí, mostrame").resultado, "registro"); assert.match(de("Sí, mostrame").producto, /403L/);
  assert.equal(de("notebook").resultado, "no lo comparamos"); assert.equal(de("BAJA").resultado, "baja");
  assert.ok(de("(audio)")); assert.ok(de("mi tarjeta es [número]"));
});

test("si guardar la charla falla, igual contesta; borrar mis datos y los plazos la borran", async () => {
  env.GUARDAR_CHARLAS = "si";
  const db = env.DB, callado = console.error; console.error = () => {};
  env.DB = { ...db, prepare: (q) => { if (/INTO charlas/.test(q)) throw new Error("caída"); return db.prepare(q); } };
  assert.match((await mandar("heladera")).texto, /A nombre de quién/); console.error = callado; env.DB = db;
  const otro = "595971000055";
  await mandar("heladera", { de: otro }); await mandar("Ana"); assert.ok(charlas().some((x) => x.celular === YO));
  // En plena espera: el resultado que venía tampoco vuelve a dejar datos.
  await mandar("no se"); await mandar("1"); await mandar("si"); sqlite.prepare("UPDATE personas SET ultimo = 1 WHERE celular = ?").run(YO); env.PAUSA = "150";
  const a = mandar("lavarropas arno"); await new Promise((ok) => setTimeout(ok, 50));
  await mandar("borrar mis datos"); await a;
  assert.equal(charlas().filter((x) => x.celular === YO).length, 0); assert.ok(charlas().some((x) => x.celular === otro));
  sqlite.prepare("INSERT INTO charlas (id, celular, fecha, quien, texto) VALUES ('v', ?, ?, 'persona', 'vieja')").run(otro, Date.now() - 366 * 86400000);
  sqlite.exec("INSERT INTO charlas (id, celular, fecha, quien, texto) VALUES ('h', '595971999999', 9999999999999, 'persona', 'sin dueño')");
  const t = []; await olfita.scheduled({}, env, { waitUntil: (p) => t.push(p) }); await Promise.all(t);
  assert.ok(charlas().length && charlas().every((x) => !["v", "h"].includes(x.id)));
});

test("de qué red vino queda en la base y en la planilla", async () => {
  const politica = "Acepto la política de privacidad: chetekcompara.com/privacidad";
  for (const [t, o, resto] of [["Hola Olfita, vengo de Instagram", "instagram", "Hola Olfita"], ["Hola Olfita, vengo de una historia de Facebook", "facebook-historia", "Hola Olfita"],
    ["Hola Olfita, vengo de un grupo de Facebook. Busco heladera", "facebook-grupo", "Hola Olfita Busco heladera"], ["vengo de TikTok", "tiktok", ""], ["Hola Olfita, vengo de YouTube", "youtube", "Hola Olfita"],
    [`busco A17. ${politica}`, "pagina"], [`busco A17. ${politica}?ref=instagram`, "pagina-instagram"], ["vengo de lejos", undefined, "vengo de lejos"], ["Hola Olfita, vengo del anuncio de la lista de celulares.", "anuncio-lista", "Hola Olfita celulares."], ["Hola, vengo del anuncio", "anuncio", "Hola"]]) {
    const r = leerOrigen(t); assert.equal(r.origen, o, t); if (resto !== undefined) assert.equal(r.texto, resto);
  }
  const origen = (c) => sqlite.prepare("SELECT origen FROM personas WHERE celular = ?").get(c).origen;
  assert.match((await mandar("Hola Olfita, vengo de Instagram")).texto, /Soy Olfita[\s\S]*qué querés comprar/);
  await mandar("samsung a17 128gb"); await mandar("Ana"); await mandar("si");
  assert.equal(origen(YO), "instagram"); assert.equal(registros()[0].origen, "olfita-whatsapp-instagram");
  const de = "595971000061";
  await mandar(`Hola Olfita, busco Samsung A17 128GB. ${politica}?ref=tiktok`, { de }); await mandar("Beto", { de });
  assert.equal(registros()[1].origen, "olfita-whatsapp-pagina-tiktok"); assert.match(cuerpos().at(-1), /A17/);
  await mandar("Hola Olfita, vengo de Facebook", { de }); assert.equal(origen(de), "pagina-tiktok");
  await mandar("borrar mis datos", { de }); assert.equal(origen(de), null);
  await mandar("samsung a17 128gb", { de: "595971000062" }); assert.equal(origen("595971000062"), null);
});

test("el contacto queda aunque no acepte, marcado sin permiso, hasta que pida borrarlo", async () => {
  const cron = async () => { const t = []; await olfita.scheduled({}, env, { waitUntil: (p) => t.push(p) }); await Promise.all(t); };
  const fila = (c) => sqlite.prepare("SELECT nombre, registrada FROM personas WHERE celular = ?").get(c);
  const con = "595971000071", viejo = "595971000072", perfil = "595971000073";
  for (const de of [con, viejo]) { await mandar("samsung a17 128gb", { de, perfil: "Perfil" }); await mandar("Marta", { de, perfil: "Perfil" }); }
  await mandar("hola", { de: perfil, perfil: "Carla" });
  assert.deepEqual({ ...fila(con) }, { nombre: "Marta", registrada: null }); assert.equal(fila(perfil).nombre, "Carla");
  assert.equal(registros().length, 0);
  const real = Date.now, futuro = Date.UTC(2028, 0, 1);
  sqlite.prepare("UPDATE personas SET ultimo = ?").run(Date.UTC(2027, 0, 2)); sqlite.prepare("UPDATE personas SET ultimo = ? WHERE celular = ?").run(Date.UTC(2026, 11, 29, 12), viejo);
  Date.now = () => futuro; try { await cron(); } finally { Date.now = real; }
  assert.equal(fila(con).nombre, "Marta"); assert.equal(fila(perfil).nombre, "Carla"); assert.equal(fila(viejo), undefined);
  await mandar("borrar mis datos", { de: con }); assert.equal(fila(con).nombre, null);
  await mandar("borrar mis datos", { de: perfil }); await mandar("hola", { de: perfil, perfil: "Carla" }); // volvió a escribir
  const baja = "595971000074"; await mandar("BAJA", { de: baja }); await mandar("borrar mis datos", { de: baja });
  await cron(); assert.ok(fila(con));
  Date.now = () => real() + 26 * 3600000; try { await cron(); await cron(); } finally { Date.now = real; }
  assert.equal(fila(con), undefined); assert.equal(fila(perfil).nombre, "Carla");
  assert.equal(sqlite.prepare("SELECT baja FROM personas WHERE celular = ?").get(baja)?.baja, 1);
});

test("escribe bien las siglas y no da un número de pistas", async () => {
  await mandar("tele 55"); const r = await mandar("Ana");
  assert.match(r.texto, /Encontré muchas pistas/); assert.match(r.texto, /TV LG 55"/); assert.doesNotMatch(JSON.stringify(cuerpos().at(-1)), /\bLg\b/);
});

test("a la pregunta de tamaño o cuota se puede contestar con el número del renglón", async () => {
  await mandar("Hola Olfita, vengo del anuncio de la lista de celulares, busco celular"); await mandar("Ana"); const r = await mandar("1");
  assert.match(r.texto, /pistas/); assert.doesNotMatch(r.texto, /no encontré/);
  for (const [, n] of r.texto.matchAll(/× Gs\. ([\d.]+)/g)) assert.ok(+n.replaceAll(".", "") <= 100000, n);
  assert.equal(sqlite.prepare("SELECT origen FROM personas WHERE celular = ?").get(YO).origen, "anuncio-lista");
});

test("desde el anuncio de la lista también va el libreto, con los cinco o con el que eligió", async () => {
  const texto = "Hola Olfita, vengo del anuncio de la lista de celulares";
  assert.match((await mandar(texto)).texto, /Soy Olfita[\s\S]*A nombre de quién/);
  const r = await mandar("Rosa"); assert.match(cuerpos().at(-2), /\*Rosa\*.*olfatear/);
  assert.equal((r.texto.match(/^\d\. .+ · en \d+ tiendas · desde 18 × Gs\. [\d.]+$/gm) || []).length, 5); assert.match(r.texto, /crédito de la tienda/);
  assert.match((await tocar(/A07/)).texto, /A07[\s\S]*Te muestro dónde/); await tocar(/^Sí/);
  assert.equal(registros()[0].origen, "olfita-whatsapp-anuncio-lista"); assert.match(registros()[0].producto, /A07/);
  let k = 90;
  for (const [pedido, nombre] of [["Samsung A07 128GB"], ["Honor X5C 128GB"], ["Xiaomi Redmi 15C 128GB", "Xiaomi REDMI 15C 128GB"], ["Samsung A17 128GB"], ["Xiaomi Redmi 15C 256GB", "Xiaomi REDMI 15C 256GB"]]) {
    const de = `5959710000${k++}`, producto = `*${nombre || pedido}*`;
    const uno = await mandar(`${texto}. Me interesa el ${pedido}`, { de }); assert.match(uno.texto, /A nombre de quién/);
    const dos = await mandar("Rosa", { de }); assert.ok(dos.texto.includes(producto)); assert.match(dos.texto, /privacidad$/);
    await tocar(/^Sí/, { de }); assert.equal(`*${registros().at(-1).producto}*`, producto);
  }
});

test("lo del grupo se cuenta solo en la política: ningún mensaje lo dice, y la baja sigue valiendo para todo", async () => {
  await mandar("samsung a17 128gb"); await mandar("Ana"); await tocar(/^Sí/); await mandar("lo quiero");
  for (const t of ["tienen empresas relacionadas?", "quien esta detras de chetek", "borrar mis datos", "baja"]) await mandar(t);
  assert.match(cuerpos().at(-1), /^Listo: Chetek no te va a contactar más\. Gracias por avisarme/);
  assert.doesNotMatch(cuerpos().join("\n"), /grupo/i);
  // Estos no preguntan por la empresa.
  for (const t of ["heladera para mi empresa", "celular samsung", "una tele que otras no tienen"]) assert.doesNotMatch((await mandar(t, { de: "595971000077" })).texto, /relación con otras empresas/, t);
});

test("charla sin perder el hilo ni salir a buscar cualquier cosa", async () => {
  await mandar("Hola Olfita, vengo de Instagram");
  assert.doesNotMatch(cuerpos().join(" "), /grupo/);
  assert.match((await mandar("hola como estas?")).texto, /Qué producto investigamos/); assert.match((await mandar("👍")).texto, /Qué producto/);
  await mandar("samsung a17 128gb");
  for (const t of ["jajaja", "como estas", "😂"]) assert.match((await mandar(t)).texto, /A nombre de quién/, t);
  await mandar("Ana"); assert.match((await mandar("jaja")).texto, /Te muestro las tiendas/);
  await tocar(/^Sí/); assert.equal(registros().length, 1);
});

test("la espera está en todas las entradas, para quien es nuevo y para quien ya se registró", async () => {
  const politica = "Acepto la política de privacidad: chetekcompara.com/privacidad", lugares = ["Instagram", "una historia de Instagram", "Facebook", "una historia de Facebook", "un grupo de Facebook", "TikTok", "YouTube"];
  const entradas = [[`Hola Olfita, busco Samsung A17 128GB. ${politica}?ref=instagram`], ["Hola Olfita, vengo del anuncio de la lista de celulares"], ["Hola Olfita, vengo del anuncio de la lista de celulares. Me interesa el Samsung A07 128GB"], ["samsung a17 128gb"], ...lugares.map((l) => [`Hola Olfita, vengo de ${l}`, "samsung a17 128gb"])];
  let k = 10;
  for (const mensajes of entradas) {
    const de = `5959710005${k++}`;
    const conEspera = async (textos) => {
      env.PAUSA = "0"; for (const t of textos.slice(0, -1)) await mandar(t, { de });
      env.PAUSA = "60"; const antes = enviados.length, t0 = performance.now(); await mandar(textos.at(-1), { de });
      assert.ok(performance.now() - t0 >= 59, `sin espera: ${textos.at(-1)}`); assert.match(cuerpos()[antes], /olfatear/, textos.at(-1)); assert.ok(enviados.length >= antes + 2);
    };
    await conEspera([...mensajes, "Ana"]);
    sqlite.prepare("UPDATE personas SET registrada = 1, nombre = 'Ana', estado = NULL WHERE celular = ?").run(de);
    await conEspera(mensajes);
  }
});

test("Electroban prendido: quien lo pide o lo elige va a ventas en una línea; apagado, nada cambia", async () => {
  const link = (r) => r.i?.type === "cta_url" ? decodeURIComponent(r.i.action.parameters.url) : "";
  const wa = (c) => `https://wa.me/595975500382?text=Hola, vengo de Chetek. Me interesa ${PRODUCTOS[c]} (${c})`;
  try {
    // Apagado: el libreto de siempre y el enlace de la tienda.
    assert.match((await mandar("tele 43 lfs43 electroban", { de: "595971000900" })).texto, /A nombre de quién/);
    env.ELECTROBAN_WSP = "595975500382";
    // Lo pide sin haberse registrado: directo, sin caso, sin permiso y sin mandar nada a la planilla.
    let r = await mandar("tienen la tele hd play lfs43 de electroban?", { de: "595971000901" });
    assert.match(r.texto, /Te paso con ventas de Electroban/); assert.doesNotMatch(r.texto, /privacidad|grupo|WorkIN|vendedor/i); assert.equal(link(r), wa("EB-23193")); assert.equal(planilla.length, 0);
    // Varios: elige con el botón, con el número o diciendo la marca.
    for (const elegir of [(o) => tocar(/005/, o), (o) => mandar("2", o), (o) => mandar("502 litros", o)]) {
      const o = { de: `5959710009${10 + n % 80}` };
      assert.match((await mandar("heladeras hd inverter electroban", o)).texto, /¿Cuál te interesa\?[\s\S]*1\. Heladera Hd Hgkd-001/);
      assert.match(link(await elegir(o)), /Heladera Hd Hgkd-00[35] .*\(EB-(21798|21800)\)$/);
    }
    assert.equal(link(await mandar("electroban tiene aire de 18000?", { de: "595971000993" })), wa("EB-20927")); assert.equal(link(await mandar("aire 18.000 electroban", { de: "595971000993" })), wa("EB-20927"));
    assert.doesNotMatch((await mandar("tele 50 electroban", { de: "595971000991" })).texto, /Soporte/);
    // Lo que no tiene se compara como siempre, y no se toma por el nombre de la persona.
    await mandar("samsung a17 128gb", { de: "595971000992" }); assert.match((await mandar("heladera samsung electroban", { de: "595971000992" })).texto, /Cambio el caso/);
    // Un agotado del catálogo no está en la lista: no se ofrece.
    assert.doesNotMatch((await mandar("heladera hgkd-002 electroban", { de: "595971000994" })).texto, /Te paso/);
    // Solo el nombre de la tienda, y después el producto.
    const o = { de: "595971000995" };
    assert.match((await mandar("quiero comprar en electroban", o)).texto, /Qué producto de Electroban/); assert.equal(link(await mandar("tele lfs43", o)), wa("EB-23193"));
    // Si después habla de otra cosa, vuelve el libreto.
    await mandar("electroban", o); assert.match((await mandar("lavarropas samsung", o)).texto, /A nombre de quién/);
    // Ya registrada: en la lista de todas las tiendas, la que toca. Las demás no cambian ni de lugar ni de enlace.
    await mandar("Xiaomi redmi 15c 256gb"); await mandar("Ana"); await tocar(/^Sí/);
    r = await mandar("todas"); assert.match(r.texto, /Electroban/); assert.ok(r.texto.indexOf("Bristol") < r.texto.indexOf("Electroban"));
    r = await tocar(/Electroban/); assert.match(r.texto, /Te paso con ventas de Electroban/); assert.equal(link(r), wa("EB-23984"));
    await mandar("todas"); r = await tocar(/Bristol/); assert.match(link(r), /bristol\.com\.py/); assert.doesNotMatch(r.texto, /Te paso/);
    assert.equal(link(await mandar("electroban")), wa("EB-23984"));
    // Agotado: no se deriva, ni desde la lista de tiendas ni si lo pide.
    const fila = sqlite.prepare("SELECT id, enlaces FROM productos WHERE enlaces LIKE '%/producto/20693/%'").get();
    const agotar = JSON.stringify(JSON.parse(fila.enlaces).map((x) => (x[0] === "Electroban" ? [x[0], "Sin stock", x[2]] : x)));
    sqlite.prepare("UPDATE productos SET enlaces = ? WHERE id = ?").run(agotar, fila.id);
    assert.match(link(await mandar("electroban")), /electroban\.com\.py/);
    r = await mandar("redmi 15c electroban"); assert.match(r.texto, /agotado en Electroban/); assert.equal(link(r), "");
    sqlite.prepare("UPDATE productos SET enlaces = ? WHERE id = ?").run(fila.enlaces, fila.id);
    // Un producto de esa tienda que ventas no atiende sigue con el enlace de la tienda.
    const eb = ENLACES[20693]; delete ENLACES[20693];
    try { assert.match(link(await mandar("electroban")), /electroban\.com\.py\/producto\/20693/); } finally { ENLACES[20693] = eb; }
    assert.match((await mandar("baja")).texto, /no te va a contactar/);
  } finally { delete env.ELECTROBAN_WSP; }
});

test("una palabra larguísima no corta la charla", async () => {
  assert.ok((await mandar("busco " + "a1b2".repeat(30))).texto); assert.ok((await mandar("heladera " + "x".repeat(200) + " electroban")).texto);
});
