// IA gratis de Cloudflare (Workers AI). Solo traduce el pedido a palabras de búsqueda: nunca ve precios ni el celular,
// y lo que devuelve jamás se le muestra a la persona. Si se acaba lo gratis da error, y la búsqueda sigue sin ella.
const PEDIDO = `Sos el buscador de un comparador de precios de Paraguay (celulares, televisores, heladeras, congeladores, cocinas, lavarropas, aires, motos, sommiers, muebles, audio, pequeños electrodomésticos).
Del mensaje sacá solo el tipo de producto, la marca y el modelo o tamaño, corrigiendo errores de tipeo. No agregues nada que no esté en el mensaje.
Respondé solo JSON: {"busca":"palabras"} o, si no pide un producto, {"otro":true}.`;

export async function interpretar(env, texto) {
  if (!env.AI) return null;
  const r = await env.AI.run(env.MODELO_IA, {
    messages: [{ role: "system", content: PEDIDO }, { role: "user", content: String(texto).slice(0, 300) }],
    max_tokens: 60, temperature: 0,
  });
  const crudo = typeof r.response === "string" ? r.response : JSON.stringify(r.response ?? "");
  const m = /\{[^{}]*\}/.exec(crudo);
  if (!m) return null;
  const j = JSON.parse(m[0]);
  if (j.otro === true) return { otro: true };
  return typeof j.busca === "string" ? { busca: j.busca.slice(0, 100) } : null;
}
