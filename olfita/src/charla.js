import { CATEGORIA, palabras, tope } from "./buscar.js";
import { PREGUNTAS, leerRespuesta } from "./preguntas.js";
import { normal, gs } from "./texto.js";

const CORREO = "chetekpy@gmail.com", WEB = "https://chetekcompara.com";
const NOMBRE = "[\\p{L}'´. ]{2,40}";
const NO_ES_NOMBRE = /\b(que|como|donde|cuanto|cual|tienen|tenes|tiene|hay|quiero|busco|pero|gracias|precio|ver|baja|y|por|si|no|para|acepto|aceptar|mandame|pasame|mostrame|decime|dale|ok|bueno|una|un|favor|porfa|hola|buenas|buen|buenos|dia|dias|tarde|tardes|noche|noches|nadie|anonimo|anonima|nada|ninguno|quien|nombre|mio|chau|chao|adios|despues|luego|olfita)\b/;

const NO_EMPIEZA = /^(el|la|los|las|lo|de|del|en|con|a|al|mi|se|ya|yo|ese|esa|eso|este|esta|esto|otro|otra|solo|todo|todos|mas|muy|tambien)\b/;

const linda = (s) => s.trim().toLowerCase().replace(/(^|\s)(\p{L})/gu, (_, a, b) => a + b.toUpperCase());
const esNombre = (s) => new RegExp(`^${NOMBRE}$`, "u").test(s.trim()) && s.trim().split(/\s+/).length <= 4 && !NO_ES_NOMBRE.test(normal(s)) && !NO_EMPIEZA.test(normal(s));

// Lee la respuesta al pedido de permiso. Solo cuenta como "sí" un sí claro: ante la duda, no hay permiso.
export function leerPermiso(texto) {
  const crudo = String(texto).trim();
  if (/^no( gracias| acepto| quiero| por ahora| muchas gracias)*$/.test(normal(crudo))) return { no: true };
  if (/\?/.test(crudo)) return {};
  const SI = /^(?:s[ií]+|sip|acepto|dale|ok|okey|okay|claro|bueno|de acuerdo|por supuesto)(?![\p{L}\d])[\s,.;:!👍🙏]*/iu;
  let resto = crudo, si = false;
  while (SI.test(resto)) { si = true; resto = resto.replace(SI, ""); }
  if (si) resto = resto.replace(/^(?:(?:muchas )?gracias|por favor|porfa)(?![\p{L}\d])[\s,.;:!]*/iu, "");
  resto = resto.replace(/[!.\s👍🙏]+$/u, "");
  if (si && !resto) return { si: true };
  const presenta = new RegExp(`^(?:soy|me llamo|mi nombre es)\\s+(${NOMBRE})$`, "iu").exec(resto);
  const nombre = presenta ? presenta[1] : resto;
  return nombre && esNombre(nombre) ? { si, nombre: linda(nombre), presenta: !!presenta } : {};
}

// "¿A nombre de quién lo anoto?": "Marta", "soy Marta", "a nombre de Marta Gómez", "Marta, gracias".
export function leerNombre(texto) {
  const resto = String(texto).replace(/[\p{Extended_Pictographic}\u200d\ufe0f\u{1f3fb}-\u{1f3ff}]/gu, "").trim().replace(/^(hola|buenas|buen d[ií]a)[\s,.!]+(?=\S)/i, "")
    .replace(/[\s,;]*\+?\d[\d\s-]{6,}$/, "").replace(/[\s,]*(muchas gracias|gracias|por favor|porfa|nom[aá]s)?[\s.!👍🙏]*$/iu, "");
  const seguro = /^(?:soy|me llamo|mi nombre es|(?:anot[aá](?:lo|me)? )?a nombre de|anot[aá](?:lo|me) como)\s+(.+)$/i.exec(resto);
  const nombre = seguro ? seguro[1] : resto.replace(/^(?:es |para |de )+/i, "");
  return nombre && esNombre(nombre) ? { nombre: linda(nombre), presenta: !!seguro } : {};
}

export const pideBaja = (n) => /^(por favor )?(baja|stop|dar(me)? de baja|dame de baja|quiero (la |darme de )?baja|(ya )?no (quiero que )?me (escriban|escribas|contacten|contactes|llamen|manden|mandes)( mas| mas mensajes| mensajes)?|(dejen|deja) de (escribirme|contactarme|llamarme|mandarme mensajes))( por favor| gracias)?$/.test(n);
export const pideBorrar = (n) => /\b(borr(ar|en|a|ame|enme)|elimin(ar|en|a)) (todos )?(mis|los) datos\b/.test(n);

