// Quien elige o pide un producto de Electroban va al WhatsApp de ventas de esa tienda, en una línea (Stefan, 29/12/2026).
// La lista es la misma de la página (web/electroban.js). Con ELECTROBAN_WSP vacío todo sigue como antes.
import { PRODUCTOS, deVentas, chat } from "../../web/electroban.js";
import { palabras, SINONIMOS } from "./buscar.js";
import { normal, sinUnidades } from "./texto.js";

const TE_PASO = "Te paso con ventas de Electroban 🐾", BOTON = "Ir a Electroban";

const sueltas = (nombre) => sinUnidades(normal(nombre).replace(/\b([a-z]) (\d{1,3})\b/g, "$1$2").split(" ")).flatMap((p) => (SINONIMOS[p] ? [p, SINONIMOS[p]] : [p]));
const coincide = (p, t) => t === p || (p.length > 3 && !/\d/.test(p) && t.startsWith(p));

export function ventas(numero, db) {
  if (!numero) return null;
  const pasar = (id) => { const v = PRODUCTOS[id]; return v && { texto: `${TE_PASO}\n\n*${v[0]}*`, enlace: { t: BOTON, url: chat(numero, { nombre: v[0], codigo: v[1] }) } }; };
  return {
    pasar,
    // Todas las palabras tienen que estar en el nombre: "heladera electroban" no trae una plancha.
    buscar(texto) {
      const pedido = palabras(normal(texto).replace(/\belectroban\b/g, " "));
      return { pedido, ids: pedido.length ? Object.keys(PRODUCTOS).filter((id) => { const s = sueltas(PRODUCTOS[id][0]); return pedido.every((p) => s.some((t) => coincide(p, t))); }) : [] };
    },
    // Según la última lectura de precios de Chetek: un producto agotado no se deriva.
    agotado: async (id) => !!(await db.prepare("SELECT 1 AS si FROM productos WHERE enlaces LIKE ? LIMIT 1").bind(`%"Sin stock","https://www.electroban.com.py/producto/${id}/%`).first()),
    nombre: (id) => PRODUCTOS[id][0],
    // El botón de una comparación que va a esa tienda: mismo mensaje, con la línea al final.
    cambiar(m) {
      const v = m.enlace && !/sin stock/i.test(m.texto) && deVentas(m.enlace.url);
      return v ? { ...m, texto: m.texto.includes(TE_PASO) ? m.texto : `${m.texto}\n\n${TE_PASO}`, enlace: { t: BOTON, url: chat(numero, v) } } : m;
    },
  };
}
