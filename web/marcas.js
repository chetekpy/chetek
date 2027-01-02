// "La más barata de cada marca" (muestra para Stefan, 1/1/2027; SIN publicar). Va arriba de la lista al elegir un tamaño.
// Cada pestaña compara un solo plazo, para no mezclar 12 con 18 cuotas. Sin registro: nada de contado, de tiendas ni de lo
// que está en una sola tienda; la foto nunca es la de la tienda que da el precio que se muestra.
const llano = (s) => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const PLAZOS = [18, 12], POCAS = 6, MINIMO = 3;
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
// HD, Full HD o 4K y si es Smart: solo lo que dicen las tiendas; si no se ponen de acuerdo, no se dice.
export function calidad(p) {
  const t = p.ofertas.map((o) => llano(o.titulo).replace(/hd ?play/g, ""));
  const c = new Set(t.map((x) => (/\b4k|\buhd|ultra ?hd/.test(x) ? "4K" : /\bfhd|full ?hd/.test(x) ? "Full HD" : /\bhd\b/.test(x) ? "HD" : "")).filter(Boolean));
  return [c.size === 1 ? [...c][0] : "", t.some((x) => /smart|google ?tv|android|roku|web ?os|vidaa|tizen/.test(x)) ? "Smart" : ""].filter(Boolean);
}
const usado = (p) => p.ofertas.every((o) => /reacond|usad[ao]|outlet/.test(llano(o.titulo)));

// l: productos ya filtrados por tamaño. Devuelve por plazo las filas ordenadas, y las marcas que quedan afuera con su motivo.
export function porMarca(l, reg, ficha) {
  const grupos = new Map();
  for (const p of l) { const m = ficha(p).marca; if (m && p.conStock && !usado(p)) (grupos.get(m) || grupos.set(m, []).get(m)).push(p); }
  const tabla = (n) => {
    const filas = [], tapadas = [], sin = [];
    for (const [marca, prods] of grupos) {
      const ven = prods.filter((p) => reg || !p.unica), con = ven.map((p) => precio(p, n)).filter(Boolean).sort((a, b) => a.monto - b.monto);
      if (con.length) filas.push({ marca, ...con[0], modelos: ven.length });
      else if (!reg && !ven.length) tapadas.push(marca); // por orden de letra: sin pistas de cuál es más barata
      else sin.push(marca);
    }
    const letra = (a, b) => a.localeCompare(b, "es");
    return { n, filas: filas.sort((a, b) => a.monto - b.monto || letra(a.marca, b.marca)), tapadas: tapadas.sort(letra), sin: sin.sort(letra) };
  };
  return [...PLAZOS, ...(reg ? [0] : [])].map(tabla);
}
// Sin registro, una foto que no sea de la tienda que da este precio.
export function foto(p, n, monto, reg) {
  if (reg) return p.imagenReg;
  const delatan = new Set(p.ofertas.filter((o) => enPlazo(o, n) === monto).map((o) => o.imagen));
  return p.fotos.find((f) => !delatan.has(f)) || "";
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// e: { n: plazo elegido o null, todas: bool }
export function panel(l, e, reg, { ficha, que, gs, enlace, dibujo, enTiendas }) {
  const t = porMarca(l, reg, ficha);
  const x = t.find((y) => y.n === e.n) || t.find((y) => y.filas.length >= MINIMO);
  if (!x || x.filas.length < MINIMO) return "";
  const ver = e.todas ? x.filas : x.filas.slice(0, POCAS), base = x.filas[0].monto;
  const boton = (n, texto) => `<button type="button" data-plazo="${n}" aria-pressed="${n === x.n}">${texto}</button>`;
  const fila = (f) => {
    const mas = f.monto - base, im = foto(f.p, x.n, f.monto, reg);
    return `<li><a href="${esc(enlace(f.p))}" data-id="${esc(f.p.id)}"><img src="${esc(im || dibujo(f.p))}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.onerror=null;this.src='${dibujo(f.p)}'">`
      + `<span class="m"><b>${esc(f.marca)}</b><small>${[...calidad(f.p), enTiendas(f.p)].map(esc).join(" · ")}</small></span>`
      + `<span class="p"><b>${gs(f.monto)}</b><small>${mas ? `${gs(mas)} más` : "La más baja"}</small></span></a></li>`;
  };
  const notas = [];
  if (x.tapadas.length) notas.push(`<button type="button" class="tap" data-registro>🔒 ${x.tapadas.length} marca${x.tapadas.length > 1 ? "s" : ""} más con tu registro, gratis</button><small>${x.tapadas.map(esc).join(", ")}</small>`);
  // Las que no dan ese plazo no desaparecen: se dice cuáles son.
  if (x.sin.length) notas.push(`<small>${x.n ? `No publican ${x.n} cuotas` : "Sin contado a la vista"}: ${x.sin.map(esc).join(", ")}.</small>`);
  return `<h3>${que}: la más barata de cada marca</h3><p class="sub">${x.n ? `Cuota por mes, todas en <b>${x.n} cuotas</b> con crédito de la tienda.` : "Precio al contado."}${reg ? "" : " Solo modelos que están en 2 o más tiendas."}</p>`
    + `<div class="plazos" role="group" aria-label="Comparar por">${PLAZOS.map((n) => boton(n, `${n} cuotas`)).join("")}${reg ? boton(0, "Contado") : '<button type="button" data-registro>🔒 Contado</button>'}</div>`
    + `<ol>${ver.map(fila).join("")}</ol>${x.filas.length > ver.length ? `<button type="button" class="mas-m" data-todas>Ver las ${x.filas.length} marcas</button>` : ""}${notas.length ? `<div class="notas">${notas.join("")}</div>` : ""}`;
}
