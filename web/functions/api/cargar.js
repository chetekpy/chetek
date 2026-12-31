// POST /api/cargar: recibe las ofertas nuevas desde GitHub, después de cada recolección y antes de publicar el índice
// (herramientas/armar_indice.mjs --subir). No hay clave que guardar: GitHub firma cada pedido y acá se comprueba que venga
// de nuestros programas, en este repositorio y en main. Es el mismo método que usa Olfita (olfita/src/precios.js).
//   ?paso=inicio&v=<versión>           "igual" si esa versión ya está completa
//   ?paso=lote&v=<versión>             cuerpo: [[cajón, datos], ...] en JSON
//   ?paso=fin&v=<versión>&cajones=<n>  la da por buena solo si llegaron todos; borra las versiones viejas
import { ESQUEMA, contestar, sitioPermitido } from "../_comun.js";

const EMISOR = "https://token.actions.githubusercontent.com", REPO = "chetekpy/chetek", RAMA = "refs/heads/main";
const FLUJOS = ["recoleccion-semanal.yml", "publicar-web.yml"].map((f) => `${REPO}/.github/workflows/${f}@${RAMA}`);
const VERSIONES = 3; // las que quedan: quien tiene la página abierta con el índice anterior sigue viendo sus tiendas

const bytes = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const leer = (s) => JSON.parse(new TextDecoder().decode(bytes(s)));

export async function vieneDeGitHub(autorizacion, ahora = Date.now(), traer = fetch) {
  try {
    const [cab, datos, firma] = /^Bearer (\S+)$/.exec(autorizacion || "")[1].split(".");
    const { kid, alg } = leer(cab), d = leer(datos);
    if (alg !== "RS256" || d.iss !== EMISOR || d.aud !== "chetek-lista" || d.repository !== REPO || d.ref !== RAMA || !FLUJOS.includes(d.workflow_ref)) return false;
    if (!(d.exp * 1000 > ahora) || d.nbf * 1000 > ahora + 60000) return false;
    const { keys } = await (await traer(`${EMISOR}/.well-known/jwks`)).json();
    const clave = await crypto.subtle.importKey("jwk", keys.find((k) => k.kid === kid), { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    return await crypto.subtle.verify("RSASSA-PKCS1-v1_5", clave, bytes(firma), new TextEncoder().encode(`${cab}.${datos}`));
  } catch { return false; }
}

export async function onRequestPost({ request, env }) {
  const url = new URL(request.url), paso = url.searchParams.get("paso"), v = url.searchParams.get("v") || "";
  if (!sitioPermitido(url, env)) return contestar(404);
  if (!env.CLAVE_LISTA || !env.LISTA) return contestar(503, { error: "sin armar" });
  // CARGA_LOCAL existe solo en la computadora de quien prueba (wrangler pages dev): en Cloudflare no se pone.
  const local = !!env.CARGA_LOCAL && ["localhost", "127.0.0.1"].includes(url.hostname) && request.headers.get("authorization") === `Bearer ${env.CARGA_LOCAL}`;
  if (!local && !(await vieneDeGitHub(request.headers.get("authorization")))) return contestar(401, { error: "firma" });
  if (!/^[0-9a-f]{12}$/.test(v)) return contestar(400, { error: "version" });
  const db = env.LISTA;
  if (paso === "inicio") {
    await db.batch(ESQUEMA.map((s) => db.prepare(s)));
    if (await db.prepare("SELECT 1 FROM versiones WHERE v = ? AND lista = 1").bind(v).first()) return contestar(200, { estado: "igual" });
    await db.batch([db.prepare("DELETE FROM cajones WHERE v = ?").bind(v), db.prepare("INSERT OR REPLACE INTO versiones (v, fecha, lista) VALUES (?, ?, 0)").bind(v, Date.now())]);
    return contestar(200, { estado: "ok" });
  }
  if (paso === "lote") {
    await db.prepare("INSERT OR REPLACE INTO cajones (v, c, datos) SELECT ?, json_extract(value, '$[0]'), json_extract(value, '$[1]') FROM json_each(?)").bind(v, await request.text()).run();
    return contestar(200, { estado: "ok" });
  }
  if (paso === "fin") {
    const esperados = +url.searchParams.get("cajones"), { n } = await db.prepare("SELECT COUNT(*) AS n FROM cajones WHERE v = ?").bind(v).first();
    if (!esperados || n !== esperados) return contestar(409, { error: `llegaron ${n} de ${esperados}` }); // a medias: no se da por buena
    await db.prepare("UPDATE versiones SET lista = 1, fecha = ? WHERE v = ?").bind(Date.now(), v).run();
    const viejas = (await db.prepare("SELECT v FROM versiones ORDER BY lista DESC, fecha DESC LIMIT -1 OFFSET ?").bind(VERSIONES).all()).results.map((f) => f.v);
    for (const x of viejas) await db.batch([db.prepare("DELETE FROM cajones WHERE v = ?").bind(x), db.prepare("DELETE FROM versiones WHERE v = ?").bind(x)]);
    return contestar(200, { estado: "ok", cajones: n });
  }
  return contestar(400, { error: "paso" });
}
