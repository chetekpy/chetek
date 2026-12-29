// El anuncio de la lista de celulares: quien llega de ahí ve los mismos cinco de la foto, y las tiendas con su "sí".
// Son los nombres de la página. Los precios y las tiendas salen de la base: si cambian, la charla dice los del día.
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
  const { results } = await db.prepare(`SELECT id, nombre, tiendas, detalle, resumen FROM productos WHERE categoria = 'celulares' AND nombre IN (${pedidos.map(() => "?").join(",")})`).bind(...pedidos).all();
  return pedidos.map((nombre) => {
    const p = results.find((x) => x.nombre === nombre), c = p && /Cuota más baja[^:]*: (\d+ × Gs\. [\d.\u2060]+) en ([^\n]+)/.exec(p.detalle);
    return c && { id: p.id, nombre, tiendas: p.tiendas, cuota: c[1], donde: c[2], dia: /Precios del ([\d/]+)/.exec(p.resumen)?.[1] };
  }).filter(Boolean);
}
