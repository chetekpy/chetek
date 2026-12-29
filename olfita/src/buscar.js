import { normal, sinUnidades } from "./texto.js";

const RELLENO = new Set((
  "a al algo alguna alguno algun ahi aca and anda ando averiguar ayuda ayudame barata baratas barato baratos bien buen buena buenas buenos busca buscaba buscame buscando buscar buscas busco " +
  "cerca chetek comparame comparar comprar como con conseguir contado cual cuales cuanto cuanta cuantos cuesta cuestan cuota cuotas credito dame de decime del desde dia dias donde el ella en encontrar encuentro es esa ese eso esta estan estaba este esto estoy " +
  "favor financiado gracias gs guaranies gustaria hasta hay hola interesa la las le lo los mas me mejor menos mensual mensuales mes meses mi mil mis mostrame necesito nuevo nueva o ofertas oferta olfita pagar para pasame por podes podrias porfa precio precios puedo que queria quiero quisiera " +
  "sale salen saber se ser si sobre su sus tal tarde tardes noche noches te tenes tener tienda tiendas tiene tienen tienes tipo un una unas uno unos vale valen ver vos y ya yo costo costos economica economico economicos economicas acondicionado marca modelo"
).split(" "));

const SINONIMOS = {
  tv: "televisor", tele: "televisor", teles: "televisor", television: "televisor", televisiones: "televisor", smart: "televisor", smartv: "televisor", smarttv: "televisor",
  celu: "celular", celus: "celular", cel: "celular", telefono: "celular", telefonos: "celular", smartphone: "celular", selular: "celular",
  eladera: "heladera", eladeras: "heladera", refrigerador: "heladera", refrigeradora: "heladera", refri: "heladera",
  freezer: "congelador", frezer: "congelador", frizer: "congelador",
  lavarropa: "lavarropas", lavadora: "lavarropas", labarropa: "lavarropas", labarropas: "lavarropas",
  aires: "aire", split: "aire", colchon: "sommier", somier: "sommier", cama: "sommier", motocicleta: "moto", airfryer: "freidora",
  samsum: "samsung", samsumg: "samsung", sansung: "samsung", samgsung: "samsung", xaomi: "xiaomi", xiomi: "xiaomi", shaomi: "xiaomi",
  motorolla: "motorola", aifon: "iphone", ifone: "iphone", iphon: "iphone", wirpool: "whirlpool", whirpool: "whirlpool",
};
const CATEGORIA = {
  televisor: "televisores", celular: "celulares", heladera: "heladeras", congelador: "congeladores",
  lavarropas: "lavarropas", aire: "aires", sommier: "sommiers", moto: "motos",
};

const singular = (p) => (p.length > 4 && !/\d/.test(p) && p !== "lavarropas" ? p.replace(/([rlnd])es$/, "$1").replace(/([aeiou])s$/, "$1") : p);

// "hasta 150 mil por mes", "menos de 200.000", "cuotas de 150mil" -> tope en guaraníes.
export function tope(texto) {
  const t = String(texto).toLowerCase();
  const m = /(?:hasta|menos de|no m[aá]s de|m[aá]ximo(?: de)?|cuotas? de|pagar(?: unos)?)\s*(?:gs\.?\s*|₲\s*)?(\d{1,3}(?:[.,]\d{3})+|\d+)\s*(mil\b|k\b|millon(?:es)?\b)?/.exec(t);
  if (!m) return null;
  const monto = +m[1].replace(/[.,]/g, "") * (/^millon/.test(m[2] || "") ? 1e6 : m[2] ? 1000 : 1);
  if (monto < 10000) return null; // "hasta 50 pulgadas", "hasta 18 cuotas"
  const contado = /contado|efectivo/.test(t) || (monto > 1000000 && !/cuota|mes|mensual/.test(t));
  return { monto, por: contado ? "contado" : "cuota", frase: m[0] };
}

export function palabras(texto) {
  const lim = tope(texto);
  let t = String(texto).toLowerCase();
  if (lim) t = t.replace(lim.frase, " ");
  t = normal(t).replace(/\bbuenos aires\b/g, "").replace(/\bmoto (?=[ge] ?\d)/g, "motorola ")
    .replace(/\b\d+\s*(cuotas?|meses)\b/g, " ")
    .replace(/\b([a-z]{4,})(\d+)\b/g, "$1 $2")       // iphone15 -> iphone 15
    .replace(/\b([a-z]) (\d{1,3})\b/g, "$1$2");      // a 17 -> a17
  const lista = sinUnidades(t.split(/\s+/).filter(Boolean))
    .map((p) => SINONIMOS[p] || p).filter((p) => !RELLENO.has(p)).map(singular).map((p) => SINONIMOS[p] || p);
  return [...new Set(lista)].slice(0, 8);
}

