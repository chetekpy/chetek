// POST /api/pase: el pase que la página guarda al registrarse (o la primera vez que entra alguien ya registrado).
// El registro mismo sigue yendo a la planilla, como siempre; acá no llega ningún dato de la persona.
import { contestar, corta, darPase, huellaDireccion, sitioPermitido, sumar, tope } from "../_comun.js";

export async function onRequestPost({ request, env }) {
  const url = new URL(request.url);
  if (!sitioPermitido(url, env)) return contestar(404);
  if (!env.CLAVE_LISTA || !env.LISTA) return contestar(503, { error: "sin armar" });
  // Pases pedidos hoy desde esa dirección. Muchos celulares comparten dirección: el tope es alto.
  const n = await sumar(env, "p:" + (await huellaDireccion(env, request)));
  if (corta(env) && n > tope(env, "TOPE_PASES_DIRECCION", 50)) return contestar(429, { error: "tope" });
  return contestar(200, { pase: await darPase(env.CLAVE_LISTA) });
}
