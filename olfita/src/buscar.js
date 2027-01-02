import { EN_CATEGORIA, limites } from "./precios.js";
import { PREGUNTAS } from "./preguntas.js";
import { normal, sinUnidades } from "./texto.js";

const RELLENO = new Set((
  "a al algo alguna alguno algun ahi aca and anda ando averiguar ayuda ayudame barata baratas barato baratos bien buen buena buenas buenos busca buscaba buscame buscando buscar buscas busco " +
  "cerca chetek comparame comparar comprar como con conseguir contado cual cuales cuanto cuanta cuantos cuesta cuestan cuota cuotas credito dame de decime del desde dia dias donde el ella en encontrar encuentro es esa ese eso esta estan estaba este esto estoy " +
  "favor financiado gracias gs guaranies gustaria hasta hay hola interesa la las le lo los mas me mejor menos mensual mensuales mes meses mi mil mis mostrame necesito no nuevo nueva o ofertas oferta olfita otra otras otro otros pagar para pasame por podes podrias porfa precio precios puedo que queria quiero quisiera " +
  "sale salen saber se ser si sobre su sus tal tarde tardes noche noches te tenes tener tienda tiendas tiene tienen tienes tipo un una unas uno unos vale valen ver vos y ya yo costo costos economica economico economicos economicas acondicionado marca modelo foto fotos jugar juegos estudiar trabajar regalo regalar casa"
).split(" "));

export const SINONIMOS = {
  tv: "televisor", tele: "televisor", teles: "televisor", television: "televisor", televisiones: "televisor", smart: "televisor", smartv: "televisor", smarttv: "televisor",
  celu: "celular", celus: "celular", cel: "celular", telefono: "celular", telefonos: "celular", smartphone: "celular", selular: "celular",
  eladera: "heladera", eladeras: "heladera", refrigerador: "heladera", refrigeradora: "heladera", refri: "heladera",
  freezer: "congelador", frezer: "congelador", frizer: "congelador",
  lavarropa: "lavarropas", lavadora: "lavarropas", labarropa: "lavarropas", labarropas: "lavarropas",
  aires: "aire", split: "aire", colchon: "sommier", somier: "sommier", cama: "sommier", motocicleta: "moto", airfryer: "freidora",
  samsum: "samsung", samsumg: "samsung", sansung: "samsung", samgsung: "samsung", xaomi: "xiaomi", xiomi: "xiaomi", shaomi: "xiaomi",
  motorolla: "motorola", aifon: "iphone", ifone: "iphone", iphon: "iphone", wirpool: "whirlpool", whirpool: "whirlpool",
};
export const CATEGORIA = {
  televisor: "televisores", celular: "celulares", heladera: "heladeras", congelador: "congeladores",
  lavarropas: "lavarropas", aire: "aires", sommier: "sommiers", moto: "motos",
};

// Marcas y productos que la gente escribe con errores. Se usa solo cuando lo escrito no dio nada: "wirlpol" -> "whirlpool".
const MARCAS = ("samsung xiaomi motorola iphone whirlpool electrolux tokyo midea mueller britania philips panasonic mondial tramontina hisense goodweather " +
  "oster moulinex philco consumer aiwa bosch sony kolke honor realme huawei mabe westinghouse karcher kenton oukitel redmi beko braun arno midas superspuma atlas infinix").split(" ");
const CONOCIDAS = [...MARCAS, ...("heladera lavarropas televisor celular congelador sommier licuadora freidora microondas ventilador aspiradora cafetera batidora parlante auricular ropero colchon " +
  "sofa cocina horno plancha hervidora sandwichera tostadora mixer procesadora escritorio sillon comedor secarropas lavavajillas exprimidor climatizador").split(" ")];
// Cuántas letras hay que cambiar, sacar, poner o cruzar para pasar de una a otra. Corta apenas supera el tope.
export function distancia(a, b, tope) {
  if (Math.abs(a.length - b.length) > tope) return tope + 1;
  let antes = [], fila = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const nueva = [i];
    for (let j = 1; j <= b.length; j++) {
      nueva[j] = Math.min(fila[j] + 1, nueva[j - 1] + 1, fila[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) nueva[j] = Math.min(nueva[j], antes[j - 2] + 1);
    }
    if (Math.min(...nueva) > tope) return tope + 1;
    antes = fila; fila = nueva;
  }
  return fila[b.length];
}
export function corregir(pal) {
  return pal.map((p) => {
    if (p.length < 5 || /\d/.test(p) || CONOCIDAS.includes(p)) return p;
    const tope = p.length >= 7 ? 2 : 1;
    let mejor = p, d = tope + 1;
    for (const c of CONOCIDAS) { const x = distancia(p, c, tope); if (x < d) { d = x; mejor = c; } }
    return mejor;
  });
}

// Lo que la página no compara. Sin esto, "notebook" mostraba un rack para notebook.
const NO_HAY = /^(notebooks?|laptops?|computadoras?|compu|pc|impresoras?|monitor(es)?|tablets?|ipads?|bicicletas?|relojes|reloj|smartwatch|camaras?|consolas?|playstation|play|ps[345]|xbox|nintendo|perfumes?|zapatos?|zapatillas?|championes?|ropa|cubiertas?|autos?|camionetas?|casas?|terrenos?|fundas?|cargador(es)?|drones?|libros?|juguetes?)$/;
export const noCompara = (pal) => pal.length > 0 && NO_HAY.test(pal[0]);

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
    .map((p) => (SINONIMOS[p] || p).slice(0, 40)).filter((p) => !RELLENO.has(p)) /* D1 no acepta patrones de más de 50 letras */.map(singular).map((p) => SINONIMOS[p] || p);
  return [...new Set(lista)].slice(0, 8);
}

