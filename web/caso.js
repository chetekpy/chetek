// La revelación (se destapa la tienda) y "Compartir mi caso". La trae app.js cuando hace falta (23/12/2026).
// La imagen se dibuja en el teléfono y solo recibe lo que arma leer().lam: nunca la tienda ni el precio al contado.

// "Casi lo mismo": hasta 3% y hasta Gs. 50.000 entre la más baja y la más alta, en lo que eligió.
// Solo el porcentaje no alcanza: en una tele de 55 millones, 3% son más de un millón y medio.
export const PAREJO = { parte: 0.03, gs: 50000 };
// Cierre de la imagen y del mensaje, en todos los casos (visión de Chetek, aprobada por Stefan el 23/12).
export const CIERRE = "¿Y vos, ya chequeaste con Olfita?";
const DURA = 2400, CORTA = 1500; // milisegundos que dura la revelación: la primera y las siguientes

const gs = (n) => "Gs.\u00a0" + String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, ".");
const lista = (a) => (a.length > 1 ? a.slice(0, -1).join(", ") + " y " + a[a.length - 1] : a[0] || "");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const plan = (o) => { const m = /(\d+)\s*x\s*Gs\.?\s*([\d.]+)/i.exec(o.cuota || ""); return m && !o.conTarjeta ? { n: +m[1], monto: +m[2].replace(/\./g, "") } : null; };

// Todo lo que se dice de un producto. null: ninguna tienda lo tiene en stock, no hay nada que destapar.
// como: "cuotas" o "contado", lo que eligió. La revelación y el caso hablan de eso; lo otro va aparte, como dato.
// deAnuncio: ya vio la tienda de la cuota al llegar; se le destapa la del contado.
export function leer(p, deAnuncio = false, como = "cuotas") {
  if (!p.conStock) return null;
  const valen = p.ofertas.filter((o) => o.vale), n = p.ofertas.length, enStock = p.ofertas.filter((o) => !o.sinStock).length;
  const g = p.cuotaGancho, m = p.mejorCuotas, c = p.mejorContado, planes = valen.map(plan).filter(Boolean);
  const enCuotas = !!g && !deAnuncio && como !== "contado";
  // La cuota solo se compara entre tiendas con la misma cantidad de cuotas y crédito propio.
  const mismas = g ? planes.filter((x) => x.n === g.n).map((x) => x.monto) : [], difCuota = mismas.length ? Math.max(...mismas) - g.monto : 0;
  const juntar = (t) => (t.length > 3 ? `${t.length} tiendas` : lista(t));
  const cuota = g && { precio: gs(g.monto), detalle: `por mes, ${g.n} cuotas. Total ${gs(g.total)}` };
  const alContado = { precio: gs(c.contado), detalle: "al contado" };
  const enContado = juntar(valen.filter((o) => o.contado === c.contado).map((o) => o.tiendaNombre));
  const enCuota = g && juntar(valen.filter((o) => { const x = plan(o); return x && x.monto === g.monto && x.n === g.n; }).map((o) => o.tiendaNombre));
  const cierre = n === 1 ? "Olfita lo encontró en una sola tienda. Esta es la prueba." : `Ya chequeaste ${n} tiendas. Estas son las pruebas.`;
  const datoContado = `Más barato al contado:<br><b>${gs(c.contado)}</b>, en <b>${esc(enContado)}</b>.`;
  const datoCuota = g ? `Cuota más baja:<br><b>${gs(g.monto)}</b> por mes, ${g.n} cuotas, en <b>${esc(enCuota)}</b>.` : "";

  if (enStock === 1) {
    const solo = n === 1;
    return { ...(enCuotas ? cuota : alContado), antes: solo ? "Por ahora está solo en" : "La única con stock es", quien: c.tiendaNombre, cierre,
      dato: enCuotas ? `Al contado: <b>${gs(c.contado)}</b>.` : g ? `En cuotas: <b>${gs(g.monto)}</b> por mes, ${g.n} cuotas.` : "",
      lam: { frase: "¡Lo encontré!", medio: solo ? "Por ahora está en|una sola tienda." : `Chequeé ${n} tiendas y|una sola lo tiene|en stock.` },
      mensaje: `¡Lo encontré! ${p.nombre}.` };
  }

  const k = p.nConStock, comun = { cierre, dato: enCuotas ? datoContado : datoCuota || (m ? "" : "Ninguna tienda publica cuotas.") };
  if (enCuotas) {
    // "Casi la misma" solo si todas dan la misma cantidad de cuotas; si no, se destapa la más baja.
    if (k > 1 && mismas.length === k && difCuota <= PAREJO.gs && g.monto / (g.monto + difCuota) >= 1 - PAREJO.parte) {
      const es = difCuota ? "casi la misma" : "la misma";
      return { ...comun, precio: cuota.precio, detalle: difCuota ? `por mes, ${g.n} cuotas, en ${enCuota}` : cuota.detalle, antes: `En las ${k} tiendas`, quien: `La cuota es ${es}`, parejo: true,
        lam: { frase: `Chequeé ${k} tiendas|y la cuota es|${es}.`, medio: "" }, mensaje: `Chequeé ${k} tiendas y la cuota es ${es}: ${p.nombre}.` };
    }
    return { ...comun, ...cuota, antes: "La cuota más baja está en", quien: enCuota,
      lam: { frase: "¡Encontré la|cuota más baja!", medio: `Chequeé ${n} tiendas${difCuota ? ` y hay|${gs(difCuota)} de diferencia|por mes, en ${g.n} cuotas.` : "."}` },
      mensaje: `¡Encontré la cuota más baja! ${p.nombre}.` };
  }
  if (k > 1 && p.ahorro <= PAREJO.gs && p.ahorroPct <= PAREJO.parte) {
    const cuestan = p.ahorro ? "cuestan casi lo mismo" : "cuestan lo mismo";
    return { ...comun, precio: alContado.precio, detalle: p.ahorro ? `al contado, en ${enContado}` : "al contado", antes: `En las ${k} tiendas`, quien: cuestan[0].toUpperCase() + cuestan.slice(1), parejo: true,
      lam: { frase: `Chequeé ${k} tiendas|y al contado|${cuestan}.`, medio: "" }, mensaje: `Chequeé ${k} tiendas y al contado ${cuestan}: ${p.nombre}.` };
  }
  Object.assign(comun, { lam: { frase: "¡Encontré el|precio más bajo!", medio: `Chequeé ${n} tiendas${p.ahorro > 0 ? ` y hay|${gs(p.ahorro)} de diferencia|al contado.` : "."}` },
    mensaje: `¡Encontré el precio más bajo! ${p.nombre}.` });
  if (!g && m && m.conTarjeta) return { ...comun, precio: `${/(\d+)\s*x/i.exec(m.cuota)[1]} cuotas`, detalle: "sin intereses, con tarjeta de banco", antes: "Está en", quien: m.tiendaNombre, dato: datoContado };
  return { ...comun, ...alContado, antes: "El precio más bajo está en", quien: enContado };
}

