// Arma la tabla de productos de Olfita con los mismos CSV y el mismo código que la web (web/datos.js): mismos precios,
// mismas tiendas y mismo orden.
// Uso: node olfita/armar_indice.mjs <carpeta con comparacion.csv, exclusivas.csv e info.json> <salida.sql>
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";
import { COLUMNAS, clave } from "./src/precios.js";
import { medida } from "./src/preguntas.js";
import { normal, sinUnidades, gs } from "./src/texto.js";

const LARGO_MAX = 3800; // WhatsApp corta en 4.096 caracteres; queda lugar para el saludo y el cierre.

export async function leerWeb(carpeta) {
  const leer = async (ruta) => {
    const txt = readFileSync(join(carpeta, ruta.split("/").pop()), "utf8");
    return {
      ok: true, headers: { get: () => (ruta.endsWith("json") ? "application/json" : "text/csv") },
      text: async () => txt, json: async () => JSON.parse(txt),
    };
  };
  const window = {}; // desde el 23/12, datos.js lee de a pedacitos y usa performance y MessageChannel
  vm.runInNewContext(readFileSync(new URL("../web/datos.js", import.meta.url), "utf8"), { window, fetch: leer, performance, MessageChannel, setTimeout });
  const { prods, unicas, fecha, atrasadas } = await window.ChetekDatos.cargarListas();
  const solas = await unicas;
  if (prods.length < 500 || !solas.length || !fecha) {
    throw new Error(`Datos incompletos: ${prods.length} comparables, ${solas.length} de una tienda, fecha ${fecha}`);
  }
  return { D: window.ChetekDatos, productos: [...prods, ...solas], fecha, atrasadas: atrasadas || {} };
}

const nCuotas = (o) => (/(\d+)\s*x/i.exec(o.cuota || "") || [])[1] || "";

// Lo que se ve sin registro, igual que en la web: nunca la tienda; si la vende una sola, tampoco el precio.
export function gancho(p) {
  if (p.unica) return "";
  // Si la única disponible publica solo cuotas (Tigo), hay cuota aunque no haya contado.
  if (!p.conStock && !p.cuotaGancho) return "sin stock por ahora";
  return p.cuotaGancho ? `desde ${p.cuotaGancho.n} × ${gs(p.cuotaGancho.monto)}` : `desde ${gs(p.desde)} al contado`;
}

const renglon = (o, D) => {
  const cuota = o.conTarjeta ? `${nCuotas(o)} cuotas sin intereses con tarjeta${o.bancos ? " " + D.listaO(o.bancos) : " de banco"}`
    : o.tieneCuotas ? o.cuota.replace(" x ", " × ") : "sin cuotas";
  return `*${o.tiendaNombre}*${o.sinStock ? " (sin stock)" : o.aviso ? ` (${o.aviso.toLowerCase()})` : ""}: ${o.sinContado ? "no publica el contado" : `${gs(o.contado)} contado`} · ${cuota}`;
};

// Si empatan varias tiendas, van todas, como en la web.
function dondeCuota(p) {
  const g = p.cuotaGancho, igual = `${g.n} x ${gs(g.monto)}`;
  const cuales = [...new Set(p.ofertas.filter((o) => o.valeCuota && !o.conTarjeta && o.cuota === igual).map((o) => o.tiendaNombre))];
  return cuales.length > 1 ? cuales.slice(0, -1).join(", ") + " y " + cuales.at(-1) : g.oferta.tiendaNombre;
}

// Como en la web: la tienda que quedó con precios de otro día, o cargada a mano, lleva su fecha.
function pie(ofertas, D, fecha, atrasadas) {
  const otroDia = [...new Map(ofertas.filter((o) => atrasadas[o.tienda]).map((o) => [o.tiendaNombre, atrasadas[o.tienda]]))]
    .map(([t, f]) => ` ${t}, al ${D.fechaLinda(f).slice(0, 5)}.`).join("");
  return `Precios del ${D.fechaLinda(fecha).slice(0, 5)}.${otroDia} Confirmalos en la tienda antes de comprar.`;
}

// El botón de WhatsApp lleva una sola dirección y hasta 20 letras.
const enlace = (o) => (o.url ? { t: `Ver en ${o.tiendaNombre}`.length <= 20 ? `Ver en ${o.tiendaNombre}` : "Ir a la tienda", url: o.url } : null);

