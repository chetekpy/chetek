// GET /api/producto?id=<id>&v=<versión de los precios>: las ofertas de UN producto, para quien trae su pase (cabecera x-pase).
// Con &anuncio=1 y sin pase: solo el nombre de la tienda de la cuota más baja, que es lo que ve sin registrarse quien
// llega de un anuncio (12/12/2026).
import { COLUMNAS, anotarVisto, cajon, contestar, corta, huellaDireccion, leerPase, sitioPermitido, sumar, tope, vistosHoy } from "../_comun.js";

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url), id = url.searchParams.get("id") || "", anuncio = url.searchParams.get("anuncio") === "1";
  if (!sitioPermitido(url, env)) return contestar(404);
  if (!env.CLAVE_LISTA || !env.LISTA) return contestar(503, { error: "sin armar" });
  if (!/^u?[A-Za-z0-9_-]{1,40}$/.test(id)) return contestar(400, { error: "id" });
  const pase = anuncio ? "" : await leerPase(env.CLAVE_LISTA, request.headers.get("x-pase"));
  if (!anuncio && !pase) return contestar(401, { error: "pase" });

  const direccion = await huellaDireccion(env, request);
  const pedidos = await sumar(env, (anuncio ? "a:" : "d:") + direccion);
  if (corta(env) && pedidos > (anuncio ? tope(env, "TOPE_ANUNCIO_DIRECCION", 100) : tope(env, "TOPE_DIRECCION", 300))) return contestar(429, { error: "tope" });
  if (!anuncio) {
    const { n, ya } = await vistosHoy(env, pase, id);
    if (corta(env) && !ya && n > tope(env, "TOPE_PASE", 60)) return contestar(429, { error: "tope" });
  }

  const v = url.searchParams.get("v") || "";
  let fila;
  try {
    fila = await env.LISTA.prepare("SELECT datos FROM cajones WHERE v = ? AND c = ?").bind(v, cajon(id)).first();
    // La página tenía el índice de antes y esos precios ya no están: que lo vuelva a cargar.
    if (!fila) return (await env.LISTA.prepare("SELECT 1 FROM versiones WHERE v = ? AND lista = 1").bind(v).first()) ? contestar(404, { error: "producto" }) : contestar(409, { error: "version" });
  } catch { return contestar(503, { error: "sin datos" }); }
  const datos = JSON.parse(fila.datos);
  const p = datos[id];
  if (!p) return contestar(404, { error: "producto" });
  if (anuncio) return contestar(200, { tienda: p.a || "" });
  await anotarVisto(env, pase, id);
  return contestar(200, { v, columnas: COLUMNAS, filas: p.f });
}
