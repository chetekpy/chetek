import { normal, gs } from "./texto.js";

const CORREO = "chetekpy@gmail.com", WEB = "https://chetekcompara.com";
const NOMBRE = "[\\p{L}'´. ]{2,40}";
const NO_ES_NOMBRE = /\b(que|como|donde|cuanto|cual|tienen|tenes|tiene|hay|quiero|busco|pero|gracias|precio|ver|baja|y|por|si|no|para|acepto|aceptar|mandame|pasame|mostrame|decime|dale|ok|bueno|una|un|favor|porfa)\b/;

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

const celularLindo = (c) => `0${c.slice(3, 6)} ${c.slice(6, 9)} ${c.slice(9)}`;
const enTiendas = (n) => (n === 1 ? "en 1 tienda" : `en ${n} tiendas`);
const encontre = (p) => `Con Lupi encontré *${p.nombre}* ${enTiendas(p.tiendas)}${p.gancho ? `, *${p.gancho}*` : ""}.`;

const pedirPermiso = (p, celular) => `${encontre(p)}

${p.tiendas > 1 ? "Para mostrarte en cuáles" : "Para mostrarte en cuál y a qué precio"}, gratis, decime tu nombre y si aceptás que Chetek guarde tus datos y los productos que mirás, y que Chetek y su grupo te ofrezcan sus servicios a este número (${celularLindo(celular)}). Política: ${WEB}/privacidad

Respondé, por ejemplo: "Sí, soy Marta".`;

/**
 * Decide qué contestar.
 * msg: { tipo, texto }. persona: { celular, registrada, estado, nueva }. deps: { buscar(texto, conIA), producto(id) }.
 * Devuelve { texto, estado } y, según el caso: registrar {nombre, producto}, vista (producto), aviso (para la planilla), borrar, baja.
 */
