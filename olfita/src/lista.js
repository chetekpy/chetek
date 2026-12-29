// El anuncio de la lista de celulares: quien llega de ahí ve los mismos cinco de la foto, y las tiendas con su "sí".
// Son los nombres de la página. Los precios y las tiendas salen de la base: si cambian, la charla dice los del día.
export const ANUNCIO = "anuncio-lista";
export const CELULARES = ["Samsung A07 128GB", "Honor X5C 128GB", "Xiaomi REDMI 15C 128GB", "Samsung A17 128GB", "Xiaomi REDMI 15C 256GB"];

// Solo si no pidió otra cosa: "vengo del anuncio de la lista de celulares, busco Motorola" es una búsqueda.
export const pideLista = (origen, n) => origen === ANUNCIO && /^(hola |buenas )?(olfita )?celulares$/.test(n);

export async function leerLista(db) {
  const { results } = await db.prepare(`SELECT id, nombre, tiendas, detalle, resumen FROM productos WHERE categoria = 'celulares' AND nombre IN (${CELULARES.map(() => "?").join(",")})`).bind(...CELULARES).all();
  return CELULARES.map((nombre) => {
    const p = results.find((x) => x.nombre === nombre), c = p && /Cuota más baja[^:]*: (\d+ × Gs\. [\d.\u2060]+) en ([^\n]+)/.exec(p.detalle);
    return c && { id: p.id, nombre, tiendas: p.tiendas, cuota: c[1], donde: c[2].replace(/ y (?=h?i)/i, " e "), dia: /Precios del ([\d/]+)/.exec(p.resumen)?.[1] };
  }).filter(Boolean);
}