// Un número o modelo se busca entero ("a1" no es "a17", "50" no es "500"); el resto, como en la web, en cualquier parte.
const patron = (p) => (/\d$/.test(p) ? `* ${p}[^0-9]*` : /\d/.test(p) ? `* ${p}*` : `*${p}*`);

// rango: [desde, hasta] de la medida (litros, pulgadas…) o de la cuota, según la categoría.
async function consultar(db, pal, lim, rango) {
  const cat = pal.map((p) => CATEGORIA[p]).find(Boolean);
  const intento = async (usarCat) => {
    const resto = usarCat ? pal.filter((p) => CATEGORIA[p] !== cat || p === "aire") : pal;
    const donde = resto.map(() => "pal_texto GLOB ?"), valores = resto.map(patron);
    const puntos = resto.map(() => "(pal_nombre GLOB ?)").join(" + ") || "NULL";
    // "mesa" es primero una mesa y después un ventilador de mesa.
    const empieza = resto.length && !MARCAS.includes(resto[0]) ? "(pal_nombre GLOB ?)" : "1 = 1", primera = empieza !== "1 = 1" ? [` ${resto[0]}*`] : [];
    if (usarCat) { donde.push(EN_CATEGORIA); valores.push(...limites(cat)); }
    if (lim) { donde.push(`${lim.por} <= ?`); valores.push(lim.monto); }
    if (rango && cat) { donde.push(`${PREGUNTAS[cat].por || "medida"} BETWEEN ? AND ?`); valores.push(rango[0], rango[1]); }
    const r = await db.prepare(
      `SELECT id, nombre, tiendas, gancho, pal_nombre, COUNT(*) OVER () AS total FROM productos
       WHERE ${donde.join(" AND ")} ORDER BY ${puntos} DESC, ${empieza} DESC, tiendas DESC, contado LIMIT 5`,
    ).bind(...valores, ...resto.map(patron), ...primera).all();
    return r.results;
  };
  const filas = cat ? await intento(true) : [];
  return filas.length || (rango && cat) ? filas : intento(false);
}

function resultado(filas, pal, lim, exacto) {
  // Si nombró el producto completo, va directo aunque haya otros parecidos.
  const justo = exacto && filas.find((f) => f.pal_nombre.trim().split(" ").every((p) => pal.includes(p) || pal.includes(singular(p)) || pal.includes(SINONIMOS[p])));
  return justo ? { filas: [justo], total: 1, exacto, tope: lim } : { filas, total: filas[0].total, exacto, tope: lim };
}

// Solo lo que está escrito igual, sin corregir ni aproximar: alcanza para saber si un nombre es también un producto.
export async function exacta(db, texto) {
  const lim = tope(texto), pal = palabras(texto);
  return (!pal.length && !lim) || noCompara(pal) ? [] : consultar(db, pal, lim);
}

// interpretar: IA gratis, opcional. Solo devuelve palabras para buscar; si falla, se sigue sin ella.
export async function buscar(db, texto, interpretar, rango, corregidas) {
  const lim = tope(texto), pal = corregidas || palabras(texto);
  if (!pal.length && !lim) return { filas: [], total: 0, vacio: true };
  if (noCompara(pal)) return { filas: [], total: 0, tope: lim, noCompara: true };
  const categoria = pal.map((p) => CATEGORIA[p]).find(Boolean);
  let filas = await consultar(db, pal, lim, rango);
  // "heladera de 330 litros": si no hay una justo de esa medida, las que están cerca.
  const litros = !filas.length && !rango && /litros/.test(PREGUNTAS[categoria]?.unidad) && /(\d{2,3})\s*(?:l|lts?|litros?)\b/i.exec(texto);
  if (litros) filas = await consultar(db, pal.filter((p) => p !== litros[1] && p !== litros[1] + "l"), lim, [litros[1] * 0.88, litros[1] * 1.12]);
  if (filas.length) {
    // Pedido amplio: tipo de producto sin medida, sin modelo y sin monto. Conviene preguntar antes de mostrar.
    const amplio = categoria && PREGUNTAS[categoria] && !rango && !lim && filas[0].total > 5 && !pal.some((p) => /\d/.test(p));
    return { ...resultado(filas, pal, lim, true), tema: categoria && { pal: pal.join(" "), rango }, ...(amplio ? { amplio: categoria, pal: pal.join(" ") } : {}) };
  }
  const bien = corregidas ? pal : palabras(corregir(pal).join(" "));
  if (bien.join(" ") !== pal.join(" ")) {
    const r = await buscar(db, texto, null, rango, bien);
    if (r.filas.length && r.exacto) return { ...r, corregido: true };
  }
  if (rango) return { filas: [], total: 0, tope: lim };
  if (!pal.length || (lim && categoria && pal.length === 1)) return { filas: [], total: 0, tope: lim };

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
    return { filas: f4, total: f4.length, exacto: false, tope: lim, ...(categoria ? { tema: { pal: pal.find((p) => CATEGORIA[p]) } } : {}) };
  }
  return { filas: [], total: 0, tope: lim };
}

export async function producto(db, id) {
  const p = await db.prepare("SELECT id, nombre, categoria, tiendas, gancho, resumen, detalle, enlaces FROM productos WHERE id = ?").bind(id).first();
  return p && { ...p, resumen: JSON.parse(p.resumen), enlaces: JSON.parse(p.enlaces) };
}
