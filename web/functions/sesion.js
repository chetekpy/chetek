// /sesion: guarda en una cookie del sitio la llave del registro, para que el equipo quede conectado un año. La pone el servidor
// porque Safari borra a la semana lo que guarda la propia página. La llave es al azar: no dice quién es. Sin cuerpo, la borra.
export async function onRequestPost({ request }) {
  const s = (await request.text()).slice(0, 65), origen = request.headers.get("Origin");
  if (origen !== new URL(request.url).origin || (s && !/^[\w-]{22,64}$/.test(s))) return new Response("", { status: 400 });
  return new Response(null, { status: 204, headers: { "Set-Cookie": `chetek_s=${s}; Path=/; Max-Age=${s ? 31536000 : 0}; Secure; SameSite=Lax`, "Cache-Control": "no-store" } });
}
