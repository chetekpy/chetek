// Arma lo que la página lee desde que la lista de precios está cerrada (plan 12):
//   reporte/indice.json y reporte/indice-unicas.json: lo que se ve sin registro. Nunca qué tienda tiene qué precio.
//   Las ofertas, repartidas en cajones, se suben a la base de Cloudflare: solo las entrega web/functions/api/producto.js,
//   de a un producto. No quedan en ningún archivo de la página.
// Usa el mismo código que la página (web/datos.js): lo que va en el índice lo decide resumir() de ese archivo.
//
//   node herramientas/armar_indice.mjs CARPETA_DATOS [--subir https://chetekcompara.com]
//   (la carpeta es la rama datos, con reporte/comparacion.csv, exclusivas.csv e info.json)
// Con --subir, primero suben las ofertas y recién después se escribe el índice: si la subida falla, la página sigue con
// el índice anterior, que todavía tiene sus ofertas en la base.
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import { CAJONES, COLUMNAS, cajon } from "../web/functions/_comun.js";

export async function armar(carpeta) {
  const leer = (n) => readFileSync(join(carpeta, "reporte", n), "utf8");
  const textos = { "comparacion.csv": leer("comparacion.csv"), "exclusivas.csv": leer("exclusivas.csv"), "info.json": leer("info.json") };
  const window = {};
  const fetch = async (ruta) => {
    const txt = textos[ruta.split("/").pop()];
    return { ok: true, headers: { get: () => (ruta.endsWith("json") ? "application/json" : "text/csv") }, text: async () => txt, json: async () => JSON.parse(txt) };
  };
  vm.runInNewContext(readFileSync(new URL("../web/datos.js", import.meta.url), "utf8"), { window, fetch, performance, MessageChannel, setTimeout });
  const D = window.ChetekDatos, { prods, unicas, fecha, atrasadas } = await D.cargarListas(), solas = await unicas;
  if (prods.length < 500 || !solas.length || !fecha) throw new Error(`Datos incompletos: ${prods.length} comparables, ${solas.length} de una tienda, fecha ${fecha}`);
  // La versión cambia con los precios y también con el código que arma el índice y los cajones.
  const codigo = ["../web/datos.js", "../web/functions/_comun.js", import.meta.url].map((f) => readFileSync(new URL(f, import.meta.url), "utf8"));
  const v = createHash("sha256").update([...Object.values(textos), ...codigo].join("\0")).digest("hex").slice(0, 12);

  // El índice va ordenado por contado (así el buscador ordena igual que antes sin que el contado viaje).
  const porPrecio = (l) => [...l].sort((a, b) => (a.mejorContado.contado ?? Infinity) - (b.mejorContado.contado ?? Infinity));
  const indice = { v, fecha, atrasadas, portada: D.portada(prods).map((p) => p.id), prods: porPrecio(prods).map(D.resumir) };
  const indiceUnicas = { v, prods: porPrecio(solas).map(D.resumir) };

  // Las ofertas tal cual vienen en la lista, por producto.
  const cajones = new Map(), ids = new Set();
  const guardar = async (texto, unica, lista) => {
    const anuncio = new Map(lista.map((p) => [p.id, p.cuotaGancho && !unica ? p.cuotaGancho.oferta.tiendaNombre : ""]));
    for (const r of await D.leerCSV(texto)) {
      const id = (unica ? "u" : "") + r.grupo, c = cajon(id);
      if (!anuncio.has(id)) throw new Error(`La fila de ${id} no tiene producto`);
      if (!cajones.has(c)) cajones.set(c, {});
      const p = (cajones.get(c)[id] ||= { f: [], ...(anuncio.get(id) ? { a: anuncio.get(id) } : {}) });
      p.f.push(COLUMNAS.map((k) => r[k] ?? ""));
      ids.add(id);
    }
  };
  await guardar(textos["comparacion.csv"], false, prods);
  await guardar(textos["exclusivas.csv"], true, solas);
  if (ids.size !== prods.length + solas.length) throw new Error(`Productos: ${prods.length + solas.length} en el índice y ${ids.size} con ofertas`);
  return { v, indice, indiceUnicas, cajones };
}

// Quién firma la subida: GitHub (dentro de un flujo con permiso id-token) o, en una prueba local, CARGA_LOCAL.
async function firma() {
  if (process.env.CARGA_LOCAL) return process.env.CARGA_LOCAL;
  const { ACTIONS_ID_TOKEN_REQUEST_URL: url, ACTIONS_ID_TOKEN_REQUEST_TOKEN: llave } = process.env;
  if (!url) throw new Error("Subir las ofertas solo se puede desde GitHub");
  const r = await fetch(`${url}&audience=chetek-lista`, { headers: { authorization: `Bearer ${llave}` } });
  if (!r.ok) throw new Error(`GitHub no dio la firma (${r.status})`);
  return (await r.json()).value;
}

export async function subir(sitio, v, cajones, traer = fetch) {
  const authorization = `Bearer ${await firma()}`;
  const pedir = async (consulta, cuerpo) => {
    for (let intento = 1; ; intento++) {
      const r = await traer(`${sitio}/api/cargar?v=${v}&${consulta}`, { method: "POST", headers: { authorization, "content-type": "application/json" }, body: cuerpo }).catch((e) => ({ ok: false, status: e.message, json: async () => ({}) }));
      if (r.ok) return r.json();
      if (intento === 4 || r.status === 401 || r.status === 409) throw new Error(`La subida falló en ${consulta.split("&")[0]} (${r.status})`);
      await new Promise((s) => setTimeout(s, intento * 5000));
    }
  };
  if ((await pedir("paso=inicio")).estado === "igual") return "ya estaban";
  // Todos los cajones, también los vacíos: uno que falte se tomaría por una falla. En lotes de menos de 500 KB.
  let lote = [], peso = 0;
  const mandar = async () => { if (lote.length) await pedir("paso=lote", JSON.stringify(lote)); lote = []; peso = 0; };
  for (let i = 0; i < CAJONES; i++) {
    const c = "b" + String(i).padStart(4, "0"), datos = JSON.stringify(cajones.get(c) || {});
    if (peso + datos.length > 500000) await mandar();
    lote.push([c, datos]); peso += datos.length;
  }
  await mandar();
  await pedir(`paso=fin&cajones=${CAJONES}`);
  return "subidas";
}

export async function escribir(carpeta, sitio) {
  const { v, indice, indiceUnicas, cajones } = await armar(carpeta);
  const ofertas = sitio ? await subir(sitio, v, cajones) : "sin subir";
  writeFileSync(join(carpeta, "reporte", "indice.json"), JSON.stringify(indice));
  writeFileSync(join(carpeta, "reporte", "indice-unicas.json"), JSON.stringify(indiceUnicas));
  return `${indice.prods.length} comparables y ${indiceUnicas.prods.length} de una tienda, versión ${v}, ofertas ${ofertas}`;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const i = process.argv.indexOf("--subir");
  console.log(await escribir(process.argv[2], i > 0 ? process.argv[i + 1] : ""));
}
