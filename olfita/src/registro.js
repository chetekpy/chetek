// Registro único de la página (2/1/2027): la persona completa nombre y apellido, correo y WhatsApp, y manda a Olfita el mensaje
// ya escrito con su código. El número queda comprobado porque escribe desde él. Después, en otro equipo, entra con su correo.
// Nada de esto devuelve nunca un nombre, un número ni un correo a la página.
const DIA = 86400000, WEB = "https://chetekcompara.com";
export const VENCE = DIA; // un código sirve 24 horas

const huella = async (t) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t)))].map((b) => b.toString(16).padStart(2, "0")).join("");
const alAzar = () => btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(24)))).replace(/\+/g, "-").replace(/\//g, "_");
const nuevoCodigo = () => String(100000 + (crypto.getRandomValues(new Uint32Array(1))[0] % 900000));
const limpio = (s, max) => String(s || "").replace(/\s+/g, " ").trim().slice(0, max);

export const leerCorreo = (s) => { const c = String(s || "").trim().toLowerCase(); return c.length <= 120 && /^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$/.test(c) && !c.includes("..") ? c : ""; };
// Nombre y apellido: dos palabras o más.
export const leerNombreCompleto = (s) => { const n = limpio(s, 80); return /^[\p{L}'´.-]+( [\p{L}'´.-]+)+$/u.test(n) && n.split(" ").filter((x) => x.replace(/[^\p{L}]/gu, "").length > 1).length > 1 ? n : ""; };
// A dónde vuelve: solo una página de Chetek.
const leerRuta = (s) => (/^\/(p\/[a-z0-9-]+\/)?(\?[\w=&%.+!'()*~-]*)?$/.test(s || "") && s.length <= 300 ? s : "/");

// "Mi código de registro es 482913", "REGISTRO 482913" o el número solo.
export function leerCodigo(texto) {
  const t = String(texto || "");
  return (/\b(?:registro|c[oó]digo)\b[^\d]{0,20}(\d{6})(?!\d)/i.exec(t) || /^\s*(\d{6})\s*$/.exec(t) || [])[1] || "";
}

async function abrirSesion(env, celular, ahora) {
  const s = alAzar();
  await env.DB.prepare("INSERT INTO sesiones (huella, celular, creada) VALUES (?, ?, ?)").bind(await huella(s), celular, ahora).run();
  return s;
}

const paso = (a, que) => ({ tipo: "paso", paso: que, origen: a.origen });
// La primera vez que la página se destapa, por el enlace o porque quedó abierta: una sola cuenta.
async function volvio(env, a, ctx, avisar, ahora) {
  const r = await env.DB.prepare("UPDATE altas SET volvio = ? WHERE codigo = ? AND volvio IS NULL RETURNING codigo").bind(ahora, a.codigo).all();
  if (r.results.length && !a.equipo) ctx.waitUntil(avisar(env, paso(a, "volvio")));
}

// ---- lo que pide la página ----
export async function desdeLaPagina(env, req, url, ctx, avisar) {
  const sitio = env.SITIO || WEB, di = (x, status = 200) => Response.json(x, { status, headers: { "Access-Control-Allow-Origin": sitio, "Cache-Control": "no-store" } });
  if (req.method !== "POST" || req.headers.get("Origin") !== sitio) return di({ estado: "no" }, 403);
  const crudo = await req.text();
  if (crudo.length > 4000) return di({ estado: "no" }, 413);
  const p = Object.fromEntries(new URLSearchParams(crudo)), ahora = Date.now(), db = env.DB;
  // El freno de Cloudflare usa la dirección solo en el momento: no se guarda.
  const freno = url.pathname === "/registro" || url.pathname === "/entrar" ? env.FRENO : null;
  if (freno && !(await freno.limit({ key: url.pathname + (req.headers.get("CF-Connecting-IP") || "") })).success) return di({ estado: "despacio" }, 429);

  if (url.pathname === "/registro") {
    const nombre = leerNombreCompleto(p.nombre), correo = leerCorreo(p.correo), celular = /^5959\d{8}$/.test(p.celular) ? p.celular : "";
    if (p.web || p.acepto !== "si") return di({ estado: "no" }, 400);
    if (!nombre || !correo || !celular) return di({ estado: "revisar", campo: !nombre ? "nombre" : !correo ? "correo" : "celular" });
    if (await db.prepare("SELECT 1 AS x FROM registros WHERE correo = ?").bind(correo).first()) return di({ estado: "ya" });
    const secreto = alAzar(), clave = await huella(secreto);
    for (let i = 0; i < 4; i++) {
      const codigo = nuevoCodigo();
      const r = await db.prepare(`INSERT OR IGNORE INTO altas (codigo, secreto, nombre, correo, celular, producto, ruta, origen, politica, equipo, creada)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING codigo`).bind(codigo, clave, nombre, correo, celular, limpio(p.producto, 120), leerRuta(p.ruta), limpio(p.origen, 60), limpio(p.politica, 20), p.equipo === "1" ? 1 : 0, ahora).all();
      if (r.results.length) return di({ estado: "ok", codigo, secreto });
    }
    return di({ estado: "no" }, 503);
  }

  // La página que quedó abierta pregunta si ya llegó el mensaje.
  if (url.pathname === "/registro/estado") {
    const a = await db.prepare("SELECT * FROM altas WHERE secreto = ?").bind(await huella(String(p.secreto || ""))).first();
    if (!a || ahora - a.creada > VENCE) return di({ estado: "vencido" });
    if (a.estado !== "listo") return di({ estado: a.estado || "esperando" });
    await volvio(env, a, ctx, avisar, ahora);
    return di({ estado: "listo", s: await abrirSesion(env, a.celular, ahora) });
  }

  // El botón que manda Olfita. Sirve una vez: así, quien reciba el enlace reenviado no entra con el registro de otro.
  if (url.pathname === "/registro/enlace") {
    const r = await db.prepare("UPDATE altas SET usado = 1 WHERE enlace = ? AND usado = 0 AND creada > ? RETURNING *").bind(await huella(String(p.t || "")), ahora - VENCE).all();
    if (!r.results.length) return di({ estado: "vencido" });
    await volvio(env, r.results[0], ctx, avisar, ahora);
    return di({ estado: "listo", s: await abrirSesion(env, r.results[0].celular, ahora) });
  }

  // Ya registrada, en otro equipo: alcanza con el correo.
  if (url.pathname === "/entrar") {
    const correo = leerCorreo(p.correo);
    if (!correo) return di({ estado: "revisar", campo: "correo" });
    const x = await db.prepare("SELECT celular FROM registros WHERE correo = ?").bind(correo).first();
    return di(x ? { estado: "listo", s: await abrirSesion(env, x.celular, ahora) } : { estado: "nuevo" });
  }

  // Qué producto mira: la página no tiene el número, lo pone el programa.
  if (url.pathname === "/vista") {
    const x = await db.prepare("SELECT celular FROM sesiones WHERE huella = ?").bind(await huella(String(p.s || ""))).first();
    if (!x) return di({ estado: "salir" });
    if (p.producto && p.equipo !== "1") ctx.waitUntil(avisar(env, { tipo: "vista", celular: x.celular, producto: limpio(p.producto, 120), categoria: limpio(p.categoria, 40), origen: limpio(p.origen, 60) }));
    return di({ estado: "ok" });
  }
  return di({ estado: "no" }, 404);
}
export const RUTAS = new Set(["/registro", "/registro/estado", "/registro/enlace", "/entrar", "/vista"]);

// ---- el mensaje que llega por WhatsApp ----
const volver = (ruta, mas) => WEB + ruta + (mas ? (ruta.includes("?") ? "&" : "?") + mas : "");
const VENCIDO = { texto: "Ese código ya no sirve 🐾 Volvé a la página y registrate de nuevo: es un minuto.", enlace: { t: "Volver a Chetek", url: WEB } };

// numero: desde dónde escribe (vacío si su WhatsApp lo esconde). Devuelve { responde, registrado, avisos }.
export async function confirmar(env, { codigo, numero, id }, ahora) {
  const db = env.DB;
  const a = codigo ? await db.prepare("SELECT * FROM altas WHERE codigo = ?").bind(codigo).first()
    : await db.prepare("SELECT * FROM altas WHERE de = ? AND estado = 'numero' ORDER BY creada DESC").bind(id).first();
  if (!a || ahora - a.creada > VENCE) return { responde: VENCIDO };
  // WhatsApp deja esconder el número detrás de un usuario: se pide con el botón de WhatsApp, que manda el verdadero.
  if (!numero) {
    if (a.estado === "listo") return { responde: { texto: "Tu registro ya está hecho 🐾", enlace: { t: "Volver a Chetek", url: WEB } } };
    await db.prepare("UPDATE altas SET estado = 'numero', de = ? WHERE codigo = ?").bind(id, a.codigo).run();
    return { responde: { texto: "Tu WhatsApp no me muestra tu número. Tocá el botón para compartirlo y termino tu registro 🐾", pideNumero: true } };
  }
  const mal = async (estado, texto) => {
    if (a.estado !== "listo") await db.prepare("UPDATE altas SET estado = ? WHERE codigo = ?").bind(estado, a.codigo).run();
    return { responde: { texto, enlace: { t: "Volver a Chetek", url: volver(a.ruta) } } };
  };
  if (numero !== a.celular) return mal("otro", "Me escribís desde un número distinto al que pusiste en la página. Volvé, poné este número y mandame el mensaje nuevo 🐾");
  const suyo = await db.prepare("SELECT celular FROM registros WHERE correo = ?").bind(a.correo).first();
  if (suyo && suyo.celular !== numero) return mal("correo", "Ese correo ya está registrado con otro número. Volvé a la página y entrá con tu correo, o usá otro 🐾");

  const t = alAzar(), ya = a.estado === "listo", vale = await huella(t);
  await db.batch([
    db.prepare(`INSERT INTO registros (celular, correo, nombre, fecha, politica) VALUES (?1, ?2, ?3, ?4, ?5)
      ON CONFLICT(celular) DO UPDATE SET correo = ?2, nombre = ?3, fecha = ?4, politica = ?5`).bind(numero, a.correo, a.nombre, ahora, a.politica),
    db.prepare("UPDATE altas SET estado = 'listo', enlace = ?, usado = 0 WHERE codigo = ?").bind(vale, a.codigo),
  ]);
  const avisos = ya ? [] : [
    { verificado: "si", id: "web-" + a.codigo + "-" + a.creada.toString(36), nombre: a.nombre, celular: numero, correo: a.correo, producto: a.producto, origen: a.origen, alertas: "si", acepto: "si", politica: a.politica },
    ...(a.equipo ? [] : [paso(a, "mensaje")]),
  ];
  return {
    registrado: ya ? null : { nombre: a.nombre, origen: a.origen }, avisos,
    responde: { texto: `¡Listo, ${a.nombre.split(" ")[0]}! Ya quedó tu registro 🐾\n\nTu correo para entrar desde otro equipo: *${a.correo}*\nSi está mal escrito, mandame el correcto por acá.`,
      enlace: { t: "Volver a Chetek", url: volver(a.ruta, `${a.origen && a.origen !== "directo" ? "ref=" + encodeURIComponent(a.origen) + "&" : ""}entrar=${t}`) } },
  };
}

// Ya registrada, manda un correo solo: es el correcto. Devuelve lo mismo que confirmar(), o null si no corresponde.
export async function cambiarCorreo(env, { texto, numero, id }, ahora) {
  const correo = leerCorreo(texto), db = env.DB, r = correo && await db.prepare("SELECT * FROM registros WHERE celular = ?").bind(numero).first();
  if (!r) return null;
  const otro = await db.prepare("SELECT 1 AS x FROM registros WHERE correo = ? AND celular <> ?").bind(correo, numero).first();
  if (otro) return { responde: { texto: "Ese correo ya está registrado con otro número. Mandame otro 🐾" } };
  if (correo !== r.correo) await db.prepare("UPDATE registros SET correo = ? WHERE celular = ?").bind(correo, numero).run();
  return { responde: { texto: `Listo. Desde otro equipo entrás con *${correo}* 🐾` },
    avisos: correo === r.correo ? [] : [{ verificado: "si", id: id.slice(-40), nombre: r.nombre, celular: numero, correo, producto: "CORRIGIÓ SU CORREO", origen: "olfita-whatsapp", alertas: "si", acepto: "si", politica: r.politica }] };
}

// Lo único que contesta Olfita cuando le escriben por otra cosa (Stefan, 2/1/2027: "solo responde con un mensaje automatico dando
// direccion de la pagina o inclusive del producto en si"). hallado: lo que devuelve buscar(). Nunca dice precios ni tiendas.
export function aLaPagina(hallado, pal) {
  const url = (q) => `${WEB}/?${q ? "q=" + encodeURIComponent(q) + "&" : ""}ref=whatsapp-olfita`, hola = "¡Hola! Soy Olfita 🐾 ";
  if (hallado?.exacto && hallado.filas.length) {
    const uno = hallado.filas.length === 1 ? hallado.filas[0].nombre : "";
    return uno ? { de: uno, texto: `${hola}Encontré *${uno}*. Mirá los precios en la página, es gratis.`, enlace: { t: "Ver este producto", url: url(uno) } }
      : { de: pal.join(" "), texto: `${hola}Encontré varios. Miralos y compará los precios en la página, es gratis.`, enlace: { t: "Ver los productos", url: url(pal.join(" ")) } };
  }
  return { de: "", texto: `${hola}Los precios te los muestro en la página: buscá tu producto y compará las tiendas. Es gratis.`, enlace: { t: "Ver los precios", url: url("") } };
}

export const borrarRegistro = (db, celular) => ["registros", "sesiones", "altas"].map((t) => db.prepare(`DELETE FROM ${t} WHERE celular = ?`).bind(celular));
// Una vez por día: lo que no se confirmó se borra (de 24 a 48 horas después) y las sesiones de más de 400 días.
export const limpiarAltas = (db, ahora) => [db.prepare("DELETE FROM altas WHERE creada < ?").bind(ahora - VENCE), db.prepare("DELETE FROM sesiones WHERE creada < ?").bind(ahora - 400 * DIA)];
