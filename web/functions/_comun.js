// Lo que comparten las funciones de la lista cerrada (plan 12) y herramientas/armar_indice.mjs. No atiende ninguna dirección.
//
// Cómo queda cerrada la lista:
// - La página baja reporte/indice.json: lo que se ve sin registro. Nunca qué tienda tiene qué precio.
// - Las ofertas NO están en ningún archivo de la página: van a una base de Cloudflare (D1, enlace LISTA), repartidas en
//   cajones. Las sube herramientas/armar_indice.mjs desde GitHub, antes de publicar el índice (api/cargar.js).
// - /api/producto entrega las de UN producto, a quien trae un pase (lo da /api/pase al registrarse).
// - Topes por pase y por dirección, en la misma base.
//
// En Cloudflare tiene que estar: la base enlazada como LISTA y la clave CLAVE_LISTA (secreta). Sin ellas no se entrega nada.
// Se probó guardar las ofertas como archivos escondidos de la página y se descartó (31/12/2026): con dos barras en la
// dirección (/privado//b001.json) se podían bajar igual.

export const CAJONES = 1024;
export const COLUMNAS = ["grupo", "categoria", "producto", "tienda", "titulo_tienda", "contado", "precio_lista", "plan_cuota_mas_baja",
  "total_financiado", "recargo_pct", "planes", "url", "tipo_cuotas", "bancos_cuotas", "imagen", "en_stock", "aviso"];

// En qué cajón va cada producto (FNV-1a de su id).
export function cajon(id) {
  let h = 0x811c9dc5;
  for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  return "b" + String((h >>> 0) % CAJONES).padStart(4, "0");
}

// Solo la página de verdad (y la computadora de quien prueba). Las copias *.pages.dev de cada publicación no contestan,
// salvo la que se nombre en SITIO_EXTRA para una prueba.
const SITIOS = ["chetekcompara.com", "www.chetekcompara.com", "localhost", "127.0.0.1"];
export const sitioPermitido = (url, env) => SITIOS.includes(url.hostname) || (!!env.SITIO_EXTRA && env.SITIO_EXTRA.split(",").includes(url.hostname));

export const contestar = (estado, cuerpo = {}) => new Response(JSON.stringify(cuerpo), {
  status: estado, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex" },
});

// ---- El pase ----
// "p1.<número al azar>.<día en que se dio>.<firma>". No lleva nombre ni celular: solo sirve para contar cuántos productos
// abre cada registro por día. Vale 400 días; la página pide otro sola.
const letras = new TextEncoder(), DIAS_PASE = 400;
const b64 = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
async function firmar(clave, texto) {
  const k = await crypto.subtle.importKey("raw", letras.encode(clave), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64(await crypto.subtle.sign("HMAC", k, letras.encode(texto)));
}
const dia = (ahora) => Math.floor(ahora / 864e5);
export async function darPase(clave, ahora = Date.now()) {
  const cuerpo = `p1.${b64(crypto.getRandomValues(new Uint8Array(12)))}.${dia(ahora)}`;
  return `${cuerpo}.${(await firmar(clave, cuerpo)).slice(0, 32)}`;
}
// Devuelve el número del pase, o "" si no es nuestro o venció.
export async function leerPase(clave, pase, ahora = Date.now()) {
  const m = /^(p1\.([A-Za-z0-9_-]{16})\.(\d{1,6}))\.([A-Za-z0-9_-]{32})$/.exec(pase || "");
  if (!m || !clave) return "";
  const edad = dia(ahora) - +m[3];
  if (edad < -1 || edad > DIAS_PASE) return "";
  return (await firmar(clave, m[1])).slice(0, 32) === m[4] ? m[2] : "";
}

// ---- Topes ----
// La dirección no se guarda: se guarda una huella que cambia cada día y no se puede deshacer sin la clave.
export const hoy = (ahora = Date.now()) => new Date(ahora).toISOString().slice(0, 10);
export async function huellaDireccion(env, req, ahora = Date.now()) {
  const ip = req.headers.get("cf-connecting-ip") || "";
  return ip ? (await firmar(env.CLAVE_LISTA, `${hoy(ahora)}|${ip}`)).slice(0, 22) : "";
}
export const tope = (env, nombre, porDefecto) => { const n = parseInt(env[nombre], 10); return n > 0 ? n : porDefecto; };
// "contar" (de fábrica): se anota y no se corta a nadie. "cortar": al pasar el tope, se contesta 429.
export const corta = (env) => env.MODO_TOPES === "cortar";
export const ESQUEMA = [
  // Las ofertas: un renglón por cajón y por versión de los precios. Quedan las 3 últimas versiones.
  "CREATE TABLE IF NOT EXISTS cajones (v TEXT NOT NULL, c TEXT NOT NULL, datos TEXT NOT NULL, PRIMARY KEY (v, c)) WITHOUT ROWID",
  "CREATE TABLE IF NOT EXISTS versiones (v TEXT PRIMARY KEY, fecha INTEGER NOT NULL, lista INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID",
  "CREATE TABLE IF NOT EXISTS vistos (dia TEXT NOT NULL, pase TEXT NOT NULL, producto TEXT NOT NULL, PRIMARY KEY (dia, pase, producto)) WITHOUT ROWID",
  "CREATE TABLE IF NOT EXISTS usos (dia TEXT NOT NULL, clave TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (dia, clave)) WITHOUT ROWID",
];
// Suma 1 al contador del día y devuelve cómo quedó. Si la base falla, devuelve 0: nunca se corta por un error nuestro.
export async function sumar(env, clave, ahora = Date.now()) {
  if (!env.LISTA || !clave) return 0;
  try {
    const f = await env.LISTA.prepare("INSERT INTO usos (dia, clave, n) VALUES (?, ?, 1) ON CONFLICT (dia, clave) DO UPDATE SET n = n + 1 RETURNING n").bind(hoy(ahora), clave).first();
    return f ? f.n : 0;
  } catch { return 0; }
}
// Productos distintos que abrió ese pase hoy, contando este. Devuelve { n, ya } (ya: este producto ya lo había abierto hoy).
export async function vistosHoy(env, pase, producto, ahora = Date.now()) {
  if (!env.LISTA) return { n: 0, ya: true };
  try {
    const f = await env.LISTA.prepare("SELECT COUNT(*) AS n, COALESCE(SUM(producto = ?), 0) AS ya FROM vistos WHERE dia = ? AND pase = ?").bind(producto, hoy(ahora), pase).first();
    return { n: f.n + (f.ya ? 0 : 1), ya: !!f.ya };
  } catch { return { n: 0, ya: true }; }
}
export async function anotarVisto(env, pase, producto, ahora = Date.now()) {
  if (!env.LISTA) return;
  try {
    await env.LISTA.prepare("INSERT OR IGNORE INTO vistos (dia, pase, producto) VALUES (?, ?, ?)").bind(hoy(ahora), pase, producto).run();
    // Cada tanto se borra lo de hace más de una semana: no queda historial de quién abrió qué.
    if (Math.random() < 0.02) {
      const corte = hoy(ahora - 7 * 864e5);
      await env.LISTA.batch([env.LISTA.prepare("DELETE FROM vistos WHERE dia < ?").bind(corte), env.LISTA.prepare("DELETE FROM usos WHERE dia < ?").bind(corte)]);
    }
  } catch {}
}
