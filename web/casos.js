// "Pedile un caso a Olfita" (casos.html). El pedido viaja por el registro de siempre, sin tocar la planilla: todos quedan en la
// hoja "Registros", con "CASO K7Q4MA · Samsung A07 128GB" en la columna del producto. Quien ya estaba registrado suma
// una fila sin nombre y con el mismo celular (las personas se cuentan por celular). casos.json dice cuántos casos se eligen y
// cuándo salen (texto libre) y qué videos ya salieron.
(async function () {
  const $ = (id) => document.getElementById(id), CFG = window.CHETEK || {}, form = $("form");
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const lee = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
  const guarda = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
  const CLAVE = "chetek_registro_v1", CLAVE_PEND = "chetek_pendiente_v1", CLAVE_CASO = "chetek_caso_v1"; // las dos primeras, las de app.js
  const params = new URLSearchParams(location.search);
  // El celular de un pedido anterior en este teléfono. Pedir un caso no es el registro: los precios piden el suyo, confirmado (2/1/2027).
  const celular = () => (lee(CLAVE) || {}).cel || (lee(CLAVE_CASO) || {}).cel || "";
  const PRUEBA = location.origin !== CFG.SITIO_URL; // una copia de prueba nunca escribe en la planilla

  // Lo que se manda desde acá lleva "casos" adelante, para contarlo aparte: casos, casos-instagram, casos-tiktok... Si la
  // persona ya venía de otro lado, ese origen no se pisa: lo que haga en el resto de la página se sigue contando ahí.
  const origen = (() => {
    let antes = "";
    try { antes = sessionStorage.getItem("chetek_origen") || ""; } catch {}
    const ref = (params.get("ref") || antes).slice(0, 40);
    const v = /^casos/.test(ref) ? ref : "casos" + (ref && ref !== "directo" ? "-" + ref : "");
    try { if (!antes) sessionStorage.setItem("chetek_origen", v); } catch {}
    return v;
  })();
  const ROBOT = navigator.webdriver || /facebookexternalhit|facebookcatalog|meta-external|googlebot|adsbot|google-inspectiontool|bingbot|yandexbot|applebot|ahrefsbot|semrushbot|bytespider|gptbot|claudebot|headlesschrome|lighthouse/i.test(navigator.userAgent);
  function contarPaso(paso) {
    try {
      if (PRUEBA || ROBOT || !CFG.REGISTRO_URL || lee(CLAVE) || localStorage.getItem("chetek_equipo") || sessionStorage.getItem("chetek_paso_" + paso)) return;
      sessionStorage.setItem("chetek_paso_" + paso, "1");
      fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", keepalive: true, body: new URLSearchParams({ tipo: "paso", paso, origen }) }).catch(() => {});
    } catch {}
  }
  // Como en la portada: cuenta quien toca o se queda 5 segundos con la página a la vista.
  let reloj;
  const medir = () => { clearTimeout(reloj); if (document.visibilityState === "visible") reloj = setTimeout(() => contarPaso("visita"), 5000); };
  document.addEventListener("visibilitychange", medir); medir();
  ["pointerdown", "keydown"].forEach((s) => addEventListener(s, () => contarPaso("visita"), { capture: true, passive: true }));
  form.addEventListener("focusin", () => { contarPaso("visita"); contarPaso("formulario"); });
  // Hasta dónde llega cada quien: se cuenta que escribió algo en el campo, nunca qué escribió.
  const ESCRITO = { producto: 3, nombre: 2, celular: 6 };
  form.addEventListener("input", (e) => {
    const n = e.target.name;
    if (ESCRITO[n] && e.target.value.trim().length >= ESCRITO[n]) contarPaso("caso-" + n);
    if (e.target.getAttribute("aria-invalid")) avisar("");
  });

  let estado = { cupo: "", cuando: "a medida que Olfita los resuelve", casos: {} };
  try { estado = { ...estado, ...(await (await fetch("/casos.json", { cache: "no-cache" })).json()) }; } catch {}

  // ---- sugerencias: solo productos que están en dos tiendas o más ----
  const plano = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  let nombres = null;
  async function traerNombres() {
    if (nombres) return;
    nombres = [];
    try {
      const r = await fetch("/reporte/comparacion.csv");
      if (!r.ok || (r.headers.get("content-type") || "").includes("text/html")) return;
      const cuenta = new Map();
      for (const m of (await r.text()).matchAll(/^g\d+,[a-z]+,("(?:[^"]|"")*"|[^,\n]*),([a-z]+),/gm)) {
        const n = m[1].replace(/^"|"$/g, "").replace(/""/g, '"');
        if (!cuenta.has(n)) cuenta.set(n, new Set());
        cuenta.get(n).add(m[2]);
      }
      nombres = [...cuenta].filter(([, t]) => t.size > 1).map(([n, t]) => ({ n, t: t.size, p: plano(n) })).sort((a, b) => b.t - a.t);
      if (document.activeElement === form.producto) sugerir();
    } catch {}
  }
  function sugerir() {
    const pal = plano(form.producto.value).split(/\s+/).filter(Boolean), s = $("sug");
    const l = pal.length ? (nombres || []).filter((x) => pal.every((w) => x.p.includes(w))).slice(0, 5) : [];
    s.hidden = !l.length || (l.length === 1 && l[0].n === form.producto.value);
    s.innerHTML = l.map((x) => `<button type="button">${esc(x.n)}<small>En ${x.t} tiendas</small></button>`).join("");
  }
  form.producto.addEventListener("focus", traerNombres);
  form.producto.addEventListener("input", sugerir);
  $("sug").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    form.producto.value = b.firstChild.textContent; $("sug").hidden = true;
  });
  document.addEventListener("pointerdown", (e) => { if (!e.target.closest(".busca")) $("sug").hidden = true; });

  // ---- pedir ----
  function celularPY(s) {
    let d = String(s).replace(/\D/g, "");
    if (d.startsWith("595")) d = "0" + d.slice(3);
    if (d.length === 9 && d.startsWith("9")) d = "0" + d;
    return /^09\d{8}$/.test(d) ? "595" + d.slice(1) : null;
  }
  // Código al azar, sin letras ni números que se confundan. Es lo único que se publica de cada caso.
  const nuevoCodigo = () => [...crypto.getRandomValues(new Uint8Array(6))].map((b) => "ACDEFGHJKMNPQRTUVWXY34679"[b % 25]).join("");
  async function mandar(datos) {
    if (PRUEBA) return;
    const corte = new AbortController(), t = setTimeout(() => corte.abort(), 25000);
    try {
      const r = await fetch(CFG.REGISTRO_URL, { method: "POST", body: new URLSearchParams(datos), keepalive: true, signal: corte.signal });
      if ((await r.json()).estado !== "ok") throw new Error("sin confirmar");
    } finally { clearTimeout(t); }
  }
  // ---- Seguir es condición para conseguir un caso (no para ver precios). El botón va después de anotar el pedido, para no cortarlo. Si se sabe de qué red viene, queda solo ese botón ----
  const red = (/instagram|facebook|tiktok|youtube/.exec(origen) || [])[0];
  function unaRed(sola) {
    $("redes").classList.toggle("una", sola); $("otrared").hidden = !sola;
    for (const a of $("redes").children) { a.hidden = sola && a.dataset.red !== red; a.textContent = (sola ? "Seguir en " : "") + { instagram: "Instagram", facebook: "Facebook", tiktok: "TikTok", youtube: "YouTube" }[a.dataset.red]; }
  }
  unaRed(!!red);
  $("otrared").addEventListener("click", () => unaRed(false));

  // El aviso va pegado al campo que hay que corregir, y la página sube hasta ahí. Sin campo (la conexión), queda arriba del botón.
  function avisar(texto, campo) {
    const err = $("err");
    err.textContent = "";
    for (const c of form.querySelectorAll("[aria-invalid]")) c.removeAttribute("aria-invalid");
    if (!texto) return;
    if (!campo) { $("enviar").before(err); err.textContent = texto; return; }
    const caja = campo.closest(".busca, label");
    caja.after(err);
    err.textContent = texto;
    campo.setAttribute("aria-invalid", "true");
    contarPaso("caso-aviso-" + campo.name);
    campo.focus({ preventScroll: true });
    caja.scrollIntoView({ block: "start" });
  }

  let codigo = nuevoCodigo();
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const ya = celular(), producto = form.producto.value.trim().replace(/\s+/g, " ");
    const nombre = form.nombre.value.trim().replace(/\s+/g, " "), cel = ya || celularPY(form.celular.value);
    avisar("");
    if (form.web.value) return; // trampa para robots
    contarPaso("caso-boton");
    if (producto.length < 3) return avisar("Escribí qué producto querés que investigue.", form.producto);
    if (!ya && nombre.length < 2) return avisar("Escribí tu nombre.", form.nombre);
    if (!cel) return avisar("Revisá el celular: tiene que ser un número de Paraguay, por ejemplo 0981 123 456.", form.celular);
    const texto = `CASO ${codigo} · ${producto}`;
    const datos = { id: "caso-" + codigo, nombre: ya ? "" : nombre, celular: cel, alertas: "si", acepto: "si", gtoken: "", producto: texto, usuario: form.usuario.value.trim().slice(0, 60), origen, politica: "v17-2027-01" };
    const b = $("enviar");
    b.disabled = true; b.textContent = "Anotando tu caso...";
    try {
      // Si se corta a la mitad, app.js lo vuelve a mandar en la próxima visita; con el mismo id no se anota dos veces.
      if (!PRUEBA) guarda(CLAVE_PEND, { t: Date.now(), d: new URLSearchParams(datos).toString() });
      await mandar(datos);
      try { localStorage.removeItem(CLAVE_PEND); } catch {}
      if (!ya) contarPaso("envio");
      guarda(CLAVE_CASO, { codigo, producto, cel });
      mostrar(codigo, producto);
    } catch {
      contarPaso("caso-aviso-conexion");
      avisar("No pudimos anotar tu caso. Revisá tu conexión y tocá de nuevo.");
    } finally { b.disabled = false; b.textContent = "Pedir mi caso"; }
  });

  // ---- mi caso ----
  function mostrar(cod, producto) {
    const c = Object.hasOwn(estado.casos, cod) ? estado.casos[cod] : null, enlace = `${CFG.SITIO_URL}/casos?c=${cod}`;
    const p = (c && c.producto) || producto || "";
    form.hidden = true; $("listo").hidden = false; $("sub").hidden = true;
    $("sello").textContent = c ? "Caso resuelto" : "Pedido anotado";
    $("titulo").textContent = c ? "Tu video está listo" : "Olfita recibió tu pedido";
    $("ltit").textContent = p || "Tu caso";
    $("ltxt").textContent = c ? "Estas son las pruebas que encontró Olfita. Compartilo con quien quieras." : `Tu pedido ya está en la lista. Si Olfita lo elige, tu video aparece en tu enlace y en nuestras redes. Los videos salen ${estado.cuando}.`;
    $("video").hidden = !c; $("compartir").hidden = !c; $("seguir").hidden = !!c; $("guardar").hidden = !!c;
    if (c) $("video").src = c.video;
    $("guardar").href = "https://wa.me/?text=" + encodeURIComponent(`Mi caso con Olfita${p ? " (" + p + ")" : ""}. Acá me fijo si salió mi video: ${enlace}`);
    $("precios").href = p ? "/?q=" + encodeURIComponent(p) : "/";
    $("precios").textContent = c ? "Ver en qué tienda está" : "Ver los precios ahora";
    $("compartir").onclick = async () => {
      const datos = { title: "Mi caso con Olfita", text: `Olfita investigó mi caso: ${p}`, url: `${enlace}&ref=caso-compartido` };
      try { if (navigator.share) return await navigator.share(datos); } catch { return; }
      window.open("https://wa.me/?text=" + encodeURIComponent(datos.text + " " + datos.url), "_blank", "noopener");
    };
    scrollTo(0, 0);
  }
  $("otro").addEventListener("click", () => {
    codigo = nuevoCodigo(); form.producto.value = "";
    $("listo").hidden = true; form.hidden = false; $("sub").hidden = false; $("titulo").textContent = "Pedile un caso a Olfita";
    formulario(); scrollTo(0, 0);
  });
  function formulario() {
    const ya = !!celular();
    $("datos").hidden = ya; $("acepta").hidden = ya;
    $("cupo").textContent = estado.cupo;
  }
  formulario();
  // El enlace manda; si no trae código, el último caso pedido en este teléfono.
  const cod = (params.get("c") || "").toUpperCase(), mio = lee(CLAVE_CASO);
  if (/^[A-Z0-9]{6}$/.test(cod)) mostrar(cod, mio && mio.codigo === cod ? mio.producto : "");
  else if (mio && mio.codigo) mostrar(mio.codigo, mio.producto);
})();
