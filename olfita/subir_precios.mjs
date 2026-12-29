// Manda los precios nuevos a Olfita desde GitHub Actions. Uso: node olfita/subir_precios.mjs <carpeta con los CSV> <dirección de Olfita>
import { fileURLToPath } from "node:url";
import { armarFilas, leerWeb } from "./armar_indice.mjs";

// Lotes de hasta 350 KB: con 700, la firma y la carga llegaban al límite gratis de 10 ms.
export function lotes(filas, tope = 350000) {
  const salida = [];
  let lote = [], largo = 0;
  for (const f of filas) {
    const j = JSON.stringify(f), n = Buffer.byteLength(j) + 1;
    if (lote.length && largo + n > tope) { salida.push(`[${lote.join(",")}]`); lote = []; largo = 0; }
    lote.push(j); largo += n;
  }
  if (lote.length) salida.push(`[${lote.join(",")}]`);
  return salida;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [, , carpeta, direccion] = process.argv;
  const datos = await leerWeb(carpeta), filas = armarFilas(datos);
  const mandar = async (consulta, body) => {
    // GitHub da una firma que dura pocos minutos: se pide una por envío.
    const t = await fetch(`${process.env.ACTIONS_ID_TOKEN_REQUEST_URL}&audience=olfita`, { headers: { Authorization: `Bearer ${process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN}` } });
    const { value } = await t.json();
    const r = await fetch(`${direccion}/precios?${consulta}`, { method: "POST", headers: { Authorization: `Bearer ${value}` }, body });
    const texto = await r.text();
    if (!r.ok) throw new Error(`${consulta}: ${r.status} ${texto.slice(0, 200)}`);
    return texto;
  };
  await mandar("paso=inicio");
  for (const l of lotes(filas)) await mandar("paso=lote", l);
  console.log(`${await mandar(`paso=fin&filas=${filas.length}`)}, precios del ${datos.fecha}`);
}