const nombreArchivo = (p) => "caso-" + p.nombre.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 60).replace(/^-|-$/g, "") + ".jpg";

// ---- la imagen (1080 × 1920) ----
const cargar = (src, espera = 6000) => new Promise((si, no) => {
  const i = new Image(), reloj = setTimeout(() => no(new Error("tarde")), espera);
  i.onload = () => { clearTimeout(reloj); si(i); };
  i.onerror = () => { clearTimeout(reloj); no(new Error("sin imagen")); };
  i.src = src;
});
export async function lamina({ nombre, imagen, lam, fecha }) {
  const [olfita, foto] = await Promise.all([
    cargar("/img/inspectora-festeja.svg").catch(() => null),
    imagen ? cargar("/foto?u=" + encodeURIComponent(imagen)).catch(() => null) : null,
    ...["900 80px Figtree", "700 40px Figtree"].map((f) => document.fonts.load(f).catch(() => null)),
  ]);
  const c = document.createElement("canvas"), T = "#03391f", B = "#046444";
  c.width = 1080; c.height = 1920;
  const x = c.getContext("2d");
  x.fillStyle = "#ffd23f"; x.fillRect(0, 0, 1080, 1920);
  // Escribe centrado, en renglones ("|" corta), achicando la letra hasta que entre. Devuelve dónde termina.
  const escribir = (s, arriba, px, peso, color, { ancho = 940, alto = 1.1, renglones = 9, centro = 540 } = {}) => {
    let R;
    for (; ; px -= 2) {
      x.font = `${peso} ${px}px Figtree, sans-serif`; x.letterSpacing = peso > 800 ? `${-px * 0.025}px` : "0px";
      R = [];
      for (const parte of s.split("|")) {
        let r = "";
        for (const w of parte.split(" ")) { const j = r ? r + " " + w : w; if (r && x.measureText(j).width > ancho) { R.push(r); r = w; } else r = j; }
        R.push(r);
      }
      if (px <= 26 || (R.length <= renglones && R.every((r) => x.measureText(r).width <= ancho))) break;
    }
    x.fillStyle = color; x.textAlign = "center"; x.textBaseline = "alphabetic";
    R.forEach((r, i) => x.fillText(r, centro, arriba + px * 0.8 + i * px * alto));
    return arriba + px * 0.8 + (R.length - 1) * px * alto + px * 0.22;
  };
  const dibujar = (i, a, b, w, h) => { const e = Math.min(w / i.naturalWidth, h / i.naturalHeight), W = i.naturalWidth * e, H = i.naturalHeight * e; x.drawImage(i, a + (w - W) / 2, b + (h - H) / 2, W, H); };
  // Marca
  x.font = "900 76px Figtree, sans-serif"; x.letterSpacing = "-2px";
  const w1 = x.measureText("Chetek").width, x0 = 540 - (w1 + x.measureText(".").width) / 2;
  x.fillStyle = B; x.fillText("Chetek", x0, 230); x.fillStyle = "#d81f2a"; x.fillText(".", x0 + w1, 230);
  // Frase, tarjeta con el producto, lo que chequeó y la pregunta
  let y = escribir(lam.frase, 282, 112, 900, T, { ancho: 960, alto: 1.03, renglones: 4 }) + 34;
  const alto = lam.medio ? 500 : 600;
  x.beginPath();
  if (x.roundRect) x.roundRect(80, y, 920, alto, 48); else x.rect(80, y, 920, alto);
  x.fillStyle = "#fff"; x.fill(); x.lineWidth = 8; x.strokeStyle = T; x.stroke();
  // Con foto: el producto y su nombre a la izquierda, Olfita entera a la derecha. Sin foto: Olfita al medio y el nombre abajo.
  if (foto) {
    dibujar(foto, 116, y + 30, 480, alto - 196);
    escribir(nombre, y + alto - 146, 46, 900, T, { ancho: 500, renglones: 3, alto: 1.04, centro: 356 });
  } else escribir(nombre, y + alto - 122, 50, 900, T, { ancho: 850, renglones: 2, alto: 1.06 });
  if (olfita) dibujar(olfita, foto ? 630 : 120, y + 22, foto ? 340 : 840, foto ? alto - 44 : alto - 162);
  y += alto + 42;
  if (lam.medio) y = escribir(lam.medio, y, 64, 700, T, { ancho: 930, alto: 1.14 }) + 32;
  // Se lee también en la vista chica del chat: es lo más grande después de la frase.
  escribir(CIERRE.replace(" con", "|con"), Math.max(y, 1320), 100, 900, B, { ancho: 980, alto: 1.04, renglones: 2 });
  if (fecha) escribir(`Precios del ${fecha}`, 1590, 42, 700, T, { renglones: 1 });
  escribir("chetekcompara.com", 1646, 56, 900, B);
  return new Promise((si, no) => c.toBlob((b) => (b ? si(b) : no(new Error("sin imagen"))), "image/jpeg", 0.9));
}

