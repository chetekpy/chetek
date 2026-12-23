(function () {
  const D = window.ChetekDatos, CFG = window.CHETEK || {};
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const CLAVE = "chetek_registro_v1";
  const registrado = () => { try { return !!localStorage.getItem(CLAVE); } catch { return false; } };
  // Celular guardado al registrarse (solo quienes aceptaron la política v3 o posterior).
  const celGuardado = () => { try { return (JSON.parse(localStorage.getItem(CLAVE)) || {}).cel || ""; } catch { return ""; } };
  const ESPERA_REGISTRO = 4000; // milisegundos
  const vistos = new Set();
  // Anota en la planilla qué producto abrió la persona registrada (una vez por producto en cada visita).
  function anotarVista(p) {
    const cel = celGuardado();
    if (!cel || !CFG.REGISTRO_URL || vistos.has(p.id)) return;
    vistos.add(p.id);
    const datos = new URLSearchParams({ tipo: "vista", celular: cel, producto: p.nombre || "", categoria: p.categoria || "", origen });
    fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", body: datos }).catch(() => {});
  }
  const params = new URLSearchParams(location.search);
  // 15/12: final del anuncio "¡Ayudala!" (juego en pausa). Acá llega el botón del formulario de Meta ya enviado: se ve a
  // Olfita vencer a Precio Caro y no se vuelven a pedir los datos. El parámetro se borra de la dirección para que, si la
  // persona comparte el enlace, quien lo abra se registre como siempre.
  if (params.get("final") === "olfita" && $("buscadorcaja")) {
    try { if (!registrado()) localStorage.setItem(CLAVE, JSON.stringify({ t: Date.now(), cel: "" })); } catch {}
    const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
    $("buscadorcaja").insertAdjacentHTML("beforebegin", `<section class="final">
      <video src="img/final-olfita.mp4" poster="img/final-olfita.webp" width="720" height="480" muted playsinline ${quieto ? "controls" : "autoplay"} aria-label="Olfita vence a Precio Caro"></video>
      <h2>¡Salvaste a Olfita!</h2>
      <p>Precio Caro salió corriendo. Ya tenés tu registro: buscá lo que querés comprar y mirá dónde está más barato.</p>
    </section>`);
    document.body.classList.add("confinal");
    const limpia = new URLSearchParams(location.search);
    limpia.delete("final");
    history.replaceState(null, "", location.pathname + (limpia.toString() ? "?" + limpia : "") + location.hash);
  }
  // De dónde llegó la persona. Se recuerda hasta cerrar la pestaña: si pasa a otra página de Chetek antes de
  // registrarse, no se pierde el ?ref= del anuncio o de la red.
  const origen = (() => {
    const ref = params.get("ref");
    let guardado = "";
    try { guardado = sessionStorage.getItem("chetek_origen") || ""; } catch {}
    const valor = ref || guardado || (document.referrer ? new URL(document.referrer).hostname : "directo");
    try { sessionStorage.setItem("chetek_origen", valor); } catch {}
    return valor;
  })();

  // 12/12: quien llega de un anuncio ve gratis la tienda de la cuota del anuncio (lo que el anuncio promete); el
  // registro queda para ver todas las tiendas y el contado. Embudo del 10-11/12: 93 entradas, 5 abrieron el formulario.
  const DESDE_ANUNCIO = /^ads-/.test(origen);

  // Cuenta cada paso (entró, abrió el formulario, lo envió) una vez por pestaña, sin datos personales: solo el paso y
  // de dónde llegó. No cuenta a quien ya se había registrado.
  // Robots conocidos (Meta abre los enlaces de los anuncios para revisarlos). Nombres completos y no "bot" a secas:
  // hay celulares marca Cubot.
  const ROBOT = navigator.webdriver || /facebookexternalhit|facebookcatalog|meta-external|googlebot|adsbot|google-inspectiontool|bingbot|yandexbot|applebot|ahrefsbot|semrushbot|bytespider|gptbot|claudebot|headlesschrome|lighthouse/i.test(navigator.userAgent);
  function contarPaso(paso) {
    if (!CFG.REGISTRO_URL || ROBOT || registrado()) return;
    try {
      if (sessionStorage.getItem("chetek_paso_" + paso)) return;
      sessionStorage.setItem("chetek_paso_" + paso, "1");
    } catch { return; }
    fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", keepalive: true, body: new URLSearchParams({ tipo: "paso", paso, origen }) }).catch(() => {});
  }

  // "Entró" se cuenta cuando la persona toca, desliza o escribe, o tiene la página a la vista 5 segundos seguidos:
  // así no suman las cargas de un instante (10/12: la planilla contó 31 entradas de anuncios y Meta, 8 visitas).
  const ESPERA_VISITA = 5000;
  function contarVisita() {
    const senales = ["pointerdown", "touchstart", "wheel", "keydown"];
    let reloj;
    const listo = () => {
      clearTimeout(reloj);
      senales.forEach((s) => removeEventListener(s, listo, true));
      document.removeEventListener("visibilitychange", medir);
      contarPaso("visita");
    };
    const medir = () => {
      clearTimeout(reloj);
      if (document.visibilityState === "visible") reloj = setTimeout(listo, ESPERA_VISITA);
    };
    senales.forEach((s) => addEventListener(s, listo, { capture: true, passive: true }));
    document.addEventListener("visibilitychange", medir);
    medir();
  }

  // Registro que todavía no confirmó la planilla: queda en el teléfono y se reenvía hasta que conteste. Lleva un id,
  // así la planilla no lo anota dos veces. El permiso de Google (gtoken) no se guarda.
  const CLAVE_PEND = "chetek_pendiente_v1", DIAS_PEND = 7;
  const borrarPendiente = () => { try { localStorage.removeItem(CLAVE_PEND); } catch {} };
  function guardarPendiente(datos) {
    const d = new URLSearchParams(datos);
    d.delete("gtoken");
    try { localStorage.setItem(CLAVE_PEND, JSON.stringify({ t: Date.now(), d: d.toString() })); } catch {}
  }
  async function enviarRegistro(datos) {
    const corte = new AbortController(), reloj = setTimeout(() => corte.abort(), 25000);
    try {
      const r = await fetch(CFG.REGISTRO_URL, { method: "POST", body: new URLSearchParams(datos), keepalive: true, signal: corte.signal });
      if (!(await r.json()).estado) throw new Error("sin confirmar");
      borrarPendiente();
    } finally { clearTimeout(reloj); }
  }
  async function reenviar(datos, intentos = 3) {
    for (let i = 0; i < intentos; i++) {
      await new Promise((listo) => setTimeout(listo, 3000 * (i + 1)));
      try { return await enviarRegistro(datos); } catch {}
    }
  }
  function reenviarPendiente() {
    let p = null;
    try { p = JSON.parse(localStorage.getItem(CLAVE_PEND)); } catch {}
    if (!p || !CFG.REGISTRO_URL) return;
    if (Date.now() - p.t > DIAS_PEND * 864e5) return borrarPendiente();
    reenviar(p.d);
  }

  let PRODS = [], UNICAS = [], faltanUnicas = true, OFERTAS = [], cat = "", pendiente = null, FIJO = null;
  const PRODUCTO = window.CHETEK_PRODUCTO || null; // lo pone la página p/<slug>/index.html
  const PASO = 100;
  let limite = PASO;

  // Página de un producto: primero el producto con su cuota y el botón; el buscador, debajo (10/12: quien llega de un
  // anuncio no veía el botón sin bajar). Si busca algo, vuelve al orden de la portada: buscador y resultados.
  const buscador = document.querySelector(".buscador"), cajaFijo = document.createElement("div");
  function ordenar(ficha) {
    if (document.body.classList.contains("ficha") === ficha) return;
    document.body.classList.toggle("ficha", ficha);
    if (ficha) { buscador.before($("titulo"), $("nota"), cajaFijo); return; }
    cajaFijo.remove(); cajaFijo.innerHTML = "";
    buscador.after($("titulo"), $("nota"));
    if (document.activeElement === $("q")) buscador.scrollIntoView({ block: "start" });
  }
  if (PRODUCTO) ordenar(true);
  const buscar = (id) => PRODS.find((x) => x.id === id) || UNICAS.find((x) => x.id === id);
  // Cantidad de cuotas de una oferta (sin el valor de la cuota): para las de tarjeta de banco.
  const nCuotas = (o) => { const m = /(\d+)\s*x/i.exec(o.cuota || ""); return m ? m[1] : ""; };

  // El total de la cuota que gana, en letra menor: la cuota más baja no siempre es la que menos se paga (23/12). No dice
  // la tienda, así que va también antes del registro.
  const total = (q) => (q.total ? `<div class="tot">Total: ${D.gs(q.total)}</div>` : "");

  // Sin registro no se muestra dónde está más barato ni el precio: eso se "compra" con nombre y celular.
  function cajas(p) {
    const c = p.mejorContado, q = p.mejorCuotas;
    if (p.unica) {
      // Una sola tienda: la tienda y el precio también se ven solo con registro (regla de Chetek).
      if (!registrado()) {
        return `<div class="mejores bloq">
        <div class="caja"><div class="et">Precio al contado</div><div class="pr">Gs. ●.●●●.●●●</div><div class="ti">en 🔒 ●●●●●●</div></div>
        <div class="caja"><div class="et">Cuota más baja</div><div class="pr">●● × Gs. ●●●.●●●</div><div class="ti">en 🔒 ●●●●●●</div></div>
      </div>`;
      }
      return `<div class="mejores">
        <div class="caja"><div class="et">Precio al contado</div><div class="pr">${D.gs(c.contado)}</div><div class="ti">en <b>${esc(c.tiendaNombre)}</b></div></div>
        <div class="caja"><div class="et">Cuota más baja</div>${c.tieneCuotas
          ? (c.conTarjeta
            ? `<div class="pr">${nCuotas(c)} cuotas</div><div class="ti">sin intereses con tarjeta de banco</div>`
            : `<div class="pr">${esc(c.cuota.replace(" x ", " × "))}</div><div class="ti">total ${D.gs(c.total)}</div>`)
          : `<div class="ti">La tienda no publica cuotas</div>`}</div>
      </div>`;
    }
    if (!registrado() && p.cuotaGancho && DESDE_ANUNCIO && p === FIJO) {
      return `<div class="mejores bloq">
        <div class="caja"><div class="et">Cuotas desde</div><div class="pr gancho">${D.gs(p.cuotaGancho.monto)} <small>por mes, ${p.cuotaGancho.n} cuotas</small></div>${total(p.cuotaGancho)}<div class="ti" style="filter:none;color:inherit;user-select:auto">en <b>${esc(p.cuotaGancho.oferta.tiendaNombre)}</b></div></div>
        <div class="caja"><div class="et">Más barato al contado</div><div class="pr">Gs. ●.●●●.●●●</div><div class="ti">en 🔒 ●●●●●●</div></div>
      </div>`;
    }
    if (!registrado() && p.cuotaGancho) {
      // 04/12: la cuota más baja a la vista (es lo que prometen las redes); la tienda y el contado, con registro.
      return `<div class="mejores bloq">
        <div class="caja"><div class="et">Cuotas desde</div><div class="pr gancho">${D.gs(p.cuotaGancho.monto)} <small>por mes, ${p.cuotaGancho.n} cuotas</small></div>${total(p.cuotaGancho)}<div class="ti">en 🔒 ●●●●●●</div></div>
        <div class="caja"><div class="et">Más barato al contado</div><div class="pr">Gs. ●.●●●.●●●</div><div class="ti">en 🔒 ●●●●●●</div></div>
      </div>`;
    }
    if (!registrado()) {
      // Sin cuotas publicadas: el contado de gancho a la vista; la tienda, con registro.
      return `<div class="mejores bloq">
        <div class="caja"><div class="et">Desde, al contado</div><div class="pr gancho">${D.gs(p.desde)}</div><div class="ti">en 🔒 ●●●●●●</div></div>
        <div class="caja"><div class="et">Más barato en cuotas</div><div class="pr">●● × Gs. ●●●.●●●</div><div class="ti">en 🔒 ●●●●●●</div></div>
      </div>`;
    }
    // Registrado: la misma cuota que se prometió antes del registro y en los anuncios, ahora con la tienda (10/12).
    // Si en total conviene más una con tarjeta de banco, va como dato aparte.
    const g = p.cuotaGancho;
    if (g) {
      return `<div class="mejores">
        <div class="caja"><div class="et">Cuota más baja</div><div class="pr">${g.n} × ${D.gs(g.monto)}</div>${total(g)}<div class="ti">con crédito de la tienda en <b>${esc(g.oferta.tiendaNombre)}</b></div>${q && q.conTarjeta
          ? `<div class="ti">Con tarjeta de banco: ${nCuotas(q)} cuotas sin intereses en <b>${esc(q.tiendaNombre)}</b></div>` : ""}</div>
        <div class="caja"><div class="et">Más barato al contado</div><div class="pr">${D.gs(c.contado)}</div><div class="ti">en <b>${esc(p.dondeContado)}</b></div></div>
      </div>`;
    }
    // Sin cuota de crédito propio en stock: lo más barato en cuotas que haya.
    return `<div class="mejores">
        <div class="caja"><div class="et">Más barato en cuotas</div>${q
          ? (q.conTarjeta
            ? `<div class="pr">${nCuotas(q)} cuotas</div><div class="ti">sin intereses con tarjeta de banco en <b>${esc(q.tiendaNombre)}</b></div>`
            : `<div class="pr">${esc(q.cuota.replace(" x ", " × "))}</div><div class="ti">total ${D.gs(q.total)} en <b>${esc(q.tiendaNombre)}</b></div>`)
          : `<div class="ti">Ninguna tienda publica cuotas</div>`}</div>
        <div class="caja"><div class="et">Más barato al contado</div><div class="pr">${D.gs(c.contado)}</div><div class="ti">en <b>${esc(p.dondeContado)}</b></div></div>
      </div>`;
  }

  function tarjeta(p) {
    const reg = registrado();
    if (p.unica) {
      return `<article class="prod" data-id="${esc(p.id)}">
      <div class="cat">${esc(D.CATEGORIAS[p.categoria] || p.categoria)} · en 1 tienda</div>
      <h3>${esc(p.nombre)}</h3>
      ${cajas(p)}
      <div class="ahorro">Por ahora lo encontramos en una sola de las tiendas que comparamos.</div>
      <div class="detalle"></div>
      <button class="btn ver" type="button">${reg ? "Ver detalle" : "¿En qué tienda y a qué precio? Ver gratis"}</button>
    </article>`;
    }
    const fijo = p === FIJO;
    return `<article class="prod${fijo ? " destacado" : ""}" data-id="${esc(p.id)}">
      <div class="cat">${esc(D.CATEGORIAS[p.categoria] || p.categoria)} · en ${p.ofertas.length} tiendas</div>
      ${fijo && p.imagen ? `<img class="foto" src="${esc(p.imagen)}" alt="" referrerpolicy="no-referrer" onerror="this.remove()">` : ""}
      <h3>${esc(p.nombre)}</h3>
      ${cajas(p)}
      ${p.conStock ? "" : `<div class="ahorro">Por ahora no hay stock en ninguna tienda.</div>`}
      ${p.ahorro > 0 ? `<div class="ahorro">Entre tiendas hay hasta <b>${D.gs(p.ahorro)}</b> de diferencia al contado.</div>` : ""}
      <div class="detalle"></div>
      <button class="btn ver" type="button">${reg ? `Ver las ${p.ofertas.length} tiendas` : fijo && DESDE_ANUNCIO && p.cuotaGancho ? `Ver las ${p.ofertas.length} tiendas y el contado, gratis` : p.cuotaGancho ? "¿En qué tienda está esa cuota? Ver gratis" : "¿Dónde está más barato? Ver gratis"}</button>
    </article>`;
  }

  function tabla(p) {
    // Solo el crédito propio de la tienda muestra valor de cuota y total, y es lo que se compara (verde).
    // Las cuotas con tarjeta de banco (Nissei, Visuar) dicen la cantidad de cuotas, sin valor ni total.
    // 12/12: las tiendas sin stock no ganan el verde (la cuota más baja de arriba es solo en stock) y lo dicen.
    const credito = p.ofertas.filter((o) => !o.conTarjeta && o.vale);
    const totales = credito.map((o) => o.total).filter((x) => x);
    const minT = totales.length ? Math.min(...totales) : null;
    const montoCuota = (o) => { if (o.conTarjeta) return null; const m = /(\d+)\s*x\s*Gs\.?\s*([\d.]+)/i.exec(o.cuota || ""); return m ? +m[2].replace(/\./g, "") : null; };
    const montos = p.ofertas.filter((o) => o.vale).map(montoCuota).filter((x) => x != null);
    const minC = montos.length ? Math.min(...montos) : null;
    const filas = p.ofertas.map((o) => {
      const cuota = o.conTarjeta
        ? `${nCuotas(o)} cuotas<div class="t">sin intereses, con tarjeta${o.bancos ? " " + esc(D.listaO(o.bancos)) : " de banco"}</div>`
        : (o.tieneCuotas ? esc(o.cuota.replace(" x ", " × ")) : '<span class="t">Sin cuotas</span>');
      const total = o.conTarjeta ? "" : `${o.total ? D.gs(o.total) : ""}${o.recargo != null ? `<div class="t">${o.recargo >= 0 ? "+" : ""}${Math.round(o.recargo)}% vs. contado</div>` : ""}`;
      return `<tr>
      <td><a href="${esc(o.url)}" target="_blank" rel="noopener nofollow">${esc(o.tiendaNombre)}</a><div class="t">${esc(o.titulo)}</div>${o.sinStock ? '<div class="t"><b>Sin stock</b></div>' : o.aviso ? `<div class="t"><b>${o.aviso}</b></div>` : ""}</td>
      <td class="${o.vale && o.contado === p.mejorContado.contado ? "best" : ""}">${o.lista && o.lista > o.contado ? `<s>${D.gs(o.lista)}</s><br>` : ""}${D.gs(o.contado)}</td>
      <td class="${minC != null && o.vale && montoCuota(o) === minC ? "best" : ""}">${cuota}</td>
      <td class="${!o.conTarjeta && o.vale && o.total && o.total === minT ? "best" : ""}">${total}</td>
    </tr>`;
    }).join("");
    return `<table class="tabla"><tr><th>Tienda</th><th>Contado</th><th>Cuota más baja</th><th>Total en cuotas</th></tr>${filas}</table>
      <div class="nota">Nissei y Visuar: cuotas sin intereses con tarjeta de banco. El resto: crédito propio de la tienda.</div>`;
  }

  // Después de registrarse: compartir el producto por WhatsApp. Lleva la cuota a la vista pero no la tienda, igual que
  // los anuncios, y ?ref=whatsapp para contar en el embudo cuántas personas trae (10/12).
  function compartir(p) {
    const enlace = p === FIJO ? `${location.origin}${location.pathname}?ref=whatsapp`
      : `${location.origin}/?q=${encodeURIComponent(p.nombre)}&ref=whatsapp`;
    const precio = !p.unica && p.cuotaGancho ? `: ${p.cuotaGancho.n} cuotas de ${D.gs(p.cuotaGancho.monto)}` : "";
    const texto = `Mirá lo que encontré en Chetek 👀 ${p.nombre}${precio}. Compara las tiendas y te dice en cuál está más barato, gratis: ${enlace}`;
    return `<a class="btn wsp" href="https://wa.me/?text=${encodeURIComponent(texto)}" target="_blank" rel="noopener">Compartir por WhatsApp</a>
      <div class="nota">¿Conocés a alguien que esté por comprar? Pasale el dato.</div>`;
  }

  function abrir(art) {
    const p = buscar(art.dataset.id);
    const det = art.querySelector(".detalle"), btn = art.querySelector(".ver");
    if (det.innerHTML) { det.innerHTML = ""; btn.textContent = p.unica ? "Ver detalle" : `Ver las ${p.ofertas.length} tiendas`; return; }
    det.innerHTML = compartir(p) + tabla(p);
    btn.textContent = "Ocultar";
    anotarVista(p);
  }

  function mostrar() {
    const q = D.sinAcentos($("q").value.trim());
    let lista;
    const ficha = !q && !cat && !!FIJO;
    ordenar(ficha);
    if (ficha) {
      // Página propia de un producto (p/<slug>/): ese producto primero y abajo otras ofertas de la semana.
      cajaFijo.innerHTML = tarjeta(FIJO);
      lista = OFERTAS.filter((p) => p !== FIJO).slice(0, 6);
      $("titulo").textContent = FIJO.nombre;
      // En una sola tienda el precio se ve solo con registro (igual que en la tarjeta).
      $("nota").textContent = FIJO.unica
        ? "Por ahora lo encontramos en una sola tienda. " + (registrado() ? "Mirá el precio 👇" : "¿En cuál y a qué precio? Miralo gratis 👇")
        : (FIJO.cuotaGancho ? `Cuotas desde ${D.gs(FIJO.cuotaGancho.monto)} por mes` : `Desde ${D.gs(FIJO.desde)} al contado`)
        + `, en ${FIJO.ofertas.length} tiendas. ` +
        (registrado() ? "Mirá en cuál está más barato, al contado y en cuotas 👇"
          : DESDE_ANUNCIO && FIJO.cuotaGancho ? `La más baja está en ${FIJO.cuotaGancho.oferta.tiendaNombre} 👇` : "¿En cuál? Miralo gratis 👇");
    } else if (!q && !cat) {
      lista = OFERTAS;
      $("titulo").textContent = "Las mejores ofertas de la semana";
      $("nota").textContent = "Los productos con más diferencia de precio entre tiendas. Buscá cualquier otro arriba.";
    } else {
      const pal = q.split(/\s+/).filter(Boolean);
      // Todos los productos de la categoría, también los que vende una sola tienda (primero los que están en más tiendas).
      lista = PRODS.concat(UNICAS).filter((p) => (!cat || p.categoria === cat) && pal.every((w) => p.texto.includes(w)))
        .sort((a, b) => b.ofertas.length - a.ofertas.length || a.mejorContado.contado - b.mejorContado.contado);
      $("titulo").textContent = cat && !q ? D.CATEGORIAS[cat] : "Resultados";
      $("nota").textContent = faltanUnicas ? "Buscando en más productos..." : lista.length ? `${lista.length} producto${lista.length > 1 ? "s" : ""}.` : "";
    }
    // Todos los productos, de a 100 con un botón "Ver más" para que la página no se ponga lenta.
    let html = lista.length ? lista.slice(0, limite).map(tarjeta).join("")
      : faltanUnicas ? `<div class="cargando"><img src="img/lupi.webp" width="71" height="74" alt=""><br>Lupi está buscando los mejores precios...</div>`
      : `<div class="vacio"><img src="img/olfita-sorprendida.webp" width="110" height="133" alt="Olfita sorprendida"><br>No encontramos ese producto todavía. Probá con otra palabra (por ejemplo, solo la marca).</div>`;
    if (lista.length > limite) {
      html += `<button class="btn sec mas" type="button" id="mas">Ver más (${lista.length - limite} productos más)</button>`;
    }
    $("lista").innerHTML = html;
  }

  function chips() {
    const cats = ["", ...Object.keys(D.CATEGORIAS).filter((c) => PRODS.some((p) => p.categoria === c) || UNICAS.some((p) => p.categoria === c))];
    $("chips").innerHTML = cats.map((c) => `<button type="button" class="chip${c === cat ? " on" : ""}" data-c="${c}">${c ? D.CATEGORIAS[c] : "Todo"}</button>`).join("");
  }

  // ---- registro ----
  function celularPY(s) {
    let d = String(s).replace(/\D/g, "");
    if (d.startsWith("595")) d = "0" + d.slice(3);
    if (d.length === 9 && d.startsWith("9")) d = "0" + d;
    return /^09\d{8}$/.test(d) ? "595" + d.slice(1) : null;
  }

  // 08/12: "Seguir con Google" trae nombre y correo; después solo falta el celular (Google no lo da).
  // El token lo verifica el Apps Script con Google: el correo de la planilla sale de ahí, no de lo que diga la página.
  function leerToken(t) {
    try {
      const b = t.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
      return JSON.parse(decodeURIComponent(escape(atob(b))));
    } catch { return {}; }
  }
  function conGoogle(r) {
    const f = $("form"), d = leerToken(r.credential);
    f.gtoken.value = r.credential;
    if (d.name) f.nombre.value = d.name;
    $("google").hidden = true;
    $("lnombre").hidden = !!d.name;
    const ok = $("gok");
    ok.textContent = `Hola${d.given_name ? ", " + d.given_name : ""} 👋 Solo falta tu celular.`;
    ok.hidden = false;
    if (!matchMedia("(pointer: coarse)").matches) f.celular.focus();
  }
  // Google no deja entrar desde el navegador interno de Facebook e Instagram: ahí no se ofrece, para no mandar a un error.
  const CON_GOOGLE = !!CFG.GOOGLE_CLIENT_ID && !/FBAN|FBAV|FB_IAB|Instagram/i.test(navigator.userAgent);
  // Las páginas p/<slug>/ (más de mil, ya generadas) no traen el bloque de Google: se agrega acá.
  if (CON_GOOGLE && !$("google")) {
    const nombre = $("form").nombre.closest("label");
    nombre.id = "lnombre";
    nombre.insertAdjacentHTML("beforebegin", `<div id="google" hidden><div id="gboton"></div><div class="nota o">o con tu nombre</div></div>
      <div class="nota" id="gok" hidden></div><input type="hidden" name="gtoken">`);
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client"; s.async = true;
    document.head.append(s);
  }
  let googleListo = false;
  function iniciarGoogle(intentos = 40) {
    if (googleListo || !CON_GOOGLE) return;
    if (!(window.google && google.accounts && google.accounts.id)) {
      if (intentos > 0) setTimeout(() => iniciarGoogle(intentos - 1), 250);
      return;
    }
    google.accounts.id.initialize({ client_id: CFG.GOOGLE_CLIENT_ID, callback: conGoogle, ux_mode: "popup" });
    google.accounts.id.renderButton($("gboton"), { theme: "outline", size: "large", shape: "pill", text: "continue_with", locale: "es", width: 280 });
    $("google").hidden = false;
    googleListo = true;
  }

  // 12/12: sin casilla de aceptación (un paso menos). Tocar el botón es aceptar, y el texto está justo debajo.
  // No se usa una casilla ya tildada: eso no vale como consentimiento. Corre acá para cubrir también las páginas p/<slug>/.
  (() => {
    const f = $("form"), chk = f.acepto;
    if (!chk) return;
    const texto = chk.closest("label").querySelector("span").innerHTML.replace(/^Acepto que/, "Al tocar el botón aceptás que").replace(/mis datos/, "tus datos").replace(/que miro/, "que mirás").replace(/me ofrezcan/, "te ofrezcan");
    chk.closest("label").remove();
    $("enviar").insertAdjacentHTML("afterend", `<div class="nota acepta">${texto}</div>`);
  })();

  const idRegistro = Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  async function registrar(ev) {
    ev.preventDefault();
    const f = ev.target, err = $("err");
    err.textContent = "";
    const nombre = f.nombre.value.trim().replace(/\s+/g, " ");
    const cel = celularPY(f.celular.value);
    if (f.web.value) return; // trampa para robots
    if (nombre.length < 3) return (err.textContent = "Escribí tu nombre.");
    if (!cel) return (err.textContent = "Revisá el celular: tiene que ser un número de Paraguay, por ejemplo 0981 123 456.");
    if (!CFG.REGISTRO_URL) return (err.textContent = "El registro todavía no está habilitado. Volvé a intentar en unos días.");
    const btn = $("enviar");
    btn.disabled = true; btn.textContent = "Enviando...";
    // gtoken: en el navegador interno de Facebook las páginas p/<slug>/ no tienen "Seguir con Google".
    const datos = new URLSearchParams({
      id: idRegistro,
      nombre, celular: cel, alertas: "si", acepto: "si", gtoken: f.gtoken ? f.gtoken.value : "",
      producto: pendiente ? (buscar(pendiente.dataset.id) || {}).nombre || "" : "",
      origen, politica: "v7-2026-12",
    });
    try {
      // Se espera hasta 4 segundos la confirmación y se muestran los precios igual; el envío sigue de fondo y, si no se
      // confirma, se reintenta. Solo se avisa si no hay conexión (ni siquiera sale el envío sin leer la respuesta).
      guardarPendiente(datos);
      const envio = enviarRegistro(datos).catch(async () => {
        await fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", body: datos, keepalive: true });
        reenviar(datos);
      });
      contarPaso("envio");
      await Promise.race([envio, new Promise((listo) => setTimeout(listo, ESPERA_REGISTRO))]);
      envio.catch(() => reenviar(datos));
      try { localStorage.setItem(CLAVE, JSON.stringify({ t: Date.now(), cel })); } catch {}
      $("modal").classList.remove("on");
      const id = pendiente && pendiente.dataset.id;
      pendiente = null;
      mostrar();
      const art = id && document.querySelector(`.prod[data-id="${CSS.escape(id)}"]`);
      if (art) { abrir(art); art.scrollIntoView({ block: "start" }); }
    } catch {
      err.textContent = "No pudimos enviar. Revisá tu conexión e intentá de nuevo.";
    } finally {
      btn.disabled = false; btn.textContent = "Mostrarme dónde está más barato";
    }
  }

  document.querySelector("main").addEventListener("click", (e) => {
    if (e.target.id === "mas") { limite += PASO; return mostrar(); }
    const b = e.target.closest(".ver");
    if (!b) return;
    const art = b.closest(".prod");
    if (registrado() || art.querySelector(".detalle").innerHTML) return abrir(art);
    pendiente = art;
    $("modal").classList.add("on");
    contarPaso("visita"); // por si el toque no se detectó antes: nadie abre el formulario sin haber entrado
    contarPaso("formulario");
    iniciarGoogle();
    // En celular no se enfoca el nombre: abre el teclado y el navegador agranda la página (Brave/iPhone, 08/12),
    // y tapa el botón de Google.
    if (!matchMedia("(pointer: coarse)").matches) $("form").nombre.focus();
  });
  $("chips").addEventListener("click", (e) => {
    const b = e.target.closest(".chip");
    if (!b) return;
    cat = b.dataset.c; limite = PASO; chips(); mostrar();
  });
  let t;
  $("q").addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => { limite = PASO; mostrar(); }, 150); });
  $("form").addEventListener("submit", registrar);
  $("cerrar").addEventListener("click", () => { $("modal").classList.remove("on"); pendiente = null; });

  // 17/12: llegada desde el correo (?registro=1&n=Nombre&ref=correo-...): se abre el registro con el nombre ya puesto;
  // la persona solo escribe su celular y toca el botón (la aceptación sigue debajo del botón). El nombre y el aviso se
  // borran de la dirección, así no quedan a la vista si comparte el enlace.
  if (params.get("registro") === "1" || params.has("n")) {
    const n = (params.get("n") || "").replace(/[^\p{L} .'-]/gu, "").replace(/\s+/g, " ").trim().slice(0, 60);
    if (n) $("form").nombre.value = n;
    if (params.get("registro") === "1" && !registrado()) {
      $("modal").classList.add("on");
      contarPaso("visita");
      contarPaso("formulario");
      iniciarGoogle();
    }
    const limpia = new URLSearchParams(location.search);
    limpia.delete("n"); limpia.delete("registro");
    history.replaceState(null, "", location.pathname + (limpia.toString() ? "?" + limpia : "") + location.hash);
  }

  // Llegó la segunda lista (productos de una sola tienda): se suma sin cerrar lo que la persona tenga abierto.
  function sumarUnicas(unicas) {
    UNICAS = unicas; faltanUnicas = false;
    chips();
    if (!$("q").value.trim() && !cat) return; // la portada no los muestra
    const abiertos = [...document.querySelectorAll(".prod")].filter((a) => a.querySelector(".detalle").innerHTML).map((a) => a.dataset.id);
    mostrar();
    for (const a of document.querySelectorAll(".prod")) if (abiertos.includes(a.dataset.id)) abrir(a);
  }

  contarVisita();
  reenviarPendiente();
  addEventListener("online", reenviarPendiente);

  D.cargar().then(async ({ prods, unicas, fecha, atrasadas }) => {
    PRODS = prods; OFERTAS = D.mejoresOfertas(prods);
    // Página de un producto que no está en la primera lista: puede ser de una sola tienda, hay que esperar la segunda.
    if (PRODUCTO && !PRODS.some((p) => D.mismoNombre(p.nombre, PRODUCTO.nombre))) { UNICAS = await unicas; faltanUnicas = false; }
    const viejas = Object.entries(atrasadas).map(([t, f]) => `${D.TIENDAS[t] || t}, el ${D.fechaLinda(f)}`);  // hoy no respondieron
    if (fecha) $("fecha").textContent = ` el ${D.fechaLinda(fecha)}${viejas.length ? ` (${viejas.join("; ")})` : ""}`;
    if (params.get("q")) $("q").value = params.get("q");
    if (D.CATEGORIAS[params.get("cat")]) cat = params.get("cat");  // viene de una página /precios/<categoría>/
    if (PRODUCTO) {
      FIJO = PRODS.concat(UNICAS).find((p) => D.mismoNombre(p.nombre, PRODUCTO.nombre)) || null;
      if (!FIJO) {
        // Publicación vieja: el producto ya no está en la comparación de esta semana.
        // Busca con las primeras palabras del nombre (marca y modelo), achicando hasta que aparezca algo.
        const pal = PRODUCTO.nombre.split(/\s+/).slice(0, 3);
        while (pal.length > 1 && !PRODS.concat(UNICAS).some((p) => pal.every((w) => p.texto.includes(D.sinAcentos(w))))) pal.pop();
        $("q").value = pal.join(" ");
        $("lista").insertAdjacentHTML("beforebegin", `<div class="aviso-viejo">El precio que viste era del ${esc(D.fechaLinda(PRODUCTO.fecha))}. Mirá los precios de hoy de productos parecidos:</div>`);
      }
    }
    chips(); mostrar();
    if (FIJO && registrado()) { const art = document.querySelector(`.prod[data-id="${CSS.escape(FIJO.id)}"]`); if (art) abrir(art); }
    if (faltanUnicas) unicas.then(sumarUnicas);
  }).catch(() => { $("lista").innerHTML = ""; $("nota").textContent = "No pudimos cargar los precios. Probá recargar la página en un rato."; });
})();