// Un número o modelo se busca entero ("a1" no es "a17", "50" no es "500"); el resto, como en la web, en cualquier parte.
const patron = (p) => (/\d$/.test(p) ? `* ${p}[^0-9]*` : /\d/.test(p) ? `* ${p}*` : `*${p}*`);

async function consultar(db, pal, lim) {
  const cat = pal.map((p) => CATEGORIA[p]).find(Boolean);
  const intento = async (usarCat) => {
    const resto = usarCat ? pal.filter((p) => CATEGORIA[p] !== cat) : pal;
    const donde = resto.map(() => "pal_texto GLOB ?"), valores = resto.map(patron);
    const puntos = resto.map(() => "(pal_nombre GLOB ?)").join(" + ") || "NULL";
    if (usarCat) { donde.push("categoria = ?"); valores.push(cat); }
    if (lim) { donde.push(`${lim.por} <= ?`); valores.push(lim.monto); }
    const r = await db.prepare(
      `SELECT id, nombre, tiendas, gancho, pal_nombre, COUNT(*) OVER () AS total FROM productos
       WHERE ${donde.join(" AND ")} ORDER BY ${puntos} DESC, tiendas DESC, contado LIMIT 5`,
    ).bind(...valores, ...resto.map(patron)).all();
    return r.results;
  };
  const filas = cat ? await intento(true) : [];
  return filas.length ? filas : intento(false);
}

function resultado(filas, pal, lim, exacto) {
  // Si nombró el producto completo, va directo aunque haya otros parecidos.
  const justo = exacto && filas.find((f) => f.pal_nombre.trim().split(" ").every((p) => pal.includes(p) || pal.includes(singular(p)) || pal.includes(SINONIMOS[p])));
  return justo ? { filas: [justo], total: 1, exacto, tope: lim } : { filas, total: filas[0].total, exacto, tope: lim };
}

// interpretar: IA gratis, opcional. Solo devuelve palabras para buscar; si falla, se sigue sin ella.
export async function buscar(db, texto, interpretar) {
  const lim = tope(texto), pal = palabras(texto);
  if (!pal.length && !lim) return { filas: [], total: 0, vacio: true };
  const filas = await consultar(db, pal, lim);
  if (filas.length) return resultado(filas, pal, lim, true);
  if (!pal.length) return { filas: [], total: 0, tope: lim };

  const ia = interpretar ? await interpretar(texto).catch(() => null) : null;
  if (ia?.otro) return { filas: [], total: 0 };
  const p2 = ia?.busca ? palabras(ia.busca) : [];
  if (p2.length) {
    const f2 = await consultar(db, p2, lim);
    if (f2.length) return resultado(f2, p2, lim, false);
  }
  // Sin IA: lo que más se parece. Pesa más el modelo o tamaño, después el tipo de producto.
  const modelo = (p) => /[a-z]\d|\d[a-z]/.test(p);
  const peso = (p) => (modelo(p) ? 3 : CATEGORIA[p] ? 2 : 1);
  const suma = pal.map((p) => `${peso(p)} * (pal_texto GLOB ?)`).join(" + ");
  const { results: f3 } = await db.prepare(
    `SELECT id, nombre, tiendas, gancho, pal_nombre, ${suma} AS puntos FROM productos ${lim ? `WHERE ${lim.por} <= ?` : ""} ORDER BY puntos DESC, tiendas DESC, contado LIMIT 5`,
  ).bind(...pal.map(patron), ...(lim ? [lim.monto] : [])).all();
  const mejor = f3[0]?.puntos || 0;
  // Con una palabra suelta en común no alcanza ("play station 5" no es un ventilador "Play 5 aspas").
  const minimo = pal.some((p) => CATEGORIA[p]) ? 2 : pal.some(modelo) ? (pal.some((p) => !/\d/.test(p)) ? 1 : 2) : pal.some((p) => /\d/.test(p)) ? 3 : 2;
  if (mejor >= minimo) {
    const f4 = f3.filter((f) => f.puntos === mejor);
    return { filas: f4, total: f4.length, exacto: false, tope: lim };
  }
  return { filas: [], total: 0, tope: lim };
}

export const producto = (db, id) => db.prepare("SELECT id, nombre, categoria, tiendas, gancho, resumen, detalle FROM productos WHERE id = ?").bind(id).first();