const enTiendas = (n) => (n === 1 ? "en 1 tienda" : `en ${n} tiendas`);
// Olfita es la inspectora de precios y Lupi, su lupa. Las frases rotan para que no suene siempre igual.
const rotar = (persona, frases) => frases[(persona.turno || 0) % frases.length];
const con = (nombre) => (nombre ? `, ${nombre.split(" ")[0]}` : "");
// Sin el número: una tienda puede escribir el mismo modelo de otra forma y se contaría dos veces.
const MUCHAS = (n) => `Encontré ${n > 20 ? "muchas" : "varias"} pistas. Empiezo por estas:`;
const encontre = (p, persona, nombre) => `${rotar(persona, [`¡Lo encontré${con(nombre)}! 🔍`, `¡Encontré el rastro${con(nombre)}! 🔍`, `Lupi dio con una pista${con(nombre)} 🔍`])}\n*${p.nombre}* está ${enTiendas(p.tiendas)}${p.gancho ? (p.gancho.includes("×") ? `, *${p.gancho}* con crédito de la tienda` : `, *${p.gancho}*`) : ""}.`;
// Los renglones de una lista de WhatsApp llevan hasta 24 letras: se saca el tipo de producto, que ya está en el texto.
const titulo = (nombre, i) => {
  const corto = nombre.length > 21 ? nombre.replace(/^\S+ /, "") : nombre;
  return `${i + 1}. ${corto.length > 21 ? corto.slice(0, 20).trimEnd() + "…" : corto}`;
};
const PRUEBAS = ["Acá están las pruebas 🔍", "Caso resuelto. Las pruebas 🔍", "Esto es lo que encontré 🔍"];

// Sale antes del resultado, solo en la primera búsqueda de cada charla: cada mensaje gasta del tope gratis del mes.
const anuncio = (persona, nombre) => rotar(persona, [`¡Un caso nuevo${con(nombre)}! Ya salgo a olfatear las tiendas con Lupi… 🐾`, `¡Qué bueno verte de nuevo${con(nombre)}! Agarro a Lupi y salgo a olfatear… 🐾`, `Nariz lista, lupa lista${con(nombre)}. Salgo a olfatear las tiendas… 🐾`]);

// Sin nombre no se abre el caso (decisión del dueño, 29/12/2026). Nunca dos veces seguidas la misma frase.
const SIN_NOMBRE = ["🐾 Uy, sin nombre no me dejan abrir el caso: cada uno tiene que estar asignado a alguien. Con tu nombre de pila alcanza. ¿Cómo te anoto?",
  "Te guardo el caso en el cajón 📁 Cuando quieras que lo abra, escribime un nombre o un apodo, por ejemplo: *Soy Marta*",
  "Lupi ya está lista 🔍 Solo falta un nombre o un apodo para abrir el caso.", "El caso sigue en el cajón 📁 Con un nombre o un apodo lo abro y salgo a olfatear."];
const sinNombre = (veces) => SIN_NOMBRE[veces < 2 ? veces : 2 + (veces % 2)];

const SI_NO = [{ id: "sí", t: "Sí, mostrame" }, { id: "no", t: "No, gracias" }];

const preguntar = (categoria) => {
  const p = PREGUNTAS[categoria];
  return { boton: p.boton, filas: [...p.rangos.map(([, , t], i) => ({ id: `r:${i}`, t })), { id: "r:todo", t: "No sé, mostrame" }] };
};

const pedirPermiso = (p, persona, nombre) => `${encontre(p, persona, nombre)}

${p.tiendas > 1 ? "¿Te muestro dónde?" : "¿Te muestro dónde y a qué precio?"} Es gratis.

Política de privacidad: ${WEB}/privacidad`;

const DE_PREGUNTA = /^(y|a|al|el|la|los|las|lo|de|del|en|por|para|con|sin|se|es|son|esta|estan|hay|que|cual|cuales|cuanto|cuanta|cuantos|cuantas|como|donde|me|mi|mas|menor|mejor|quiero|quisiera|necesito|puedo|podes|pueden|piden|pide|tiene|tienen|hago|hacen|hace|sale|queda|quedan|pasas|pasame|mandame|dame|decime|saber|ver|favor|porfa|hola|olfita|otro|otra|otros|otras|este|esta|ese|esa|esto|eso|todas|todos|sale|cuesta|vale|valor|mes|mensual|final|total|solo|si|no|o|algun|alguna)$/;
// Con una de estas alcanza, diga lo que diga el resto ("pero toleran inforcom"): son del crédito, que lo decide cada tienda.
const DE_CREDITO = /^(requisitos?|infor(m|n)?(con|com|cond|conf|comf|cof|kon)\w*|moros[oa]s?|morosidad)$/;
const DE_PRECIO = /^(precios?|cuotas?|contado|efectivo|barat[oa]s?|tiendas?|plazos?|oferta|ofertas)$/;
const DE_TIENDA = /^(requisitos?|envios?|envian|enviar|delivery|flete|garantia|sucursal(es)?|horarios?|direccion|ubicacion|ubicados?|informacion|info|entrada|anticipo|fotos?|colores|color|stock|disponibles?|retiro|retirar|tarjeta|cedula|ips|ingresos?|documentos?|papeles)$/;
const preguntaSuelta = (n) => n.split(" ").some((w) => DE_PRECIO.test(w) || DE_TIENDA.test(w)) && n.split(" ").every((w) => DE_PREGUNTA.test(w) || DE_PRECIO.test(w) || DE_TIENDA.test(w));

/**
 * Decide qué contestar.
 * msg: { tipo, texto }. persona: { celular, registrada, nombre, estado, nueva, otraCharla }. deps: { buscar(texto, conIA), producto(id) }.
 * persona.turno: cuántas respuestas lleva en el día. Devuelve { texto, estado, previo } (previo: un mensaje que sale antes) y, según el caso: registrar {nombre, producto}, vista (producto), aviso (para la planilla), borrar, baja.
 */
