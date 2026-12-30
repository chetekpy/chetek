// Recibe los precios nuevos desde GitHub (precios-olfita.yml) después de cada recolección.
// No hay clave que guardar: GitHub firma cada pedido y acá se comprueba que venga de ese programa, en este repositorio.
const EMISOR = "https://token.actions.githubusercontent.com";
const REPO = "chetekpy/chetek";
const FLUJO = `${REPO}/.github/workflows/precios-olfita.yml@`;

const bytes = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const leer = (s) => JSON.parse(new TextDecoder().decode(bytes(s)));

export async function vieneDeGitHub(env, autorizacion, ahora = Date.now()) {
  try {
    const [cab, datos, firma] = /^Bearer (\S+)$/.exec(autorizacion || "")[1].split(".");
    const { kid, alg } = leer(cab), d = leer(datos), rama = env.PRECIOS_RAMA || "refs/heads/main";
    if (alg !== "RS256" || d.iss !== EMISOR || d.aud !== "olfita" || d.repository !== REPO || d.ref !== rama || d.workflow_ref !== FLUJO + rama) return false;
    if (!(d.exp * 1000 > ahora) || d.nbf * 1000 > ahora + 60000) return false;
    const { keys } = await (await fetch(`${EMISOR}/.well-known/jwks`)).json();
    const clave = await crypto.subtle.importKey("jwk", keys.find((k) => k.kid === kid), { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    return await crypto.subtle.verify("RSASSA-PKCS1-v1_5", clave, bytes(firma), new TextEncoder().encode(`${cab}.${datos}`));
  } catch { return false; }
}

export const COLUMNAS = "id TEXT PRIMARY KEY, nombre TEXT, categoria TEXT, tiendas INTEGER, contado INTEGER, cuota INTEGER, gancho TEXT, resumen TEXT, detalle TEXT, enlaces TEXT, medida REAL, pal_nombre TEXT, pal_texto TEXT";
// La clave empieza con la categoría ("celulares|g123"): así buscar en una lee solo esa parte de la tabla sin un índice aparte,
// que duplicaba lo escrito. El plan gratis da 5 millones de lecturas y 100.000 escrituras por día.
export const clave = (categoria, id) => `${categoria}|${id}`;
export const EN_CATEGORIA = "id >= ? AND id < ?";
export const limites = (categoria) => [`${categoria}|`, `${categoria}}`]; // "}" es la letra que sigue a "|"
// Cada carga escribe unas 21.000 filas. El resto queda para las charlas.
const CARGAS_POR_DIA = 3;

// inicio: tabla vacía. lote: filas en JSON, las reparte la base. fin: se cambia todo junto, solo si llegó completo.
export async function cargarPrecios(env, req, url) {
  if (!(await vieneDeGitHub(env, req.headers.get("authorization")))) return new Response("No", { status: 401 });
  const db = env.DB, paso = url.searchParams.get("paso");
  if (paso === "inicio") {
    // El día de Cloudflare empieza a las 21:00 de Paraguay. "igual": estos precios ya están cargados.
    const huella = url.searchParams.get("huella") || "", dia = new Date().toISOString().slice(0, 10);
    const u = await db.prepare("SELECT dia, veces, huella FROM cargas WHERE id = 1").first();
    if (huella && u?.huella === huella) return new Response("igual");
    const veces = u?.dia === dia ? u.veces : 0;
    if (veces >= CARGAS_POR_DIA) return new Response(`Ya hubo ${veces} cargas hoy. Se puede de nuevo desde las 21:00 de Paraguay.`, { status: 429 });
    await db.batch([db.prepare("INSERT OR REPLACE INTO cargas (id, dia, veces, huella) VALUES (1, ?, ?, NULL)").bind(dia, veces + 1), db.prepare("DROP TABLE IF EXISTS productos_nuevos"), db.prepare(`CREATE TABLE productos_nuevos (${COLUMNAS}) WITHOUT ROWID`)]);
  } else if (paso === "lote") {
    const campos = Array.from({ length: COLUMNAS.split(",").length }, (_, i) => `json_extract(value, '$[${i}]')`).join(", ");
    await db.prepare(`INSERT OR REPLACE INTO productos_nuevos SELECT ${campos} FROM json_each(?)`).bind(await req.text()).run();
  } else if (paso === "fin") {
    const esperadas = +url.searchParams.get("filas");
    const n = await db.prepare("SELECT (SELECT COUNT(*) FROM productos_nuevos) AS nuevas, (SELECT COUNT(*) FROM productos) AS viejas").first();
    // Una carga a medias o que perdió más de un tercio de los productos no reemplaza a la anterior.
    if (n.nuevas !== esperadas || n.nuevas < n.viejas * 0.66) return new Response(`No se cambió: llegaron ${n.nuevas} de ${esperadas}, había ${n.viejas}`, { status: 409 });
    await db.batch([db.prepare("DROP TABLE productos"), db.prepare("ALTER TABLE productos_nuevos RENAME TO productos"),
      db.prepare("UPDATE cargas SET huella = ? WHERE id = 1").bind(url.searchParams.get("huella"))]);
    return new Response(`${n.nuevas} productos`);
  } else return new Response("No", { status: 400 });
  return new Response("ok");
}
