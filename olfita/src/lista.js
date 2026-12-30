// El anuncio de la lista de celulares: quien llega de ahí investiga el que eligió, o los mismos cinco de la foto.
// Son los nombres de la página. Los precios y las tiendas salen de la base: si cambian, la charla dice los del día.
import { EN_CATEGORIA, limites } from "./precios.js";
import { normal } from "./texto.js";

export const ANUNCIO = "anuncio-lista";
export const CELULARES = ["Samsung A07 128GB", "Honor X5C 128GB", "Xiaomi REDMI 15C 128GB", "Samsung A17 128GB", "Xiaomi REDMI 15C 256GB"];

// true: los cinco. Un nombre: el que tocó en chetekcompara.com/lista. Si pidió otra cosa ("busco Motorola"), es una búsqueda.
export function pideLista(origen, n) {
  const m = origen === ANUNCIO && /^(?:hola |buenas )?(?:olfita )?celulares(?: me interesa (?:el |la )?(.+))?$/.exec(n);
  return m && (m[1] ? CELULARES.find((c) => normal(c) === m[1] || normal(c) === `xiaomi ${m[1]}`) : true);
}

export async function leerLista(db, solo) {
  const pedidos = solo ? [solo] : CELULARES;
  const { results } = await db.prepare(`SELECT id, nombre, tiendas, gancho FROM productos WHERE ${EN_CATEGORIA} AND nombre IN (${pedidos.map(() => "?").join(",")})`).bind(...limites("celulares"), ...pedidos).all();
  return pedidos.map((nombre) => results.find((p) => p.nombre === nombre)).filter(Boolean);
}