export async function responder(msg, persona, deps) {
  const e = persona.estado || {}, saludo = persona.nueva ? "¡Hola! Soy Olfita 🐾, la inspectora de precios de Chetek.\n\n" : "";
  // El botón de la página manda esta frase, con el enlace a la política: ese mensaje ya es el permiso.
  const ACEPTO = /\.?\s*acepto la pol[ií]tica de privacidad\b.*$/is;
  const frase = msg.tipo === "text" && ACEPTO.test(msg.texto || ""), acepta = frase && !persona.registrada;
  if (frase) msg = { ...msg, texto: msg.texto.replace(ACEPTO, "") };
  const quien = { nombre: e.nombre || undefined, ...(acepta || e.acepto ? { acepto: true } : {}) }; // el nombre del caso: pasa a la planilla recién con el permiso
  const di = (texto, estado = e, mas = {}) => ({ texto: saludo + texto, estado, ...mas });
  if (msg.tipo !== "text") return di("Tengo buen olfato, pero por ahora solo puedo leer. Escribime qué producto buscás y salgo a investigar.");
  const crudo = String(msg.texto || "").trim().slice(0, 500), n = normal(crudo);
  // Con nombre de usuario, WhatsApp no pasa el número: no se puede ubicar su registro en la planilla.
  const sinNumero = String(persona.celular).includes(".");
  const porCorreo = `Tu WhatsApp no me muestra tu número. Si te registraste en Chetek, escribí a ${CORREO} con el celular que usaste`;

  if (pideBaja(n)) {
    if (sinNumero) return di(`${porCorreo} y no te contactamos más.`, {}, { baja: true });
    return di("Listo: Chetek no te va a contactar más. Gracias por avisarme 🐾\n\nSi un día querés comparar un precio, escribime vos y te ayudo.", {}, { baja: true, aviso: "PIDIÓ BAJA: no contactar más" });
  }
  if (pideBorrar(n)) {
    if (sinNumero) return di(`Listo, borré tus datos de este chat. ${porCorreo} y borramos el resto. Tarda como máximo 10 días hábiles.`, {}, { borrar: true });
    return di("Listo, borré tus datos de este chat y le avisé a Chetek para que borre el resto. Tarda como máximo 10 días hábiles.", {}, { borrar: true, aviso: "PIDIÓ BORRAR SUS DATOS" });
  }
  // Saludos y risas: contesta y vuelve al caso, sin salir a buscar "estás" entre las estanterías.
  const sigue = e.caso && !persona.registrada ? "¿A nombre de quién lo anoto?" : e.espera && !persona.registrada ? "¿Te muestro las tiendas? Respondé *SÍ* o *NO*." : e.opciones ? "¿Cuál investigo?" : "¿Qué producto investigamos?";
  if (/^(hola |buenas |buen dia |hey )?(olfita )?(como (estas|andas|te va|va|va todo|estas hoy)|que tal( estas| andas| todo)?|todo bien|que haces)( olfita| vos| hoy| todo bien)*$/.test(n)) return di(`¡Muy bien, con la nariz lista! 🐾 ${sigue}`);
  const palabra = (re) => n.split(" ").some((w) => re.test(w)), NO_VENDO = "Yo no vendo, comparo precios de más de 40 tiendas.";
  // El segundo de dos mensajes seguidos: la pregunta por el nombre ya va en camino.
  const enCurso = msg.temprano && e.caso && !persona.registrada;
  // Preguntan por el crédito en cualquier momento, también antes de decir qué buscan.
  if (palabra(DE_CREDITO) && !palabras(crudo).some((w) => CATEGORIA[w])) {
    if (enCurso) return { callado: true };
    const p = persona.registrada && e.id && await deps.producto(e.id);
    return di(`${NO_VENDO} Los requisitos del crédito los pone cada tienda, y también si aceptan con Informconf: eso no lo sé, preguntale a la tienda antes de comprar.${p ? "" : `\n\n${sigue}`}`, e, p ? { enlace: p.resumen[0].enlace, pedido: p.nombre } : {});
  }
  // "¿Son una tienda?", "¿dónde quedan?": creen que Chetek vende.
  if (!e.id && /^(y )?(ustedes )?((son|es) (una |la )?(tienda|local|casa|negocio)|(donde|en donde) (quedan?|estan?|es|son|esta(n)? ubicados?)|venden( ustedes)?|que venden|tienen (local|tienda|sucursal)( fisic[oa])?)( ustedes)?$/.test(n)) {
    return enCurso ? { callado: true } : di(`${NO_VENDO}\n\n${sigue}`);
  }
  // Lo mismo de la tienda ("¿hacen envíos?", "información") cuando todavía no hay un producto a la vista.
  if (!e.id && !e.caso && palabra(DE_TIENDA) && preguntaSuelta(n)) {
    return di(palabra(/^info(rmacion)?$/) ? `${NO_VENDO}\n\n${sigue}` : `Eso no lo sé: yo solo comparo precios. Preguntale a la tienda antes de comprar.\n\n${sigue}`);
  }
  if (/^((ja|je|ji){2,}j?|jaj+a*|lol|xd)$/.test(n) || (crudo && !n && /\p{Extended_Pictographic}/u.test(crudo))) return di(`🐾 ${sigue}`);
  if (/\b(hablar|comunicarme|contactar(me)?) con (una |un |alguna |algun )?(persona|humano|alguien|asesor|encargado)\b|^(persona|humano|asesor)$/.test(n)) {
    return di(`Escribile a mi equipo a ${CORREO} y te contesta una persona. Si querés comparar un precio, acá estoy.`);
  }
  if (/\b(sos|eres|es|hablo con) (un |una |el |la )?(robot|bot|ia|inteligencia artificial|persona|humano|humana|maquina|real)\b/.test(n)) {
    return di(`No soy una persona, soy la perrita de Chetek 🐾 Mis respuestas son automáticas. Si querés hablar con una persona, escribí a ${CORREO}.`);
  }
  if (/\b(de donde|como|donde) (sacas|sacan|salen|consiguen|conseguis|obtienen|sabes|saben)\b.*\b(precios?|datos|esto|eso|informacion)\b/.test(n)) {
    return di("Son precios publicados, y siempre te digo de qué fecha son. Pueden cambiar: confirmá en la tienda antes de comprar.");
  }
  // Lo del grupo se cuenta solo en la política (Stefan, 29/12/2026). Si preguntan, no se niega: va el enlace.
  if (/^(y |che )?(ustedes |chetek |olfita |vos )?(son|es|sos) de \w+( \w+)?$|\b(quien|quienes) (esta|estan|son|es)\b.*\b(detras|duenos?|chetek|ustedes)\b|\b(empresas?|servicios?) (relacionadas?|relacionados?|vinculadas?|asociadas?|hermanas?|del grupo)\b|\b(que|cual|su|otra|otras|un|de una) (empresas?|grupo)\b.*\b(chetek|ustedes|pertenecen?|son|es|detras)\b|^(chetek|olfita|ustedes)\b.*\b(empresas?|grupo)\b|\b(trabajan|tienen (acuerdo|acuerdos|relacion|convenio)|cobran comision|ganan comision|les pagan?|son parte)\b/.test(n)) {
    return di(`Cómo trabaja Chetek, y su relación con otras empresas y con las tiendas, está contado acá: ${WEB}/privacidad\n\nEso no cambia los precios que te muestro ni el orden. Si querés saber más, escribí a ${CORREO}.`);
  }
  if (/^(y )?(es|esto es|sale|cuesta|tiene costo|hay que pagar|cobran)( algo| gratis| gratuito)?( esto| el servicio)?$/.test(n) && /gratis|gratuito|costo|pagar|cobran|algo/.test(n)) {
    return di("Es gratis. Yo investigo los precios y vos decidís. ¿Qué producto buscás?");
  }

  // Solo si la persona lo pide. El contacto de otra empresa se ofrece recién cuando haya quien llame (CONTACTO=si).
  if (/^(si )?(lo quiero|me interesa|(quiero|quisiera|como hago para|puedo) comprar(lo|la)?|(quiero|quisiera) que me (llamen|contacten)|que me (llamen|contacten)|llamenme|contactenme)( por favor)?$/.test(n)) {
    if (!persona.registrada || !e.ultimo) return di("Yo comparo precios, no vendo. Decime qué producto buscás y te muestro las tiendas.");
    if (!deps.contacto) return di("Yo comparo precios, no vendo. Tocá el enlace de la tienda que te guste y consultá ahí. ¿Buscamos otra cosa?");
    return di(`Yo comparo precios, no vendo. Si querés, te contacta otra empresa, que trabaja con algunas de las tiendas, para ayudarte con la compra de ${e.ultimo}. ¿Le paso tu nombre, tu número y ese producto? Respondé "Sí" o "No".`, { ultimo: e.ultimo, contacto: true });
  }
  if (e.contacto) {
    const r = leerPermiso(crudo);
    if (r.no) return di("Está bien, no le paso nada a nadie. ¿Buscamos otra cosa?", { ultimo: e.ultimo });
    if (r.si && !r.nombre) return di("Listo, le paso tu pedido. ¿Buscamos otra cosa?", { ultimo: e.ultimo }, { aviso: `PIDE QUE LO CONTACTEN: ${e.ultimo}` });
  }

  // Electroban: quien lo nombra va directo a su WhatsApp, sin caso ni permiso, porque no se pasa ningún dato.
  // Si ya está mirando las tiendas de un producto, "Electroban" es una de esas y se contesta más abajo.
  if (deps.ventas) {
    const toco = /^v:(EB-\d+)$/.exec(crudo) || (e.ventas?.ids && /^([1-9]|10)$/.test(n) && [0, e.ventas.ids[n - 1]]);
    const pasar = async (id) => {
      const x = deps.ventas.pasar(id);
      if (x && await deps.ventas.agotado(id)) return di(`*${deps.ventas.nombre(id)}* está agotado en Electroban por ahora. ¿Buscamos otro?`, { ...e, ventas: {} });
      return x && di(x.texto, { ...e, ventas: undefined }, { enlace: x.enlace, resultado: "a ventas de Electroban", pedido: deps.ventas.nombre(id) });
    };
    const tocado = toco && await pasar(toco[1]);
    if (tocado) return tocado;
    const lo = /\belectroban\b/.test(n);
    if (lo || e.ventas) {
      const { pedido, ids } = deps.ventas.buscar(lo || !e.ventas.q ? crudo : `${e.ventas.q} ${crudo}`);
      if (lo && !pedido.length && persona.registrada && e.id) {
        const p = await deps.producto(e.id), suya = p?.enlaces.find(([t, , url]) => t === "Electroban" && url);
        if (suya) return di(`*Electroban*\n${p.nombre}\n${suya[1]}`, e, { enlace: { t: "Ver en Electroban", url: suya[2] }, pedido: p.nombre });
      }
      if (ids.length === 1) return pasar(ids[0]);
      if (ids.length) {
        const van = ids.slice(0, 10);
        return di(`Esto tiene Electroban. ¿Cuál te interesa?${ids.length > 10 ? " También podés decirme la marca o el modelo." : ""}\n\n${van.map((id, i) => `${i + 1}. ${deps.ventas.nombre(id)}`).join("\n")}`, { ...e, ventas: { q: pedido.join(" "), ids: van } },
          { lista: { boton: "Elegir", filas: van.map((id, i) => ({ id: `v:${id}`, t: titulo(deps.ventas.nombre(id), i), d: deps.ventas.nombre(id) })) } });
      }
      if (lo && !pedido.length) return di("¿Qué producto de Electroban te interesa?", { ...e, ventas: {} });
      // No lo tiene: se compara como cualquier otro, sin que "Electroban" pase por un nombre de persona.
      if (lo) return responder({ ...msg, texto: crudo.replace(/\s*\b(?:(?:de|en|del|por) )?electroban\b/gi, " ") }, { ...persona, estado: { ...e, ventas: undefined } }, deps);
    }
    if (e.ventas) { const { ventas, ...resto } = e; return responder(msg, { ...persona, estado: resto }, deps); }
  }

  const pruebas = (p) => ({ texto: p.resumen[0].texto, mas: { enlace: p.resumen[0].enlace, siguen: p.resumen.slice(1) } });

  const registrar = (p, nombre) => di(`¡Gracias${con(nombre)}! Acá están las pruebas 🔍\n\n${pruebas(p).texto}`, { ultimo: p.nombre, id: p.id }, { registrar: { nombre, producto: p.nombre }, ...pruebas(p).mas });

  const mostrar = async (id, q = quien) => {
    const p = await deps.producto(id);
    if (!p) return di("Se actualizaron los precios mientras charlábamos. Escribime de nuevo qué producto buscás.", {});
    if (persona.registrada) return di(`${rotar(persona, PRUEBAS)}\n\n${pruebas(p).texto}`, { ultimo: p.nombre, id: p.id }, { vista: p, resultado: "tiendas mostradas", ...pruebas(p).mas });
    // La planilla solo acepta celulares de Paraguay, igual que el formulario de la web.
    if (q.acepto && q.nombre && !sinNumero && /^5959\d{8}$/.test(persona.celular)) return registrar(p, q.nombre);
    if (sinNumero) return di(`${encontre(p, persona, q.nombre)} Tu WhatsApp no me muestra tu número, así que para ver las tiendas, gratis, entrá a ${WEB}`, q);
    if (!/^5959\d{8}$/.test(persona.celular)) return di(`${encontre(p, persona, q.nombre)} Por ahora muestro las tiendas solo a celulares de Paraguay.`, q);
    return di(pedirPermiso(p, persona, q.nombre), { ...q, espera: true, producto: p.id }, { botones: SI_NO, resultado: "encontrado", pedido: p.nombre });
  };

  // Algo que parece un nombre puede ser otra búsqueda ("samsung"): se mira antes de tomarlo como nombre.
  // Es una marca o un tipo de producto si está entre las dos primeras palabras ("TV Samsung") de la mayoría de
  // lo encontrado; "Rosa" es un color: aparece ahí en alguna plancha suelta, no en la mayoría.
  const esBusqueda = async (nombre) => {
    const primeras = (await deps.exacta(nombre)).map((f) => normal(f.nombre).split(" ").slice(0, 2));
    const esProducto = (x) => primeras.filter((dos) => dos.includes(x) || dos.includes(x.replace(/e?s$/, "")) || dos.includes(x.replace(/s$/, ""))).length * 2 > primeras.length;
    return normal(nombre).split(" ").some((x) => x && esProducto(x));
  };

  const listar = (caso, q = quien) => {
    const lista = caso.filas.map((f, i) => `${i + 1}. ${f.nombre} · ${enTiendas(f.tiendas)}${f.gancho ? " · " + f.gancho : ""}`).join("\n");
    return di(`${caso.titulo}\n\n${lista}\n\nLas cuotas son con crédito de la tienda. ¿Cuál investigo? Tocá *Elegir* o respondé con el número${caso.hayMas ? ". También podés decirme la marca o cuánto querés pagar por mes" : ""}.`,
      { ...q, ultimo: e.ultimo, id: e.id, opciones: caso.filas.map((f) => f.id), tema: caso.tema },
      { resultado: "encontrado", lista: { boton: "Elegir", filas: caso.filas.map((f, i) => ({ id: `p:${f.id}`, t: titulo(f.nombre, i), d: `${enTiendas(f.tiendas)}${f.gancho ? " · " + f.gancho : ""}` })) } });
  };

  // Contesta a "¿A nombre de quién lo anoto?". El caso queda guardado: con un nombre se abre cuando quiera.
  if (e.caso && !persona.registrada && !msg.llega) {
    const esperar = (texto) => di(texto, { ...quien, caso: { ...e.caso, veces: (e.caso.veces || 0) + 1 } });
    // "Requisitos" o "¿cuánto es la cuota?" no son nombres.
    if (preguntaSuelta(n)) return msg.temprano ? { callado: true } : di("Primero abro el caso 📁 ¿A nombre de quién lo anoto?", e);
    const r = leerNombre(crudo);
    // Dos mensajes seguidos: el segundo salió antes de que viera la pregunta, así que no es su nombre. La pregunta sigue en pie.
    if (msg.temprano && !r.presenta && !(await deps.buscar(crudo, false)).exacto) return { callado: true };
    if (r.nombre && (r.presenta || !(await esBusqueda(r.nombre)))) {
      const q = { ...quien, nombre: r.nombre }, previo = `Caso asignado a *${r.nombre}* 🔎 Me voy a olfatear las tiendas, ya vuelvo…`;
      if (e.caso.amplio) {
        return di(`Caso asignado a *${r.nombre}* 🔎 Antes de salir a olfatear, contame:\n\n*${PREGUNTAS[e.caso.amplio].pregunta}*`, { ...q, pregunta: e.caso, tema: { pal: e.caso.pal } }, { lista: preguntar(e.caso.amplio) });
      }
      if (e.caso.id) return { ...await mostrar(e.caso.id, q), previo };
      // Se leen de nuevo: entre la pregunta y el nombre pudieron cambiar los precios.
      const filas = (await Promise.all(e.caso.opciones.map((id) => deps.producto(id)))).filter(Boolean);
      return filas.length ? { ...listar({ ...e.caso, filas }, q), previo } : di("Se actualizaron los precios mientras charlábamos. Escribime de nuevo qué producto buscás.", q);
    }
    if (/\b(para|por) que\b|\bporque\b/.test(n) && !e.caso.explicado) {
      return di("Cada caso va a nombre de quien lo pide, así sé a quién contarle lo que encontré. Alcanza con tu nombre de pila o un apodo. ¿A nombre de quién lo anoto?", { ...quien, caso: { ...e.caso, explicado: true } });
    }
    if (/^(si+|dale|ok|okey|bueno|claro|hola|buenas|buen dia|buenos dias|buenas tardes|buenas noches|mio|a mi nombre|el mio)( olfita)?$/.test(n) && !e.caso.veces) return esperar("¿Y cómo te llamás? Con tu nombre de pila o un apodo abro el caso 📁");
    const otra = /^\d{1,2}$|^no\b|^(nadie|anonimo|anonima|ninguno)$/.test(n) ? null : await deps.buscar(crudo, false);
    if (!otra?.exacto || !otra.filas.length) return esperar(sinNombre(e.caso.veces || 0));
  }

  if (e.espera && !persona.registrada) {
    const r = leerPermiso(crudo), nombre = r.nombre || e.nombre;
    if (r.no) return di(`Está bien, no te registro ni te mando ofertas. Si después querés, podés mirar en ${WEB} 🐾`, {});
    if (r.si || r.nombre) {
      if (!r.nombre || r.presenta || !(await esBusqueda(r.nombre))) {
        if (r.si) {
          const p = await deps.producto(e.producto);
          return p ? registrar(p, nombre) : di(`¡Gracias${con(nombre)}! Ya está. Escribime de nuevo qué producto buscás y te muestro las tiendas.`, {}, { registrar: { nombre, producto: "" } });
        }
        return di(`¡Hola${con(nombre)}! Me falta tu permiso para registrarte y mostrarte las tiendas. ¿Aceptás?`, { ...e, nombre }, { botones: SI_NO });
      }
    }
  }

  if (persona.registrada && e.id && /^(ver |mostrame |quiero (ver )?)?(todas|todo|las \d+)( las tiendas)?$/.test(n)) {
    const p = await deps.producto(e.id);
    // WhatsApp acepta 10 renglones por lista; las demás se piden con su número.
    if (p) {
      const filas = p.enlaces.map(([t, d, url], i) => url && { id: `t:${i + 1}`, t: t.slice(0, 24), d }).filter(Boolean);
      return di(`${p.detalle}\n\nPara ir a una tienda, tocá el botón${filas.length > 10 ? " o respondé con su número" : ""}.`, { ultimo: e.ultimo, id: e.id, todas: true }, filas.length ? { lista: { boton: "Ir a una tienda", filas: filas.slice(0, 10) } } : {});
    }
  }
  const tienda = /^t:(\d{1,2})$/.exec(crudo) || (e.todas && /^(\d{1,2})$/.exec(n));
  if (persona.registrada && e.id && (tienda || e.todas)) {
    const p = await deps.producto(e.id), [nombre, precio, url] = (tienda ? p?.enlaces[tienda[1] - 1] : p?.enlaces.find(([t]) => normal(t) === n)) || [];
    // "precio a confirmar", "bloqueado a su red": está en la comparación, al lado de la tienda.
    const aviso = url && p.detalle.split("\n").map((l) => /^\d+\. \*(.+?)\* \((.+?)\): /.exec(l)).find((x) => x?.[1] === nombre && x[2] !== "sin stock")?.[2];
    if (url) return di(`*${nombre}*${aviso ? ` (${aviso})` : ""}\n${p.nombre}\n${precio}`, e, { enlace: { t: `Ver en ${nombre}`.length <= 20 ? `Ver en ${nombre}` : "Ir a la tienda", url } });
  }
  // Ya vio un producto y pregunta por él ("¿cuánto es la cuota?", "requisitos", "¿dónde queda?"): no es otra búsqueda.
  // Solo si todas las palabras son de una pregunta así; "color rosa" o "a17 en cuotas" siguen siendo búsquedas.
  if (persona.registrada && e.id && !tope(crudo) && preguntaSuelta(n)) {
    if (palabra(DE_TIENDA)) {
      const p = await deps.producto(e.id);
      if (p) return di("Eso no lo sé: yo solo comparo precios. Preguntale a la tienda antes de comprar.", e, { enlace: p.resumen[0].enlace, pedido: p.nombre });
    } else if (palabra(DE_PRECIO)) return mostrar(e.id);
  }
  const elegido = /^p:(\S+)$/.exec(crudo);
  if (elegido && (persona.registrada || quien.nombre)) return mostrar(elegido[1]);

  // Contesta a "¿De qué tamaño?". Puede tocar la lista, escribir un número, un tamaño o una marca.
  if (e.pregunta) {
    const { amplio, pal } = e.pregunta, x = leerRespuesta(crudo, n, amplio);
    const otroTipo = x.agrega && palabras(crudo).some((w) => CATEGORIA[w]);
    const vacio = x.agrega && !palabras(crudo).length && !tope(crudo); // "gracias", "no": no es una respuesta
    if (!otroTipo && !vacio) {
      let res = await deps.buscar(x.agrega ? `${pal} ${crudo}` : pal, false, x.rango);
      if (!res.filas.length && x.grupo) res = await deps.buscar(pal, false, x.grupo);
      const nada = !res.filas.length || (x.agrega && !res.exacto);
      if (!nada || x.rango) {
        // Si no hay nada de ese tamaño en esa marca, se dice y se muestra lo que sí hay.
        const todo = nada ? await deps.buscar(pal, false) : res;
        const vuelve = `${persona.registrada || !quien.nombre ? "" : `Gracias, ${quien.nombre.split(" ")[0]}. `}Me voy a olfatear las tiendas, ya vuelvo… 🐾`;
        if (todo.filas.length) {
          return { ...listar({ titulo: nada ? `De ${PREGUNTAS[amplio].por === "cuota" ? "esa cuota" : "ese tamaño"} no encontré, pero mirá estas pistas:` : todo.total > todo.filas.length ? MUCHAS(todo.total) : "Encontré estas pistas:", hayMas: todo.total > todo.filas.length, filas: todo.filas, tema: todo.tema }), previo: vuelve };
        }
      }
    }
  }

  const eleccion = (/^(?:(?:el|la|opcion|numero|nro) )?([1-5])$/.exec(n) || /^(?:el |la )?(primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa])$/.exec(n) || [])[1];
  if (eleccion && e.opciones) {
    const i = /\d/.test(eleccion) ? +eleccion - 1 : ["pri", "seg", "ter", "cua", "qui"].indexOf(eleccion.slice(0, 3));
    return e.opciones[i] ? mostrar(e.opciones[i]) : di(`Elegí un número del 1 al ${e.opciones.length}, o escribime otro producto.`);
  }
  // Un número suelto o un "no" sin nada que elegir no es una búsqueda.
  if (/^\d{1,2}$/.test(n)) {
    return e.espera && !persona.registrada ? di("Para mostrarte las tiendas me falta tu permiso. Respondé *SÍ*, o escribime otro producto.")
      : di("Contame qué producto buscás y salgo a olfatear las tiendas.");
  }
  if (/^no( no)*( gracias| por ahora| muchas gracias| ninguna| ninguno| nada| nada mas)*$/.test(n)) return di("Está bien. Cuando tengas otro caso, escribime 🐾");
  if (/^(muchas |mil )?gracias( olfita)?$|^(ok|okey|dale|listo|genial|perfecto|buenisimo)( gracias)?$/.test(n)) {
    return di(rotar(persona, ["¡De nada! Si ves otro precio sospechoso, escribime 🐾", "¡Para eso está mi nariz! Cuando tengas otro caso, escribime 🐾"]));
  }

  // "Hola, soy Marta y busco una heladera": ya dio el nombre, no se le pregunta.
  const junto = !persona.registrada && /^(?:(?:hola|buenas|buen d[ií]a|buenas tardes|buenas noches)[\s,.!]*)?(?:soy|me llamo|mi nombre es)\s+(.+?)(?:\s*[,.;]\s*|\s+)(?:y\s+)?((?:busco|estoy buscando|ando buscando|quiero|quisiera|necesito)\s.+)$/iu.exec(crudo);
  if (junto && esNombre(junto[1])) quien.nombre = linda(junto[1]); else if (junto) junto.length = 0;

  // "Hola, soy Marta" sin pedir nada: se la saluda y queda el nombre para su caso.
  const soy = !junto && /^(?:(?:hola|buenas|buen d[ií]a|buenas tardes|buenas noches)(?: olfita)?[\s,.!]*)?(?:soy|me llamo|mi nombre es)\s+(.+?)[\s.!]*$/iu.exec(crudo);
  if (soy && esNombre(soy[1]) && !(await esBusqueda(soy[1]))) {
    return di(`¡Un gusto, ${linda(soy[1]).split(" ")[0]}! ¿Qué producto investigamos?`, { ...e, nombre: persona.registrada ? e.nombre : linda(soy[1]) });
  }

  // Después de "heladera", "Samsung" o "hasta 200 mil" siguen hablando de heladeras, salvo que nombre otra cosa.
  let r = null;
  if (e.tema && !palabras(crudo).some((w) => CATEGORIA[w]) && (palabras(crudo).length || tope(crudo))) {
    for (const rango of e.tema.rango ? [e.tema.rango, undefined] : [undefined]) {
      r = await deps.buscar(`${e.tema.pal} ${crudo}`, false, rango);
      if (r.exacto && r.filas.length) break;
      r = null;
    }
    // "Hasta 200 mil" después de "heladera Samsung": si no hay, cualquier heladera por ese monto, y nunca otra cosa.
    if (!r && !palabras(crudo).length) r = await deps.buscar(`${e.tema.pal.split(" ").find((w) => CATEGORIA[w])} ${crudo}`, false);
  }
  const seguido = !!r;
  if (msg.lista) {
    const filas = await deps.lista(msg.lista === true ? undefined : msg.lista);
    r = filas.length ? { filas, total: filas.length, exacto: true } : null;
  }
  r = r || await deps.buscar(junto?.[2] || crudo, true);
  if (r.noCompara) return di("Ese producto todavía no lo investigo 🐾 Sigo el rastro de celulares, televisores, electrodomésticos, muebles, sommiers, parlantes y motos. ¿Buscás alguno de esos?", e, { resultado: "no lo comparamos" });
  if (r.vacio) {
    return di(persona.nueva ? "Contame qué querés comprar y salgo a olfatear las tiendas con Lupi, mi lupa."
      : '¿Qué investigamos hoy? Contame qué producto buscás, por ejemplo: "heladera Whirlpool" o "celular hasta 100 mil por mes".');
  }
  if (!r.filas.length) {
    if (/\b(envios?|enviar|delivery|flete|garantia|sucursal(es)?|horarios?)\b/.test(n)) return di("Eso no lo sé: yo solo comparo precios. Preguntale a la tienda antes de comprar. ¿Qué producto buscás?");
    return di(r.tope ? `No encontré el rastro por ${gs(r.tope.monto)}${r.tope.por === "cuota" ? " por mes" : " al contado"}. ¿Probamos con un poco más, o con otra marca?`
      : 'Esta vez no encontré el rastro 🐾 Yo investigo precios de celulares, electrodomésticos, muebles, sommiers y motos. Probá con la marca o el modelo, por ejemplo: "Samsung A17".', e, { resultado: "sin resultado" });
  }
  const directo = r.filas.length === 1 && r.exacto ? r.filas[0].id : null;
  const hayMas = r.total > r.filas.length;
  const encabezado = r.exacto ? (hayMas ? MUCHAS(r.total) : "Encontré estas pistas:") : "Justo eso no lo encontré, pero seguí el rastro y di con esto:";

  // Primero, a nombre de quién va el caso.
  if (!persona.registrada && !quien.nombre) {
    return di(`🐾 ${e.caso ? "Cambio el caso por este otro." : "¡Caso abierto!"} ¿A nombre de quién lo anoto?`, { ...quien, caso: directo ? { id: directo } : r.amplio ? { amplio: r.amplio, pal: r.pal } : { titulo: encabezado, hayMas, opciones: r.filas.map((f) => f.id) } });
  }
  if (r.amplio && !seguido) return di(`Para olfatear mejor, contame:\n\n*${PREGUNTAS[r.amplio].pregunta}*`, { ...quien, pregunta: { amplio: r.amplio, pal: r.pal }, tema: { pal: r.pal } }, { lista: preguntar(r.amplio) });
  const res = directo ? await mostrar(directo) : listar({ titulo: encabezado, hayMas, filas: r.filas, tema: r.tema });
  // Cada caso nuevo sale a olfatear, con su espera (Stefan, 29/12/2026). Si sigue con lo mismo ("hasta 200 mil"), contesta enseguida.
  return persona.otraCharla || msg.llega || !seguido ? { ...res, previo: `${saludo}${anuncio(persona, persona.nombre || quien.nombre)}` } : res;
}
