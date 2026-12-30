// Limpieza de palabras. La usan igual el índice (armar_indice.mjs) y la búsqueda, para que coincidan.
export const normal = (s) => String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
  .replace(/[^a-z0-9]+/g, " ").trim();

const UNIDADES = "gb|tb|kgs?|lts?|l|litros?|kilos?|pulgadas?|pulg|btus?|cm|w|watts";
const SOLO_UNIDAD = new RegExp(`^(${UNIDADES})$`);
const CON_UNIDAD = new RegExp(`^(\\d+)(${UNIDADES})$`);

// "128gb" -> "128", "50 pulgadas" -> "50": así da igual cómo lo escribió cada tienda.
export const sinUnidades = (palabras) => palabras.map((p) => (CON_UNIDAD.exec(p) || [p, p])[1])
  .filter((p, i) => !(SOLO_UNIDAD.test(p) && /^\d+$/.test(palabras[i - 1] || "")));

export const gs = (n) => "Gs. " + String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");

// Las siglas, en mayúscula: la lista de precios trae "TV Lg", "Tcl". Solo para lo que se lee, no para lo que se busca.
export const siglas = (t) => t.replace(/\b(Lg|Tcl|Jvc|Jbl|Hp|Aoc|Qcy|Vcp|Ftx|Msi|Led|Tv|Usb)\b/g, (x) => x.toUpperCase()).replace(/ y (?=\*?(?:I|Hi))/g, " e ");