// Lo que ve quien se registró, en uno o dos mensajes: la cuota más baja y el contado más barato, cada uno con su botón.
export function resumen(p, D, fecha, atrasadas = {}) {
  const g = p.unica ? null : p.cuotaGancho, c = p.conStock && !p.unica ? p.mejorContado : null, aviso = (o) => (o.aviso ? ` (${o.aviso.toLowerCase()})` : "");
  if (!g && !c) {
    const o = p.ofertas[0];
    return [{ texto: detalle(p, D, fecha, atrasadas), ...(p.unica && enlace(o) ? { enlace: enlace(o) } : {}) }];
  }
  const cuota = g && `Cuota más baja, con crédito de la tienda: *${g.n} × ${gs(g.monto)}* en *${dondeCuota(p)}*${aviso(g.oferta)}`;
  const contado = c && `Más barato al contado: *${gs(c.contado)}* en *${p.dondeContado}*${aviso(c)}`;
  const juntas = g && c && g.oferta === c;
  const partes = [];
  if (g && c && !juntas) partes.push({ texto: `*${p.nombre}*\n\n${cuota}`, enlace: enlace(g.oferta) }, { texto: contado, enlace: enlace(c) });
  else partes.push({ texto: [`*${p.nombre}*`, cuota, contado].filter(Boolean).join("\n\n"), enlace: enlace(c || g.oferta) });
  const fin = partes.at(-1), otras = p.ofertas.filter((o) => o !== g?.oferta && o !== c && !o.sinStock).slice(0, 3);
  if (otras.length) fin.texto += "\n\nTambién:\n" + otras.map((o) => `• ${renglon(o, D)}`).join("\n");
  fin.texto += `\n\nPara ver ${p.ofertas.length === 2 ? "las dos tiendas" : `las ${p.ofertas.length} tiendas`}, respondé *TODAS*.\n\n${pie([g?.oferta, c, ...otras].filter(Boolean), D, fecha, atrasadas)}`;
  return partes.map((x) => (x.enlace ? x : { texto: x.texto }));
}

// La comparación completa, ya escrita: solo se manda a quien se registró. Los enlaces van aparte, como botones.
export function detalle(p, D, fecha, atrasadas = {}) {
  const arriba = [`*${p.nombre}*`];
  if (!p.unica && p.cuotaGancho) {
    arriba.push(`Cuota más baja, con crédito de la tienda: ${p.cuotaGancho.n} × ${gs(p.cuotaGancho.monto)} en ${dondeCuota(p)}`);
  }
  if (!p.unica && !p.conStock && !p.cuotaGancho) arriba.push("Por ahora no hay stock en ninguna tienda.");
  else if (!p.unica && p.conStock) arriba.push(`Más barato al contado: ${gs(p.mejorContado.contado)} en ${p.dondeContado}`);
  const texto = [arriba.join("\n"), p.ofertas.map((o, i) => `${i + 1}. ${renglon(o, D)}`).join("\n"), pie(p.ofertas, D, fecha, atrasadas)].join("\n\n");
  if (texto.length > LARGO_MAX) throw new Error(`Comparación demasiado larga: ${p.nombre}`);
  return texto;
}

// Tienda, precio y dirección de cada oferta, para la lista que se toca en TODAS.
const enlaces = (p) => p.ofertas.map((o) => [o.tiendaNombre, o.sinStock ? "Sin stock" : o.sinContado ? o.cuota.replace(" x ", " × ") : `${gs(o.contado)} contado`, o.url || ""]);

const palabras = (s) => ` ${sinUnidades(normal(s).split(" ")).join(" ")} `;

// WhatsApp toma "3.138.000" por un teléfono y lo pinta de verde: un separador invisible después del primer punto lo evita.
const sinTelefono = (s) => s.replace(/(Gs\. \d+\.)(?=\d{3}\.\d{3})/g, "$1\u2060");

// Una fila por producto, en el orden de las columnas de la tabla productos.
export const armarFilas = ({ D, productos, fecha, atrasadas }) => productos.map((p) => [
  clave(p.categoria, p.id), p.nombre, p.categoria, p.ofertas.length, p.mejorContado.contado ?? null,
  p.cuotaGancho && !p.unica ? p.cuotaGancho.monto : null,
  gancho(p), sinTelefono(JSON.stringify(resumen(p, D, fecha, atrasadas))), sinTelefono(detalle(p, D, fecha, atrasadas)),
  JSON.stringify(enlaces(p)), medida(p.nombre, p.categoria), palabras(p.nombre), palabras(p.texto),
]);

export function armarSQL(datos) {
  const t = (v) => (v === null ? "NULL" : typeof v === "number" ? v : "'" + String(v).replace(/'/g, "''") + "'");
  const filas = armarFilas(datos).map((f) => `(${f.map(t).join(",")})`);
  const sql = [
    "DROP TABLE IF EXISTS productos_nuevos;",
    `CREATE TABLE productos_nuevos (${COLUMNAS}) WITHOUT ROWID;`,
  ];
  // D1 acepta hasta 100 KB por instrucción.
  let lote = [], largo = 0;
  const soltar = () => {
    if (lote.length) sql.push("INSERT INTO productos_nuevos VALUES\n" + lote.join(",\n") + ";");
    lote = []; largo = 0;
  };
  for (const f of filas) {
    const n = Buffer.byteLength(f) + 2;
    if (largo + n > 90000) soltar();
    lote.push(f); largo += n;
  }
  soltar();
  // Se cambia todo junto al final: mientras carga, Olfita sigue contestando con los precios anteriores.
  sql.push("DROP TABLE IF EXISTS productos;", "ALTER TABLE productos_nuevos RENAME TO productos;");
  return sql.join("\n") + "\n";
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const datos = await leerWeb(process.argv[2]);
  writeFileSync(process.argv[3], armarSQL(datos));
  console.log(`${datos.productos.length} productos, precios del ${datos.fecha}`);
}
