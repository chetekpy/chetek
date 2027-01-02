// "La más barata de cada marca" (pedido de Stefan, 1/1/2027). Lo trae app.js y va arriba de la lista al elegir un tamaño.
// Cada pestaña compara un solo plazo, para no mezclar 12 con 18 cuotas. Sin registro: nada de contado, de tiendas ni de lo
// que está en una sola tienda; la foto nunca es la de la tienda que da el precio que se muestra.
const llano = (s) => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const PLAZOS = [18, 12], POCAS = 6, MINIMO = 2;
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
// Para sumar otra categoría (litros, kilos, BTU): agregarla acá, con su título y lo que va debajo de la marca.
const CATEGORIAS = { televisores: { que: (tam) => `Teles de ${tam}"`, datos: calidad } };
export const sirve = (cat, f) => !!CATEGORIAS[cat] && /^\d/.test(f.tam || "") && !f.marca;
const usado = (p) => p.ofertas.every((o) => /reacond|usad[ao]|outlet/.test(llano(o.titulo)));

// l: productos ya filtrados por tamaño. Devuelve, por plazo (0: contado), una fila por marca de menor a mayor, y las marcas
// sin precio en ese plazo. Sin registro (reg falso), las filas salen solo de lo que está en 2 o más tiendas, y `suma`
// son las marcas que de verdad aparecen al registrarse, por orden de letra: sin pistas de cuál es más barata.
export function porMarca(l, reg, ficha) {
  const grupos = new Map(), letra = (a, b) => a.localeCompare(b, "es");
  for (const p of l) { const m = ficha(p).marca; if (m && p.conStock && !usado(p)) (grupos.get(m) || grupos.set(m, []).get(m)).push(p); }
  const mejor = (prods, n) => prods.map((p) => precio(p, n)).filter(Boolean).sort((a, b) => a.monto - b.monto)[0];
  return [...PLAZOS, 0].map((n) => {
    const filas = [], suma = [], sin = [];
    for (const [marca, prods] of grupos) {
      const todas = mejor(prods, n), ve = reg ? todas : n ? mejor(prods.filter((p) => !p.unica), n) : null;
      if (ve) filas.push({ marca, ...ve }); else if (todas) suma.push(marca); else sin.push(marca);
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
// e: { n: plazo elegido, todas: si se abrieron todas las filas }. "" si no hay al menos dos marcas para comparar.
export function panel(l, e, reg, { cat, tam, ficha, gs, enlace, dibujo, enTiendas }) {
  const t = porMarca(l, reg, ficha), hay = t.filter((y) => y.filas.length >= MINIMO), x = hay.find((y) => y.n === e.n) || hay[0];
  if (!x) return "";
  const { que, datos } = CATEGORIAS[cat], alContado = reg ? 0 : t.find((y) => !y.n).suma.length;
  const ver = e.todas ? x.filas : x.filas.slice(0, POCAS), base = x.filas[0].monto;
  const fila = (f) => {
    const mas = f.monto - base, im = foto(f.p, x.n, f.monto, reg);
    return `<li><a href="${esc(enlace(f.p))}" data-id="${esc(f.p.id)}"><img src="${esc(im || dibujo(f.p))}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.onerror=null;this.src='${dibujo(f.p)}'">`
      + `<span class="m"><b>${esc(f.marca)}</b><small>${[...datos(f.p), enTiendas(f.p)].map(esc).join(" · ")}</small></span>`
      + `<span class="p"><b>${gs(f.monto)}</b><small>${mas ? `${gs(mas)} más` : "La más baja"}</small></span></a></li>`;
  };
  const k = x.suma.length, candado = (texto, n) => `<button type="button" class="tap" data-registro="${n}">🔒 ${texto}, gratis con tu registro</button>`;
  const notas = k ? candado(`${k} marca${k > 1 ? "s" : ""} más en ${x.n} cuotas`, x.n) + `<small>${x.suma.map(esc).join(", ")}.</small>`
    : alContado >= MINIMO ? candado(`Comparar ${alContado} marcas al contado`, 0) : "";
  // Las que no dan ese plazo no desaparecen: se dice cuáles son.
  const faltan = x.sin.length ? `<small>${x.n ? `Sin precio publicado en ${x.n} cuotas` : "Sin contado a la vista"}: ${x.sin.map(esc).join(", ")}.</small>` : "";
  return `<h3>${esc(que(tam))}: la más barata de cada marca</h3><p class="sub">${x.n ? `Cuota por mes, todas en <b>${x.n} cuotas</b> con crédito de la tienda.` : "Precio al contado."}${reg ? "" : " Solo modelos que están en 2 o más tiendas."}</p>`
    + `<div class="plazos" role="group" aria-label="Comparar por">${hay.map((y) => `<button type="button" data-plazo="${y.n}" aria-pressed="${y === x}">${y.n ? `${y.n} cuotas` : "Contado"}</button>`).join("")}${alContado >= MINIMO ? '<button type="button" data-registro="0">🔒 Contado</button>' : ""}</div>`
    + `<ol>${ver.map(fila).join("")}</ol>${x.filas.length > ver.length ? `<button type="button" class="mas-m" data-todas>Ver las ${x.filas.length} marcas</button>` : ""}${notas || faltan ? `<div class="notas">${notas}${faltan}</div>` : ""}`;
}
