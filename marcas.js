// "La más barata de cada marca" (pedido de Stefan, 1/1/2027). Lo trae app.js y va arriba de la lista al elegir un tamaño.
// Cada pestaña compara un solo plazo, para no mezclar 12 con 18 cuotas. Sin registro: nada de contado, de tiendas ni de lo
// que está en una sola tienda; la foto nunca es la de la tienda que da el precio que se muestra.
const llano = (s) => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const POCAS = 6, MINIMO = 2;
const enPlazo = (o, n) => { const m = new RegExp(`(?:^|\\D)${n}x(\\d+)`).exec(o.planes); return m ? +m[1] : null; };

// El precio más bajo del producto en ese plazo (0: contado), solo de tiendas con stock y crédito propio.
function precio(p, n) {
  let mejor = null;
  for (const o of p.ofertas) {
    const monto = !n ? (o.vale ? o.contado : null) : o.valeCuota && !o.conTarjeta ? enPlazo(o, n) : null;
    if (monto && (!mejor || monto < mejor.monto)) mejor = { monto, p };
  }
  return mejor;
}
// Pantalla, definición y si es Smart: solo lo que dicen las tiendas; si no se ponen de acuerdo, no se dice.
const PANTALLAS = [["OLED", /\boled/], ["Mini LED", /mini ?-?led/], ["QNED", /\d*qned/], ["QLED", /\bqled/], ["NanoCell", /\bnano/]];
export function calidad(p) {
  const t = p.ofertas.map((o) => llano(o.titulo).replace(/hd ?play/g, ""));
  const c = new Set(t.map((x) => (/\b8k/.test(x) ? "8K" : /\b4k|\buhd|ultra ?hd/.test(x) ? "4K" : /\bfhd|full ?hd/.test(x) ? "Full HD" : /\bhd\b/.test(x) ? "HD" : "")).filter(Boolean));
  const pantalla = PANTALLAS.find(([, re]) => t.filter((x) => re.test(x)).length * 2 >= t.length);
  return [pantalla ? pantalla[0] : "", c.size === 1 ? [...c][0] : "", t.some((x) => /smart|google ?tv|android|roku|web ?os|vidaa|tizen/.test(x)) ? "Smart" : ""].filter(Boolean);
}
// ---- lo mismo con lo mismo ----
// Cada categoría dice cómo se nombra, su clase (el tipo, leído de los títulos de las tiendas) y lo que va debajo de la marca.
// clase: "" es que no se sabe, o que las tiendas no coinciden: ese producto no se compara, y se avisa cuántos son.
// null: no es lo que se compara (una vitrina, una motocarga, un combo): queda afuera sin aviso.
const titulos = (p) => p.ofertas.map((o) => llano(o.titulo));
const dice = (p, re) => titulos(p).some((t) => re.test(t));
const USADO = /reacond|\busad[ao]|outlet|\bcpo\b|\bswap\b|open ?box|caja abierta|refurb|seminuev/;
const usado = (p) => titulos(p).some((t) => USADO.test(t));
const una = (p, clases) => { const c = Object.keys(clases).filter((k) => dice(p, clases[k])); return c.length === 1 ? c[0] : ""; };
const si = (p, l) => l.filter(([, re]) => dice(p, re)).map(([n]) => n);
const SUPERIOR = /superior|\b(c ?\/? ?|carga )sup\b|\bc ?\/ ?s\b/;
const INVERTER = ["Inverter", /\binv(erter)?\b/];
const AFUERA = /vitrina|exhibidor|visi ?cooler|helados|\bisla\b|comercial/;
const EMPOTRAR = /empotr|encastr|embutir/;
const claseCocina = {
  // Una de mesa (sin horno) cuesta un tercio que una con horno: si no se sabe cuál es, no se compara.
  Cocina: (p) => { const c = una(p, { "a gas": /\bgas\b|\bglp\b/, "eléctricas": /electrica|vitro|induc/ }); if (!c) return "";
    return dice(p, /de mesa|sobremesa/) ? `De mesa, ${c}` : dice(p, EMPOTRAR) ? "" : dice(p, /horno|convencional|de pie|\b\d{2,3} ?(l|lts?|litros)\b|\b[5-9]0 ?x ?[5-9]0|\b[56] ?(h|hb|hornallas|bocas|quemadores)\b/) ? `Con horno, ${c}` : ""; },
  Anafe: (p) => { const ind = dice(p, /induc/), vit = dice(p, /vitro|infrarr/), gas = dice(p, /\bgas\b|\bglp\b/);
    return gas ? (ind || vit || dice(p, /electric/) ? "" : dice(p, /de mesa|sobremesa/) ? "A gas, de mesa" : dice(p, EMPOTRAR) ? "A gas, para empotrar" : "")
      : dice(p, /combinad|dual|mixt|\+/) ? "" : ind ? "De inducción" : vit ? "Vitrocerámicos o infrarrojos" : ""; },
  Horno: (p) => (dice(p, /\bgas\b/) ? "" : dice(p, EMPOTRAR) ? "Para empotrar" : dice(p, /electric/) ? "Eléctricos de mesa o sin aclarar" : ""),
  Microondas: (p) => (dice(p, EMPOTRAR) ? "Para empotrar" : "De mesa"),
  Campana: (p) => (dice(p, /\bisla\b/) ? "De isla" : dice(p, /purificador|depurador/) ? "Purificadores" : "De pared o sin aclarar"),
  Lavavajillas: () => "Lavavajillas",
};
const PLURAL = { Cocina: "Cocinas", Anafe: "Anafes", Horno: "Hornos", Microondas: "Microondas", Campana: "Campanas", Lavavajillas: "Lavavajillas" };
// La memoria RAM: "4/128GB", "4GB RAM", "128GB/4GB", "8+256GB".
function ram(p) {
  const v = new Set(titulos(p).map((t) => {
    const m = /\b(\d{1,2}) ?(?:gb)? ?(?:de )?ram\b|\bram (?:de )?(\d{1,2}) ?gb|\b(\d{1,2}) ?(?:gb)? ?(?:ram)? ?[/+] ?(?:32|64|128|256|512|1024) ?gb|\b(?:32|64|128|256|512) ?(?:gb)? ?[/+] ?(\d{1,2}) ?gb|\b(\d{1,2}) ?gb (?:32|64|128|256|512) ?gb/.exec(t);
    const n = m && +(m[1] || m[2] || m[3] || m[4] || m[5]);
    return [2, 3, 4, 6, 8, 12, 16, 18, 24].includes(n) ? n : 0;
  }).filter(Boolean));
  return v.size === 1 ? [...v][0] : 0;
}
const CATEGORIAS = {
  televisores: { que: () => "Teles", plazos: [18, 12], clase: () => "Teles", datos: calidad },
  heladeras: { que: () => "Heladeras", datos: (p) => si(p, [["1 puerta", /\b1 ?p(uerta)?\b/], ["2 puertas", /\b2 ?p(uertas?)?\b|duplex/], INVERTER]),
    clase: (p) => (dice(p, AFUERA) ? null : dice(p, /side|\bs\.?b\.?s\b|french|multi ?door|[34] ?puertas|cross ?door/) ? "Side by side y 3 o 4 puertas" : dice(p, /frigobar|mini ?bar/) ? "Frigobar"
      : una(p, { "Frío seco": /frio ?\/? ?seco|no ?frost|\bf ?\/? ?s(eco|inox)?\b|frost ?free/, "Frío húmedo": /humedo|\bf ?[/.]? ?h\b|defrost/ })) },
  congeladores: { que: () => "Congeladores", el: true, datos: (p) => si(p, [["Función dual", /\bdual\b/], INVERTER]),
    clase: (p) => (dice(p, AFUERA) ? null : una(p, { "Horizontales": /\bhoriz|cofre|\b[12] ?(t|tapas?)\b/, "Verticales": /\bvert(ical)?\b/ })) },
  lavarropas: { que: () => "Lavarropas", el: true, datos: (p) => si(p, [INVERTER]),
    clase: (p) => (dice(p, /lava ?-?(y ?)?-?seca|lavasec|lava ?\/ ?seca/) ? (dice(p, /\d ?(kgs?)? ?\/ ?\d/) ? "" : "Lavasecarropas") : dice(p, /^secarropa|^secadora|centrifugadora/) ? null
      : dice(p, /\bsemi|doble tanque|dos tanques|2 ?tanques|tanquin|super ?tank/) ? "Semiautomáticos"
      : dice(p, /frontal|\bc ?\/ ?f\b|front load/) ? (dice(p, SUPERIOR) ? "" : "Carga frontal") : dice(p, SUPERIOR) && dice(p, /automat|\baut\b/) ? "Carga superior, automáticos" : "") },
  aires: { que: () => "Aires acondicionados", el: true, datos: (p) => si(p, [["Frío y calor", /frio ?[/y-]? ?calor|\bf ?\/ ?c\b/], ["Solo frío", /solo frio/]]),
    nota: (c) => (c === "Split común" ? " Común: las tiendas no dicen que sea inverter." : ""),
    clase: (p) => (!/\baires?\b|acondicionad/.test(llano(p.nombre)) ? null : dice(p, /piso.?techo/) ? "Piso techo" : dice(p, /cassette|k7/) ? "Cassette" : dice(p, /ducto|central|multi ?split/) ? null : dice(p, /portatil/) ? "Portátiles" : dice(p, /ventana/) ? "De ventana"
      : dice(p, /split|hi ?-?wall|high wall/) ? (dice(p, /inverter|\binv\b/) ? "Split inverter" : "Split común") : "") },
  cocinas: { que: (tipo) => PLURAL[tipo] || "Cocinas", el: (tipo) => !/^(Cocina|Campana)$/.test(tipo), clase: (p, tipo) => (claseCocina[tipo] ? claseCocina[tipo](p) : ""), datos: (p) => si(p, [["Inox", /\binox/], ["Con grill", /\bgrill\b/]]) },
  sommiers: { que: () => "Sommiers y colchones", el: true, datos: (p) => si(p, [["Resortes", /resorte|spring|pocket/], ["Espuma", /espuma|\bd ?\d{2}\b/]]),
    clase: (p) => (dice(p, /combo|\baire\b|\btv\b|dormitorio|mesita|puff?|almohad|regalo/) ? null
      : una(p, { "Solo base": /^base\b(?!.*colchon)(?! ?\+)/, "Solo colchón": /^(?!.*(base|som+ier|juego|conjunto|cama|box)).*colchon/, "Sommier con cabecera": /(som+ier|base ?(\+|y|mas) ?colchon|cama).*(cabecera|respaldo)/, "Sommier": /^(?!base\b(?!.*colchon))(?!.*(cabecera|respaldo)).*(som+ier|base ?(\+|y|mas) ?colchon)/ })) },
  celulares: { que: () => "Celulares", el: true, datos: (p) => si(p, [["5G", /\b5g\b/]]), clase: (p) => { const r = ram(p); return r ? `${r} GB de RAM` : ""; } },
  motos: { que: () => "Motos", plazos: [30, 12], datos: (p) => si(p, [["Scooter", /scooter/], ["Trail", /trail|enduro|cross\b/]]), clase: (p) => (dice(p, /motocarga|cuatri|\batv\b|\butv\b|electric|transporter|triciclo/) ? null : "Motos") },
};
export const sirve = (cat, f) => !!CATEGORIAS[cat] && !!f.tam && f.tam !== "sin" && !f.marca;
// Los productos por clase, las más surtidas primero, y cuántos no dicen su tipo.
export function porClase(l, cat, ficha) {
  const c = new Map(); let sin = 0;
  for (const p of l) {
    if (!p.conStock || usado(p)) continue;
    const k = CATEGORIAS[cat].clase(p, ficha(p).tipo);
    if (k) (c.get(k) || c.set(k, []).get(k)).push(p); else if (k === "") sin++;
  }
  return { clases: [...c].sort((a, b) => b[1].length - a[1].length), sin };
}
// l: productos ya filtrados por tamaño. Devuelve, por plazo (0: contado), una fila por marca de menor a mayor, y las marcas
// sin precio en ese plazo. Sin registro (reg falso), las filas salen solo de lo que está en 2 o más tiendas, y `suma`
// son las marcas que de verdad aparecen al registrarse, por orden de letra: sin pistas de cuál es más barata.
export function porMarca(l, reg, ficha, plazos = [18, 12]) {
  const grupos = new Map(), letra = (a, b) => a.localeCompare(b, "es");
  for (const p of l) { const m = ficha(p).marca; if (m && p.conStock && !usado(p)) (grupos.get(m) || grupos.set(m, []).get(m)).push(p); }
  const mejor = (prods, n) => prods.map((p) => precio(p, n)).filter(Boolean).sort((a, b) => a.monto - b.monto)[0];
  return [...plazos, 0].map((n) => {
    const filas = [], suma = [], sin = [];
    for (const [marca, prods] of grupos) {
      const todas = mejor(prods, n), ve = reg ? todas : n ? mejor(prods.filter((p) => !p.unica), n) : null;
      // Si la cuota por su plazo da el contado o menos, sin registro lo delataría: esa marca queda con candado.
      if (ve && (reg || ve.monto * n > ve.p.desde)) filas.push({ marca, ...ve }); else if (todas) suma.push(marca); else sin.push(marca);
    }
    return { n, filas: filas.sort((a, b) => a.monto - b.monto || letra(a.marca, b.marca)), suma: suma.sort(letra), sin: sin.sort(letra) };
  });
}
// Sin registro, una foto que no sea de la tienda que da este precio.
export function foto(p, n, monto, reg) {
  if (reg) return p.imagenReg;
  const delatan = new Set(p.ofertas.filter((o) => enPlazo(o, n) === monto).map((o) => o.imagen));
  return p.fotos.find((f) => !delatan.has(f)) || "";
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// e: { n: plazo elegido, clase, todas: si se abrieron todas las filas }. "" si no hay al menos dos marcas para comparar.
export function panel(l, e, reg, { cat, ficha, gs, enlace, dibujo, enTiendas }) {
  const { que, datos, nota, el, plazos = [12, 18] } = CATEGORIAS[cat], { clases, sin } = porClase(l, cat, ficha);
  const sirven = clases.map(([clase, prods]) => { const t = porMarca(prods, reg, ficha, plazos); return { clase, t, hay: t.filter((y) => y.filas.length >= MINIMO) }; }).filter((c) => c.hay.length);
  const c = sirven.find((y) => y.clase === e.clase) || sirven[0];
  if (!c) return "";
  const { t, hay } = c, x = hay.find((y) => y.n === e.n) || hay[0], alContado = reg ? 0 : t.find((y) => !y.n).suma.length;
  const ver = e.todas ? x.filas : x.filas.slice(0, POCAS), base = x.filas[0].monto;
  const { tipo, medida } = ficha(x.filas[0].p), masc = typeof el === "function" ? el(tipo) : el;
  const fila = (f) => {
    const mas = f.monto - base, im = foto(f.p, x.n, f.monto, reg), tam = ficha(f.p).medida.exacta;
    return `<li><a href="${esc(enlace(f.p))}" data-id="${esc(f.p.id)}"><img src="${esc(im || dibujo(f.p))}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.onerror=null;this.src='${dibujo(f.p)}'">`
      + `<span class="m"><b>${esc(f.marca)}</b><small>${[...(tam ? [tam] : []), ...datos(f.p), enTiendas(f.p)].map(esc).join(" · ")}</small></span>`
      + `<span class="p"><b>${gs(f.monto)}</b><small>${mas ? `${gs(mas)} más` : x.n ? "La más baja" : "El más bajo"}</small></span></a></li>`;
  };
  const k = x.suma.length, candado = (texto, n) => `<button type="button" class="tap" data-registro="${n}">🔒 ${texto}, gratis con tu registro</button>`;
  const pie = (k ? candado(`${k} marca${k > 1 ? "s" : ""} más en ${x.n} cuotas`, x.n) + `<small>${x.suma.map(esc).join(", ")}.</small>`
    : alContado >= MINIMO ? candado(`Comparar ${alContado} marcas al contado`, 0) : "")
    // Las que no dan ese plazo no desaparecen: se dice cuáles son. Y lo que no dice su tipo, tampoco.
    + (x.sin.length ? `<small>${x.n ? `Sin precio publicado en ${x.n} cuotas` : "Sin contado a la vista"}: ${x.sin.map(esc).join(", ")}.</small>` : "")
    + (sin ? `<small>${sin === 1 ? "1 producto no dice bien su tipo y no entra" : `${sin} productos no dicen bien su tipo y no entran`} en la comparación.</small>` : "");
  const boton = (dato, v, texto, si) => `<button type="button" data-${dato}="${esc(v)}" aria-pressed="${si}">${esc(texto)}</button>`;
  return `<h3>${esc(que(tipo))} de ${esc(medida.texto[0].toLowerCase() + medida.texto.slice(1))}: ${masc ? "el más barato" : "la más barata"} de cada marca</h3>`
    + `<p class="sub">${x.n ? `Cuota por mes, todas en <b>${x.n} cuotas</b> con crédito de la tienda.` : "Precio al contado."}${reg ? "" : " Solo modelos que están en 2 o más tiendas."}${nota ? nota(c.clase) : ""}</p>`
    + (sirven.length > 1 ? `<div class="plazos clases" role="group" aria-label="Tipo">${sirven.map((y) => boton("clase", y.clase, y.clase, y === c)).join("")}</div>` : c.clase !== que(tipo) ? `<p class="sub"><b>${esc(c.clase)}.</b></p>` : "")
    + `<div class="plazos" role="group" aria-label="Comparar por">${hay.map((y) => boton("plazo", y.n, y.n ? `${y.n} cuotas` : "Contado", y === x)).join("")}${alContado >= MINIMO ? '<button type="button" data-registro="0">🔒 Contado</button>' : ""}</div>`
    + `<ol>${ver.map(fila).join("")}</ol>${x.filas.length > ver.length ? `<button type="button" class="mas-m" data-todas>Ver las ${x.filas.length} marcas</button>` : ""}${pie ? `<div class="notas">${pie}</div>` : ""}`;
}
