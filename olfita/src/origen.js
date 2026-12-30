// De dónde vino la persona. WhatsApp no dice de qué red llega ni su usuario: se sabe por el mensaje ya escrito de cada enlace.
// Redes: "Hola Olfita, vengo de Instagram", "... de una historia de Facebook", "... de un grupo de Facebook".
// Botón de la página: el enlace a la política lleva ?ref= con el origen que la página ya conocía.
const VENGO = /[\s,.;]*\bvengo (?:de|desde|por)\s+(?:(una historia|la historia|un grupo|el perfil) (?:de|en) )?(instagram|facebook|tik ?tok|youtube|google)\b[\s,.;!]*/i;
// Anuncio: "Hola Olfita, vengo del anuncio de la lista de celulares". Se saca solo la presentación: "celulares" es lo que busca.
const ANUNCIO = /[\s,.;]*\bvengo del anuncio\b(?: de la lista de\b)?[\s,.;!]*/i;
const DE_LA_PAGINA = /acepto la pol[ií]tica de privacidad\b(?:\S*\s+\S*?\?ref=([a-z0-9_-]{1,30})(?![\w-]))?/i;

export function leerOrigen(texto) {
  const t = String(texto || ""), p = DE_LA_PAGINA.exec(t);
  if (p) return { texto: t, origen: "pagina" + (p[1] ? "-" + p[1].toLowerCase() : "") };
  if (ANUNCIO.test(t)) return { texto: t.replace(ANUNCIO, " ").trim(), origen: /lista de/i.test(t) ? "anuncio-lista" : "anuncio" };
  const v = VENGO.exec(t);
  if (!v) return { texto: t };
  const que = /historia/i.test(v[1] || "") ? "-historia" : /grupo/i.test(v[1] || "") ? "-grupo" : "";
  return { texto: t.replace(VENGO, " ").trim(), origen: v[2].toLowerCase().replace(" ", "") + que };
}