export async function responder(msg, persona, deps) {
  const e = persona.estado || {}, saludo = persona.nueva ? "¡Hola! Soy Olfita 🐾 " : "";
  const di = (texto, estado = e, mas = {}) => ({ texto: saludo + texto, estado, ...mas });
  if (msg.tipo !== "text") return di("Por ahora solo puedo leer: escribime qué producto buscás y con Lupi te comparamos los precios.");
  const crudo = String(msg.texto || "").trim().slice(0, 500), n = normal(crudo);

  if (/^(baja|dar(me)? de baja|dame de baja|quiero (la |darme de )?baja|no me escriban mas|no me contacten mas)$/.test(n)) {
    return di("Listo: Chetek y su grupo no te van a contactar más. Si querés comparar un precio, escribime cuando quieras.", {}, { baja: true, aviso: "PIDIÓ BAJA: no contactar más" });
  }
  if (/\b(borr(ar|en|a|ame|enme)|elimin(ar|en|a)) (todos )?(mis|los) datos\b/.test(n)) {
    return di("Listo, borré tus datos de este chat y le avisé a Chetek para que borre el resto. Tarda como máximo 10 días hábiles.", {}, { borrar: true, aviso: "PIDIÓ BORRAR SUS DATOS" });
  }
  if (/\b(hablar|comunicarme|contactar(me)?) con (una |un |alguna |algun )?(persona|humano|alguien|asesor|encargado)\b|^(persona|humano|asesor)$/.test(n)) {
    return di(`Escribile a mi equipo a ${CORREO} y te contesta una persona. Si querés comparar un precio, acá estoy.`);
  }
  if (/\b(sos|eres|es|hablo con) (un |una |el |la )?(robot|bot|ia|inteligencia artificial|persona|humano|humana|maquina|real)\b/.test(n)) {
    return di(`Soy Olfita, la perrita de Chetek 🐾 Contesto sola, con ayuda de Lupi. Si querés hablar con una persona, escribí a ${CORREO}.`);
  }

  const mostrar = async (id) => {
    const p = await deps.producto(id);
    if (!p) return di("Se actualizaron los precios mientras charlábamos. Escribime de nuevo qué producto buscás.", {});
    if (persona.registrada) return di(`${p.detalle}\n\n¿Buscamos otra cosa?`, {}, { vista: p });
    // La planilla solo acepta celulares de Paraguay, igual que el formulario de la web.
    if (!/^5959\d{8}$/.test(persona.celular)) return di(`${encontre(p)} Por ahora muestro las tiendas solo a celulares de Paraguay.`, {});
    return di(pedirPermiso(p, persona.celular), { espera: true, producto: p.id });
  };

  if (e.espera && !persona.registrada) {
    const r = leerPermiso(crudo), nombre = r.nombre || e.nombre, si = r.si || e.si;
    if (r.no) return di(`Está bien, no guardo nada. Si después querés, podés mirar en ${WEB} 🐾`, {});
    if (r.si || r.nombre) {
      // Algo que parece un nombre puede ser otra búsqueda ("samsung"): se mira antes de tomarlo como nombre.
      const otra = r.nombre && !r.presenta ? await deps.buscar(r.nombre, false) : null;
      if (!(otra?.filas.length && otra.exacto)) {
        if (si && nombre) {
          const p = await deps.producto(e.producto);
          const cuerpo = p ? `${p.detalle}\n\n¿Buscamos otra cosa?` : "Ya está. Escribime de nuevo qué producto buscás y te muestro las tiendas.";
          return di(`¡Gracias, ${nombre}!\n\n${cuerpo}`, {}, { registrar: { nombre, producto: p ? p.nombre : "" } });
        }
        if (si) return di("¡Gracias! ¿Cómo te llamás?", { ...e, si: true });
        return di(`¡Hola, ${nombre}! Me falta tu permiso para guardar tus datos y mostrarte las tiendas. ¿Aceptás? Respondé "Sí" o "No".`, { ...e, nombre });
      }
    }
  }

  const eleccion = (/^(?:(?:el|la|opcion|numero|nro) )?([1-5])$/.exec(n) || /^(?:el |la )?(primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa])$/.exec(n) || [])[1];
  if (eleccion && e.opciones) {
    const i = /\d/.test(eleccion) ? +eleccion - 1 : ["pri", "seg", "ter", "cua", "qui"].indexOf(eleccion.slice(0, 3));
    return e.opciones[i] ? mostrar(e.opciones[i]) : di(`Elegí un número del 1 al ${e.opciones.length}, o escribime otro producto.`);
  }
  if (/^(muchas |mil )?gracias( olfita)?$|^(ok|okey|dale|listo|genial|perfecto|buenisimo)( gracias)?$/.test(n)) {
    return di("¡De nada! Cuando quieras comparar otro precio, escribime 🐾");
  }

  const r = await deps.buscar(crudo, true);
  if (r.vacio) {
    return di(persona.nueva ? "Contame qué estás buscando y con Lupi te comparamos los precios."
      : 'Contame qué producto buscás, por ejemplo: "heladera Whirlpool" o "celular hasta 100 mil por mes".');
  }
  if (!r.filas.length) {
    return di(r.tope ? `No encontré eso por ${gs(r.tope.monto)}${r.tope.por === "cuota" ? " por mes" : " al contado"}. ¿Probamos con un poco más, o con otra marca?`
      : 'No encontré eso. Yo comparo precios de celulares, electrodomésticos, muebles, sommiers y motos. Probá con la marca o el modelo, por ejemplo: "Samsung A17".');
  }
  if (r.filas.length === 1 && r.exacto) return mostrar(r.filas[0].id);
  const lista = r.filas.map((f, i) => `${i + 1}. ${f.nombre} · ${enTiendas(f.tiendas)}${f.gancho ? " · " + f.gancho : ""}`).join("\n");
  const hayMas = r.total > r.filas.length;
  const titulo = r.exacto ? (hayMas ? `Hay ${r.total}. Estos son los primeros:` : "Encontré estos:") : "No encontré justo eso. Lo más parecido:";
  return di(`${titulo}\n\n${lista}\n\nRespondé con el número${hayMas ? ", o decime la marca, el tamaño o cuánto querés pagar por mes" : ""}.`, { opciones: r.filas.map((f) => f.id) });
}
