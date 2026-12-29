// Quien elige o pide un producto de Electroban va al WhatsApp de ventas de esa tienda, en una línea (Stefan, 29/12/2026).
// La lista es la misma de la página (web/electroban.js). Con ELECTROBAN_WSP vacío todo sigue como antes.
import { PRODUCTOS, ENLACES, deVentas, chat } from "../../web/electroban.js";
import { palabras, SINONIMOS } from "./buscar.js";
import { normal, sinUnidades } from "./texto.js";

const TE_PASO = "Te paso con ventas de Electroban 🐾", BOTON = "Ir a Electroban";

const miles = (s) => s.replace(/(\d)\.(\d{3})(?!\d)/g, "$1$2"); // 18.000 -> 18000
const sueltas = (nombre) => sinUnidades(normal(miles(nombre)).replace(/\b([a-z]{4,})(\d+)\b/g, "$1 $2").replace(/\b([a-z]) (\d{1,3})\b/g, "$1$2").split(" ")).flatMap((p) => (SINONIMOS[p] ? [p, SINONIMOS[p]] : [p]));
const PARTES = {}; // se arma la primera vez que alguien nombra la tienda
const coincide = (p, t) => t === p || (p.length > 2 && !/\d/.test(p) && t.startsWith(p));

export function ventas(numero, db) {
  if (!numero) return null;
  const pasar = (id) => { const nombre = PRODUCTOS[id]; return nombre && { texto: `${TE_PASO}\n\n*${nombre}*`, enlace: { t: BOTON, url: chat(numero, { nombre, codigo: id }) } }; };
  return {
    pasar,
    // Todas las palabras tienen que estar en el nombre: "heladera electroban" no trae una plancha.
    buscar(texto) {
      const pedido = palabras(normal(miles(texto)).replace(/\belectroban\b/g, " "));
      const partes = (id) => (PARTES[id] = PARTES[id] || sueltas(PRODUCTOS[id]));
      const ids = pedido.length ? Object.keys(PRODUCTOS).filter((id) => pedido.every((p) => partes(id).some((t) => coincide(p, t)))) : [];
      // "tele 50": primero es una tele; el soporte para tele queda solo si no hay ninguna.
      const son = ids.filter((id) => partes(id).slice(0, SINONIMOS[partes(id)[0]] ? 2 : 1).some((t) => pedido.some((p) => coincide(p, t))));
      return { pedido, ids: son.length ? son : ids };
    },
    // Según la última lectura de precios de Chetek: un producto agotado no se deriva.
    agotado: async (codigo) => {
      const id = Object.keys(ENLACES).find((x) => ENLACES[x] === codigo);
      if (!id) return false;
      // instr y no LIKE: D1 acepta patrones de hasta 50 letras. Si la consulta falla, se deriva igual.
      return !!(await db.prepare("SELECT 1 AS si FROM productos WHERE instr(enlaces, ?) > 0 LIMIT 1").bind(`"Sin stock","https://www.electroban.com.py/producto/${id}/`).first().catch(() => null));
    },
    nombre: (id) => PRODUCTOS[id],
    // El botón de una comparación que va a esa tienda: mismo mensaje, con la línea al final.
    cambiar(m) {
      const v = m.enlace && !/sin stock/i.test(m.texto) && deVentas(m.enlace.url);
      return v ? { ...m, texto: m.texto.includes(TE_PASO) ? m.texto : `${m.texto}\n\n${TE_PASO}`, enlace: { t: BOTON, url: chat(numero, v) } } : m;
    },
  };
}
