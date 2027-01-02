// Chetek entero en esta máquina, para probar el registro con datos inventados: la página, el programa de Olfita y una planilla de
// mentira. Nada sale a internet. Uso: node olfita/pruebas/local.mjs [puerto]. Necesita datos-prueba/ (ver LEEME.md).
// POST /_escribir {de, texto}: lo que escribiría la persona por WhatsApp; devuelve lo que contesta Olfita. GET /_planilla: lo anotado.
import { createServer } from "node:http";
import { createHmac } from "node:crypto";
import { readFileSync, existsSync, statSync } from "node:fs";
import { extname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { leerWeb, armarSQL } from "../armar_indice.mjs";
import olfita from "../src/index.js";
import { onRequestPost } from "../../web/functions/sesion.js";

const RAIZ = new URL("../..", import.meta.url).pathname, puerto = +process.argv[2] || 8788, SITIO = `http://localhost:${puerto}`;
const q = new DatabaseSync(":memory:");
q.exec(readFileSync(join(RAIZ, "olfita/esquema.sql"), "utf8")); q.exec(armarSQL(await leerWeb(join(RAIZ, "datos-prueba"))));
const prepare = (sql) => { const con = (v) => ({ bind: (...x) => con(x), all: async () => ({ results: q.prepare(sql).all(...v) }), first: async () => q.prepare(sql).get(...v) ?? null, run: async () => { q.prepare(sql).run(...v); } }); return con([]); };
const env = { DB: { prepare, batch: async (l) => { const r = []; for (const s of l) r.push(await s.all()); return r; } }, SITIO, META_APP_SECRET: "s", META_TOKEN: "x", META_NUMERO_ID: "1", META_VERSION: "v0", REGISTRO_URL: "https://planilla.test/",
  POLITICA: "v17", CLAVE_REGISTRO: "prueba", SOLO_REGISTRO: "si", TOPE_MES: "1000", TOPE_BOTON: "900", TOPE_PERSONA: "20", PAUSA: "0" };
const enviados = [], planilla = []; let n = 0;
globalThis.fetch = async (url, op) => {
  if (String(url).startsWith("https://graph.facebook.com/")) { const c = JSON.parse(op.body); if (!c.status) enviados.push(c); return new Response("{}"); }
  planilla.push(Object.fromEntries(op.body)); return new Response('{"estado":"ok"}');
};
const pedir = async (req) => { const t = [], r = await olfita.fetch(req, env, { waitUntil: (p) => t.push(p) }); await Promise.all(t); return r; };
const TIPO = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json", ".csv": "text/plain; charset=utf-8", ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".woff2": "font/woff2" };

createServer(async (req, res) => {
  const u = new URL(req.url, SITIO), partes = [];
  for await (const x of req) partes.push(x);
  const body = Buffer.concat(partes), op = { method: req.method, headers: { Origin: req.headers.origin || "" }, ...(body.length ? { body } : {}) };
  const dar = async (r) => { res.writeHead(r.status, Object.fromEntries(r.headers)); res.end(Buffer.from(await r.arrayBuffer())); };
  if (u.pathname.startsWith("/_olfita/")) return dar(await pedir(new Request(SITIO + u.pathname.slice(8), op)));
  if (u.pathname === "/sesion") return dar(await onRequestPost({ request: new Request(u, op) }));
  if (u.pathname === "/_planilla") return req.method === "POST" ? (planilla.push(Object.fromEntries(new URLSearchParams(body.toString()))), res.writeHead(200, { "Content-Type": "application/json" }).end('{"estado":"ok"}')) : res.end(JSON.stringify(planilla));
  if (u.pathname === "/_escribir") {
    const { de, texto } = JSON.parse(body), antes = enviados.length;
    const cuerpo = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "1" }, messages: [{ from: de, id: `m${++n}`, type: "text", text: { body: texto } }], contacts: [{ profile: { name: "Prueba" } }] } }] }] });
    await pedir(new Request(SITIO + "/whatsapp", { method: "POST", body: cuerpo, headers: { "x-hub-signature-256": "sha256=" + createHmac("sha256", "s").update(cuerpo).digest("hex") } }));
    return res.end(JSON.stringify(enviados.slice(antes)));
  }
  if (u.pathname === "/config.js") return res.writeHead(200, { "Content-Type": "text/javascript" }).end(readFileSync(join(RAIZ, "web/config.js"), "utf8") + `;Object.assign(CHETEK, { OLFITA_URL: "${SITIO}/_olfita", REGISTRO_URL: "${SITIO}/_planilla", SITIO_URL: "${SITIO}", GOOGLE_CLIENT_ID: "" });`);
  let f = u.pathname.startsWith("/reporte/") ? join(RAIZ, "datos-prueba", u.pathname.slice(9)) : join(RAIZ, "web", u.pathname === "/" ? "index.html" : u.pathname);
  if (existsSync(f) && statSync(f).isDirectory()) f = join(f, "index.html");
  if (!existsSync(f)) return res.writeHead(404).end();
  res.writeHead(200, { "Content-Type": TIPO[extname(f)] || "text/plain" }).end(readFileSync(f));
}).listen(puerto, () => console.log("Listo:", SITIO));