// ---- la pantalla ----
const HTML = `<div class="luz"></div>
<div class="ancho" data-de="rev">
 <div class="olf"><img class="busca-o" src="/img/inspectora-olfatea.svg" alt=""><img class="fiesta" src="/img/inspectora-festeja.svg" alt="Olfita, inspectora de precios, festeja"></div>
 <div class="prueba"><p class="q"><span data-t="nombre"></span><b data-t="precio"></b><small data-t="detalle"></small></p>
  <p class="esta" data-t="antes"></p>
  <div class="quien"><h2 id="rev-quien"><span data-t="quien"></span></h2><div class="telon"></div><img class="pasa" src="/img/lupi.webp" alt=""></div></div>
 <div class="pie3"><p class="intriga" aria-hidden="true">Olfita te trae la prueba…</p><div class="logro"><h2 data-t="cierre"></h2><p data-t="fecha"></p></div></div>
 <div class="resto"><button class="bt" type="button" data-b="caso">Compartir mi caso</button><button class="bt cl" type="button" data-b="tiendas"></button><p class="dato" data-t="dato"></p></div>
</div>
<div class="ancho" data-de="caso" hidden>
 <h2 id="rev-caso">Tu caso está listo</h2>
 <img class="lamina" alt="" data-t="lamina"><p class="espera" data-t="espera">Armando la imagen…</p>
 <button class="bt" type="button" data-b="mandar" disabled>Compartir mi caso</button>
 <a class="bt cl" data-b="enlace" target="_blank" rel="noopener">Mandar solo el enlace</a>
 <a class="bt cl" data-b="guardar">Guardar imagen</a>
 <p class="aviso" role="status" data-t="aviso"></p>
 <button class="volver" type="button" data-b="volver">Volver</button>
</div>`;

