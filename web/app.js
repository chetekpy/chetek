(function () {
  const D = window.ChetekDatos, CFG = window.CHETEK || {};
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const CLAVE = "chetek_registro_v1";
  const registrado = () => { try { return !!localStorage.getItem(CLAVE); } catch { return false; } };
  const params = new URLSearchParams(location.search);
  const origen = params.get("ref") || (document.referrer ? new URL(document.referrer).hostname : "directo");

  let PRODS = [], UNICAS = [], OFERTAS = [], cat = "", pendiente = null;
  const buscar = (id) => PRODS.find((x) => x.id === id) || UNICAS.find((x) => x.id === id);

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
          ? `<div class="pr">${esc(c.cuota.replace(" x ", " × "))}</div><div class="ti">total ${D.gs(c.total)}${c.conTarjeta ? ", sin intereses con tarjeta de banco" : ""}</div>`
          : `<div class="ti">La tienda no publica cuotas</div>`}</div>
      </div>`;
    }
    if (!registrado()) {
      return `<div class="mejores bloq">
        <div class="caja"><div class="et">Más barato al contado</div><div class="pr">Gs. ●.●●●.●●●</div><div class="ti">en 🔒 ●●●●●●</div></div>
        <div class="caja"><div class="et">Más barato en cuotas</div><div class="pr">●● × Gs. ●●●.●●●</div><div class="ti">en 🔒 ●●●●●●</div></div>
      </div>`;
    }
    return `<div class="mejores">
        <div class="caja"><div class="et">Más barato al contado</div><div class="pr">${D.gs(c.contado)}</div><div class="ti">en <b>${esc(p.dondeContado)}</b></div></div>
        <div class="caja"><div class="et">Más barato en cuotas</div>${q
          ? `<div class="pr">${esc(q.cuota.replace(" x ", " × "))}</div><div class="ti">total ${D.gs(q.total)} en <b>${esc(q.tiendaNombre)}</b>${q.conTarjeta ? ", sin intereses con tarjeta de banco" : ""}</div>`
          : `<div class="ti">Ninguna tienda publica cuotas</div>`}</div>
      </div>`;
  }

  function tarjeta(p) {
    const reg = registrado();
    if (p.unica) {
      return `<article class="prod" data-id="${esc(p.id)}">
      <div class="cat">${esc(D.CATEGORIAS[p.categoria] || p.categoria)} · solo en 1 tienda</div>
      <h3>${esc(p.nombre)}</h3>
      ${cajas(p)}
      <div class="ahorro">Ninguna otra tienda que comparamos vende este modelo.</div>
      <div class="detalle"></div>
      <button class="btn ver" type="button">${reg ? "Ver detalle" : "¿En qué tienda y a qué precio? Ver gratis"}</button>
    </article>`;
    }
    return `<article class="prod" data-id="${esc(p.id)}">
      <div class="cat">${esc(D.CATEGORIAS[p.categoria] || p.categoria)} · en ${p.ofertas.length} tiendas</div>
      <h3>${esc(p.nombre)}</h3>
      ${cajas(p)}
      ${p.ahorro > 0 ? `<div class="ahorro">Entre tiendas hay hasta <b>${D.gs(p.ahorro)}</b> de diferencia al contado.</div>` : ""}
      <div class="detalle"></div>
      <button class="btn ver" type="button">${reg ? `Ver las ${p.ofertas.length} tiendas` : "¿Dónde está más barato? Ver gratis"}</button>
    </article>`;
  }

  function tabla(p) {
    const minT = p.mejorCuotas ? p.mejorCuotas.total : null;
    const filas = p.ofertas.map((o) => `<tr>
      <td><a href="${esc(o.url)}" target="_blank" rel="noopener nofollow">${esc(o.tiendaNombre)}</a><div class="t">${esc(o.titulo)}</div></td>
      <td class="${o.contado === p.mejorContado.contado ? "best" : ""}">${o.lista && o.lista > o.contado ? `<s>${D.gs(o.lista)}</s><br>` : ""}${D.gs(o.contado)}</td>
      <td>${o.tieneCuotas ? esc(o.cuota.replace(" x ", " × ")) : '<span class="t">Sin cuotas</span>'}${o.conTarjeta
        ? `<div class="t">sin intereses, con tarjeta${o.bancos ? " " + esc(D.listaO(o.bancos)) : " de banco"}</div>` : ""}</td>
      <td class="${o.total && o.total === minT ? "best" : ""}">${o.total ? D.gs(o.total) : ""}${o.recargo != null ? `<div class="t">${o.recargo >= 0 ? "+" : ""}${Math.round(o.recargo)}% vs. contado</div>` : ""}</td>
    </tr>`).join("");
    return `<table class="tabla"><tr><th>Tienda</th><th>Contado</th><th>Cuota más baja</th><th>Total en cuotas</th></tr>${filas}</table>
      <div class="nota">Nissei: cuotas sin intereses con tarjeta de banco. El resto: crédito propio de la tienda.</div>`;
  }

  function abrir(art) {
    const p = buscar(art.dataset.id);
    const det = art.querySelector(".detalle"), btn = art.querySelector(".ver");
    if (det.innerHTML) { det.innerHTML = ""; btn.textContent = p.unica ? "Ver detalle" : `Ver las ${p.ofertas.length} tiendas`; return; }
    det.innerHTML = tabla(p);
    btn.textContent = "Ocultar";
  }

  function mostrar() {
    const q = D.sinAcentos($("q").value.trim());
    let lista, unicas = [];
    if (!q && !cat) {
      lista = OFERTAS;
      $("titulo").textContent = "Las mejores ofertas de la semana";
      $("nota").textContent = "Los productos con más diferencia de precio entre tiendas. Buscá cualquier otro arriba.";
    } else {
      const pal = q.split(/\s+/).filter(Boolean);
      lista = PRODS.filter((p) => (!cat || p.categoria === cat) && pal.every((w) => p.texto.includes(w)))
        .sort((a, b) => b.ofertas.length - a.ofertas.length || a.mejorContado.contado - b.mejorContado.contado);
      unicas = UNICAS.filter((p) => (!cat || p.categoria === cat) && pal.every((w) => p.texto.includes(w)))
        .sort((a, b) => a.nombre.localeCompare(b.nombre));
      $("titulo").textContent = cat && !q ? D.CATEGORIAS[cat] : "Resultados";
      $("nota").textContent = lista.length ? `${lista.length} producto${lista.length > 1 ? "s" : ""} en 2 o más tiendas.` : "";
    }
    let html = lista.length ? lista.slice(0, 60).map(tarjeta).join("")
      : unicas.length ? "" : `<div class="vacio">No encontramos ese producto todavía. Probá con otra palabra (por ejemplo, solo la marca).</div>`;
    if (unicas.length) {
      html += `<h2 class="sub-unica">Solo en 1 tienda</h2>
        <div class="nota">${unicas.length} producto${unicas.length > 1 ? "s" : ""} que vende una sola de las tiendas que comparamos.${unicas.length > 60 ? " Mostramos 60: escribí la marca o el modelo para encontrar el tuyo." : ""}</div>`
        + unicas.slice(0, 60).map(tarjeta).join("");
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

  async function registrar(ev) {
    ev.preventDefault();
    const f = ev.target, err = $("err");
    err.textContent = "";
    const nombre = f.nombre.value.trim().replace(/\s+/g, " ");
    const cel = celularPY(f.celular.value);
    if (f.web.value) return; // trampa para robots
    if (nombre.length < 3) return (err.textContent = "Escribí tu nombre.");
    if (!cel) return (err.textContent = "Revisá el celular: tiene que ser un número de Paraguay, por ejemplo 0981 123 456.");
    if (!f.acepto.checked) return (err.textContent = "Para seguir, marcá que aceptás la política de privacidad.");
    if (!CFG.REGISTRO_URL) return (err.textContent = "El registro todavía no está habilitado. Volvé a intentar en unos días.");
    const btn = $("enviar");
    btn.disabled = true; btn.textContent = "Enviando...";
    const datos = new URLSearchParams({
      nombre, celular: cel, alertas: f.alertas.checked ? "si" : "no", acepto: "si",
      producto: pendiente ? (buscar(pendiente.dataset.id) || {}).nombre || "" : "",
      origen, politica: "v1-2026-11",
    });
    try {
      await fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", body: datos });
      try { localStorage.setItem(CLAVE, JSON.stringify({ t: Date.now() })); } catch {}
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

  $("lista").addEventListener("click", (e) => {
    const b = e.target.closest(".ver");
    if (!b) return;
    const art = b.closest(".prod");
    if (registrado() || art.querySelector(".detalle").innerHTML) return abrir(art);
    pendiente = art;
    $("modal").classList.add("on");
    $("form").nombre.focus();
  });
  $("chips").addEventListener("click", (e) => {
    const b = e.target.closest(".chip");
    if (!b) return;
    cat = b.dataset.c; chips(); mostrar();
  });
  let t;
  $("q").addEventListener("input", () => { clearTimeout(t); t = setTimeout(mostrar, 150); });
  $("form").addEventListener("submit", registrar);
  $("cerrar").addEventListener("click", () => { $("modal").classList.remove("on"); pendiente = null; });

  D.cargar().then(({ prods, unicas, fecha }) => {
    PRODS = prods; UNICAS = unicas || []; OFERTAS = D.mejoresOfertas(prods);
    if (fecha) $("fecha").textContent = ` el ${D.fechaLinda(fecha)}`;
    if (params.get("q")) $("q").value = params.get("q");
    chips(); mostrar();
  }).catch(() => { $("nota").textContent = "No pudimos cargar los precios. Probá recargar la página en un rato."; });
})();
