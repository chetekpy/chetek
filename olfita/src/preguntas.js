// Lo que Olfita pregunta cuando el pedido es muy amplio ("busco una heladera"). La medida sale del nombre del producto.
// Rangos: [desde, hasta, texto]. El texto entra en 24 caracteres (límite de WhatsApp).
const MAX = 999999;
export const PREGUNTAS = {
  heladeras: { medida: /(\d+(?:\.\d+)?) ?L\b/i, unidad: "litros", pregunta: "¿De qué tamaño buscás la heladera?", boton: "Elegir tamaño",
    rangos: [[0, 250, "Chica, hasta 250 L"], [251, 350, "Mediana, 251 a 350 L"], [351, 450, "Grande, 351 a 450 L"], [451, MAX, "Muy grande, más de 450 L"]] },
  congeladores: { medida: /(\d+(?:\.\d+)?) ?L\b/i, unidad: "litros", pregunta: "¿De qué tamaño buscás el congelador?", boton: "Elegir tamaño",
    rangos: [[0, 150, "Chico, hasta 150 L"], [151, 250, "Mediano, 151 a 250 L"], [251, 400, "Grande, 251 a 400 L"], [401, MAX, "Muy grande, más de 400 L"]] },
  televisores: { medida: /(\d+) ?"/, unidad: "pulgadas", pregunta: "¿De cuántas pulgadas buscás la tele?", boton: "Elegir pulgadas",
    rangos: [[0, 32, "Hasta 32 pulgadas"], [33, 43, "40 a 43 pulgadas"], [44, 55, "50 a 55 pulgadas"], [56, 65, "58 a 65 pulgadas"], [66, MAX, "70 pulgadas o más"]] },
  lavarropas: { medida: /(\d+(?:\.\d+)?) ?kg\b/i, unidad: "kg", pregunta: "¿Para cuántos kilos de ropa?", boton: "Elegir kilos",
    rangos: [[0, 8, "Hasta 8 kg"], [8.1, 11, "9 a 11 kg"], [11.1, 15, "12 a 15 kg"], [15.1, MAX, "16 kg o más"]] },
  aires: { medida: /(\d+(?:\.\d{3})?) ?BTU/i, unidad: "btu", pregunta: "¿De cuántos BTU buscás el aire?", boton: "Elegir BTU",
    rangos: [[0, 12000, "Hasta 12.000 BTU"], [12001, 18000, "18.000 BTU"], [18001, 24000, "24.000 BTU"], [24001, MAX, "30.000 BTU o más"]] },
  motos: { medida: /(\d+) ?cc\b/i, unidad: "cc", pregunta: "¿De qué cilindrada buscás la moto?", boton: "Elegir cilindrada",
    rangos: [[0, 110, "Hasta 110 cc"], [111, 150, "125 a 150 cc"], [151, MAX, "Más de 150 cc"]] },
  sommiers: { medida: /\b0?(\d{2,3})x\d{3}/i, unidad: "cm", pregunta: "¿De qué ancho buscás el sommier?", boton: "Elegir ancho",
    rangos: [[0, 100, "Hasta 1 metro"], [101, 120, "1,20 m"], [121, 140, "1,40 m"], [141, 160, "1,60 m"], [161, MAX, "1,80 m o más"]] },
  celulares: { por: "cuota", pregunta: "¿Cuánto querés pagar por mes, más o menos?", boton: "Elegir cuota",
    rangos: [[0, 100000, "Hasta Gs. 100.000"], [100001, 200000, "Gs. 100.000 a 200.000"], [200001, 350000, "Gs. 200.000 a 350.000"], [350001, 99999999, "Más de Gs. 350.000"]] },
};

export function medida(nombre, categoria) {
  const m = PREGUNTAS[categoria]?.medida?.exec(nombre);
  return m ? +(categoria === "aires" ? m[1].replace(".", "") : m[1]) || null : null;
}

// "chica", "mediana", "grande": sirve para quien contesta escribiendo en vez de tocar.
function porTamano(t, rangos) {
  if (/\b(muy grande|enorme|gigante)\b/.test(t)) return rangos.at(-1);
  if (/\b(chic[oa]|chiquit[oa]|pequen[oa]|barat[oa]|economic[oa])\b/.test(t)) return rangos[0];
  if (/\bmedian[oa]\b/.test(t)) return rangos[1];
  return /\bgrande\b/.test(t) ? rangos.at(-2) : null;
}

// La respuesta a la pregunta: { rango } si eligió o dijo un tamaño, { agrega } si dio un número u otra pista, { todo } si no sabe.
export function leerRespuesta(crudo, n, categoria) {
  const p = PREGUNTAS[categoria], tocado = /^r:(\d+|todo)$/.exec(crudo);
  if (tocado) return tocado[1] === "todo" || !p.rangos[tocado[1]] ? { todo: true } : { rango: p.rangos[tocado[1]] };
  if (/^(no se|nose|ni idea|cualquiera|todas?|todos|da igual|me da igual|no importa|mostrame( todo| todas)?|no estoy segur[oa])$/.test(n)) return { todo: true };
  const rango = porTamano(n, p.rangos);
  if (rango) return { rango };
  const solo = /^(?:de |unos |unas |como |mas o menos )*(\d[\d.,]*)( mil)?( (?:litros?|lts?|l|pulgadas?|kg|kilos?|btu|cc|cm|metros?|m))?$/.exec(String(crudo).trim().toLowerCase().replace(/["”]$/, ""));
  if (!solo) return { agrega: crudo };
  let v = +solo[1].replace(/[.,](?=\d{3}\b)/g, "").replace(",", ".") * (solo[2] ? 1000 : 1);
  // "2" es el segundo renglón de la lista. En kilos y en ancho no: hay lavarropas de 4 kg y sommiers de 2 metros.
  if (!solo[2] && !solo[3] && Number.isInteger(v) && v > 0 && v <= p.rangos.length + 1 && !["kg", "cm"].includes(p.unidad)) return v > p.rangos.length ? { todo: true } : { rango: p.rangos[v - 1] };
  if (categoria === "sommiers" && v < 3) v = Math.round(v * 100);
  if (p.por === "cuota") return { rango: [0, v < 1000 ? v * 1000 : v] };
  if (categoria === "aires" && v < 100) v *= 1000;
  // Litros: casi nadie sabe el número justo, se busca cerca. Lo demás, el número y si no hay, su grupo.
  return p.unidad === "litros" ? { rango: [v * 0.88, v * 1.12] } : { rango: [v, v], grupo: p.rangos.find(([a, b]) => v >= a && v <= b) };
}