let abierta = null;
let repone = 0; // reloj que devuelve al navegador el manejo de la posición
// p: producto. enlace: dirección completa con ?ref=caso. fecha: "22/12/2026". contar(paso). verTiendas(): al cerrar por ese botón.
// corta: ya destapó otro producto antes, la revelación va más rápido.
// directo: ya está registrada y tocó compartir en la página: va a la imagen, sin revelación. Devuelve false si no hay caso.
export function abrir({ p, enlace, fecha, deAnuncio, como, contar, verTiendas, directo, corta }) {
  const d = leer(p, deAnuncio, como);
  if (!d || abierta) return false;
  const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const r = document.createElement("section");
  r.className = "rev"; r.tabIndex = -1; r.setAttribute("role", "dialog"); r.setAttribute("aria-modal", "true"); r.setAttribute("aria-labelledby", directo ? "rev-caso" : "rev-quien");
  r.innerHTML = HTML;
  const t = (k) => r.querySelector(`[data-t="${k}"]`), b = (k) => r.querySelector(`[data-b="${k}"]`), parte = (k) => r.querySelector(`[data-de="${k}"]`);
  for (const k of ["precio", "detalle", "antes", "quien", "cierre"]) t(k).textContent = d[k];
  t("nombre").textContent = p.nombre; t("dato").innerHTML = d.dato; t("dato").hidden = !d.dato;
  t("fecha").textContent = fecha ? `Precios del ${fecha}.` : "";
  b("tiendas").textContent = p.ofertas.length > 1 ? `Ver las ${p.ofertas.length} tiendas` : "Ver la tienda";

  const antes = document.activeElement, afuera = [...document.body.children].filter((e) => !e.inert), raiz = document.documentElement, overflow = raiz.style.overflow;
  const borde = Object.assign(document.createElement("meta"), { name: "theme-color" });
  let reloj = 0, termino = 0, archivo = null, url = "", alCerrar = null;
  const texto = `${d.mensaje} ${CIERRE} ${enlace}`;

  // La tienda, lo más grande que entre en la tarjeta.
  function ajustar() {
    const h = r.querySelector(".quien h2"), s = h.firstElementChild, w = h.clientWidth;
    if (!w) return;
    const largo = s.textContent.length > 16;
    s.style.whiteSpace = largo ? "normal" : "nowrap";
    if (largo) { h.style.fontSize = Math.min(46, w / (s.textContent.length > 34 ? 10 : 7.2)) + "px"; return; }
    h.style.fontSize = "50px"; h.style.fontSize = Math.min(76, (50 * w * 0.94) / s.offsetWidth) + "px";
  }
  const final = () => { clearTimeout(reloj); r.classList.remove("anda"); termino = performance.now(); };
  // Safari pinta con el color de la página lo que queda detrás de la hora y de su barra: mientras está abierta,
  // la página de atrás no se ve y su fondo es el mismo de esta pantalla (chetek.css, html.con-rev).
  function pintar(k) {
    raiz.classList.add("con-rev"); raiz.classList.toggle("con-caso", k === "caso");
    borde.content = getComputedStyle(raiz).getPropertyValue(k === "caso" ? "--menta-cl" : "--sol").trim();
    if (!borde.isConnected) document.head.append(borde);
  }
  function pantalla(k) {
    parte("rev").hidden = k !== "rev"; parte("caso").hidden = k !== "caso"; r.classList.toggle("en-caso", k === "caso"); pintar(k);
    r.setAttribute("aria-labelledby", k === "caso" ? "rev-caso" : "rev-quien");
    r.scrollTop = 0; r.focus({ preventScroll: true });
    if (k === "rev") ajustar();
  }
  function cerrar() { // lo llama el "atrás" del teléfono; los botones van por history.back()
    clearTimeout(reloj); removeEventListener("resize", ajustar); document.removeEventListener("keydown", tecla, true);
    r.remove(); abierta = null; if (url) URL.revokeObjectURL(url);
    afuera.forEach((e) => { e.inert = false; }); raiz.style.overflow = overflow; raiz.classList.remove("con-rev", "con-caso"); borde.remove();
    repone = setTimeout(() => { history.scrollRestoration = "auto"; }, 500); // cuando el navegador ya terminó de volver
    if (alCerrar) alCerrar(); else if (antes && antes.isConnected && antes.focus) antes.focus({ preventScroll: true });
  }
  function tecla(e) {
    if (r.classList.contains("anda") && ["Enter", " ", "Escape"].includes(e.key)) { e.preventDefault(); e.stopPropagation(); final(); }
    else if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); history.back(); }
  }
  // Tocar en cualquier lado saltea. Ese mismo toque (o el segundo de un doble toque) no activa ningún botón.
  r.addEventListener("click", (e) => {
    const anda = r.classList.contains("anda");
    if (anda) final();
    if (anda || (e.detail > 1 && performance.now() - termino < 400)) { e.preventDefault(); e.stopPropagation(); }
  }, true);

  const aviso = (s) => { t("aviso").textContent = s; };
  const puede = () => { try { return !!(navigator.canShare && navigator.canShare({ files: [archivo], text: texto })); } catch { return false; } };
  lamina({ nombre: p.nombre, imagen: p.imagen, lam: d.lam, fecha }).then((blob) => {
    archivo = new File([blob], nombreArchivo(p), { type: "image/jpeg" });
    url = URL.createObjectURL(blob);
    t("lamina").src = url; t("lamina").alt = [d.lam.frase, p.nombre + ".", d.lam.medio, CIERRE].join(" ").replace(/\|/g, " ");
    t("espera").hidden = true; b("guardar").href = url; b("guardar").download = archivo.name;
    b("mandar").disabled = false;
    if (!puede()) { // computadora, o el navegador de adentro de Facebook e Instagram
      b("mandar").hidden = true; b("enlace").className = "bt"; b("enlace").textContent = "Mandar el enlace por WhatsApp";
      aviso("Para mandar la imagen, guardala (o mantenela apretada) y sumala al chat.");
    }
  }).catch(() => {
    t("lamina").hidden = b("mandar").hidden = b("guardar").hidden = true; b("enlace").className = "bt";
    t("espera").textContent = "No pudimos armar la imagen. Podés mandar el enlace.";
  });
  b("enlace").href = "https://wa.me/?text=" + encodeURIComponent(texto);
  b("caso").addEventListener("click", () => { contar("compartir"); pantalla("caso"); });
  b("volver").addEventListener("click", () => (directo ? history.back() : pantalla("rev")));
  b("tiendas").addEventListener("click", () => { alCerrar = verTiendas; history.back(); });
  b("mandar").addEventListener("click", async () => {
    aviso("");
    try {
      await navigator.share({ files: [archivo], text: texto });
      aviso("¿Llegó la imagen sin el enlace? Tocá “Mandar solo el enlace”."); // pasa en algunos iPhone, y no hay forma de saberlo
    } catch (e) { if (e.name !== "AbortError") aviso("No se pudo mandar la imagen. Mandá el enlace o guardá la imagen."); }
  });

  document.body.append(r); afuera.forEach((e) => { e.inert = true; }); raiz.style.overflow = "hidden";
  abierta = cerrar;
  // Al volver, el navegador repone por su cuenta la posición que había al abrir, y taparía el salto a la lista de tiendas.
  // Mientras está abierta se lo pedimos en manual: la página de abajo no se mueve sola.
  clearTimeout(repone); history.scrollRestoration = "manual";
  history.pushState(null, "", location.href);
  document.addEventListener("keydown", tecla, true); addEventListener("resize", ajustar);
  if (directo) { contar("compartir"); pantalla("caso"); return true; }
  contar("revelacion");
  pantalla("rev");
  if (quieto) final();
  else { void r.offsetWidth; r.classList.add("anda");
    const rapida = corta && r.getAnimations;
    if (rapida) r.getAnimations({ subtree: true }).forEach((a) => { a.playbackRate = DURA / CORTA; });
    reloj = setTimeout(final, rapida ? CORTA : DURA);
  }
  return true;
}
// "Atrás": si está abierta, se cierra y la página de abajo queda como estaba.
export function atras() { if (!abierta) return false; abierta(); return true; }
