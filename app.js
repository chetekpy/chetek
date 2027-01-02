// Portada, páginas de producto (p/<slug>/) y "¿Lo viste en redes?" (visto.html). Diseño nuevo del 23/12/2026.
(async function () {
  const $ = (id) => document.getElementById(id);
  // Páginas p/<slug>/ hechas antes del diseño nuevo (las de productos que ya no se comparan no se rehacen): se cambia el
  // cuerpo por el de la portada, con el producto arriba.
  if (!$("mas")) {
    try {
      const doc = new DOMParser().parseFromString(await (await fetch("/index.html")).text(), "text/html"), de = (id) => doc.getElementById(id);
      if (!de("caso")) throw new Error("sin portada");
      const viejo = document.querySelector('link[href$="estilo.css"]');
      const css = Object.assign(document.createElement("link"), { rel: "stylesheet", href: "/chetek.css?v=47d7a9a9" });
      await new Promise((listo) => { css.onload = css.onerror = listo; document.head.append(css); });
      if (viejo) viejo.remove();
      const barra = document.createElement("div"), main = document.createElement("main"), hero = de("hero");
      barra.className = "barra promesa"; barra.innerHTML = '<div class="ancho"><a class="marca" href="/">Chetek<span>.</span></a><p>Olfita sale a buscar los precios y te trae las pruebas.</p><img src="/img/inspectora-olfatea.svg" width="738" height="1014" alt=""></div>';
      hero.querySelectorAll(".marca,.olfita,h1,.sub").forEach((x) => x.remove());
      hero.querySelector(".ancho").insertAdjacentHTML("afterbegin", '<p class="otro">¿Buscás otro producto?</p>');
      main.append(de("caso"), de("lema"), hero, de("mas"));
      document.body.className = "llegada";
      document.body.replaceChildren(barra, main, doc.querySelector(".fin"), de("modal"));
    } catch { return; } // queda la página vieja, con su precio y sus enlaces
  }
  // El navegador guarda los archivos 4 horas: en una página p/<slug>/ hecha antes puede venir un datos.js viejo.
  const VERSION = "47d7a9a9"; // la pone herramientas/version_web.py
  if (!window.ChetekDatos || ChetekDatos.version !== VERSION) await new Promise((listo) => {
    document.head.append(Object.assign(document.createElement("script"), { src: "/datos.js?v=47d7a9a9", onload: listo, onerror: listo }));
  });
  const D = window.ChetekDatos, CFG = window.CHETEK || {};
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
  if (params.get("final") === "olfita" && $("hero")) {
    try { if (!registrado()) localStorage.setItem(CLAVE, JSON.stringify({ t: Date.now(), cel: "" })); } catch {}
    const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
    $("hero").insertAdjacentHTML("beforebegin", `<section class="final">
      <video src="/img/final-olfita.mp4" poster="/img/final-olfita.webp" width="720" height="480" muted playsinline ${quieto ? "controls" : "autoplay"} aria-label="Olfita vence a Precio Caro"></video>
      <h2>¡Salvaste a Olfita!</h2>
      <p>Precio Caro salió corriendo. Ya tenés tu registro: buscá lo que querés comprar y mirá dónde está más barato.</p>
    </section>`);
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
  // Lo mismo, corto, para el mensaje a Olfita: "l.facebook.com" es facebook; "directo" no dice nada.
  const deDonde = origen === "directo" ? "" : origen.includes(".") ? (/instagram|facebook|tiktok|youtube|google/.exec(origen) || [""])[0] : origen.toLowerCase().replace(/[^a-z0-9_-]/g, "").slice(0, 30);

  // 12/12: quien llega de un anuncio ve gratis la tienda de la cuota del anuncio (lo que el anuncio promete); el
  // registro queda para ver todas las tiendas y el contado. Embudo del 10-11/12: 93 entradas, 5 abrieron el formulario.
  const DESDE_ANUNCIO = /^ads-/.test(origen);

  // Cuenta cada paso (entró, abrió el formulario, lo envió) una vez por pestaña, sin datos personales: solo el paso y
  // de dónde llegó. No cuenta a quien ya se había registrado.
  // Robots conocidos (Meta abre los enlaces de los anuncios para revisarlos). Nombres completos y no "bot" a secas:
  // hay celulares marca Cubot.
  const ROBOT = navigator.webdriver || /facebookexternalhit|facebookcatalog|meta-external|googlebot|adsbot|google-inspectiontool|bingbot|yandexbot|applebot|ahrefsbot|semrushbot|bytespider|gptbot|claudebot|headlesschrome|lighthouse/i.test(navigator.userAgent);
  // Los pasos "revelacion" y "compartir" los cuenta también quien ya se registró (siempre). La planilla los ignora hasta que
  // se le sumen esas dos columnas (ver registro/apps-script.gs).
  // 1/1/2027: "toco" (tocó, deslizó o escribió: los robots que abren los enlaces recién publicados esperan quietos más de 5
  // segundos y suman en "visita"), "busco" (usó el buscador, una categoría o tocó un producto), "precio" (tuvo a la vista los precios del
  // producto que eligió o al que llegó) y "olfita" (tocó el botón del WhatsApp). Se cuenta que lo hizo; qué producto va aparte (contarInteres).
  function contarPaso(paso, siempre = false) {
    if (!CFG.REGISTRO_URL || ROBOT || (registrado() && !siempre)) return;
    try {
      // Ni copias de prueba ni teléfonos del equipo (/?equipo=1), igual que contarSalida().
      if (location.origin !== CFG.SITIO_URL || localStorage.getItem("chetek_equipo")) return;
      if (sessionStorage.getItem("chetek_paso_" + paso)) return;
      sessionStorage.setItem("chetek_paso_" + paso, "1");
    } catch { return; }
    fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", keepalive: true, body: new URLSearchParams({ tipo: "paso", paso, origen }) }).catch(() => {});
  }

  // Personas (1/1/2027): una vez por día en cada navegador, también quien ya se registró. En el teléfono queda solo la fecha
  // de la última visita, sin ningún código que identifique: con ella se sabe si es nueva, si vuelve y si es su primera vez
  // en la semana o en el mes, y se manda solo eso. Aproximado: otro navegador, o borrar los datos, cuenta de nuevo.
  // Solo cuando la persona toca, desliza o escribe: así no entran los robots que dejan la página abierta.
  const CLAVE_ULTIMA = "chetek_ultima_visita";
  function contarPersona() {
    try {
      if (!CFG.REGISTRO_URL || ROBOT || location.origin !== CFG.SITIO_URL || localStorage.getItem("chetek_equipo")) return;
      const hoy = new Date(Date.now() - 3 * 36e5).toISOString().slice(0, 10); // el día de Paraguay (siempre UTC-3)
      const ultima = localStorage.getItem(CLAVE_ULTIMA) || "";
      if (ultima >= hoy) return;
      localStorage.setItem(CLAVE_ULTIMA, hoy);
      const d = new Date(hoy), lunes = new Date(d - ((d.getUTCDay() + 6) % 7) * 864e5).toISOString().slice(0, 10), ya = registrado();
      const sino = (x) => (x ? "si" : "no");
      fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", keepalive: true, body: new URLSearchParams({ tipo: "persona", origen,
        registrada: sino(ya), nueva: sino(!ultima && !ya), semana: sino(ultima < lunes), mes: sino(ultima < hoy.slice(0, 7)) }) }).catch(() => {});
    } catch {}
  }

  // Qué se busca y qué se mira (1/1/2027): solo totales por día. No lleva origen, celular ni nada de la visita, así no se puede
  // unir a una persona. Una vez por cosa en cada página abierta, y solo después de un gesto de verdad (humano).
  // clase: "busqueda", "sin-resultado", "producto", "categoria" o "filtro".
  let humano = false;
  const INTERES = new Set();
  function contarInteres(clase, detalle, categoria = "") {
    try {
      if (!CFG.REGISTRO_URL || ROBOT || !humano || !detalle || location.origin !== CFG.SITIO_URL || localStorage.getItem("chetek_equipo")) return;
      const clave = [clase, detalle, categoria].join("|");
      if (INTERES.has(clave)) return;
      INTERES.add(clave);
      fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", keepalive: true, body: new URLSearchParams({ tipo: "interes", clase, detalle: detalle.slice(0, 120), categoria }) }).catch(() => {});
    } catch {}
  }
  const contarMirado = () => { if (CHEQUEADO && P) contarInteres("producto", P.nombre, P.categoria); };
  // Lo que se escribe en el buscador puede ser cualquier cosa. Si parece un dato de alguien (correo, enlace, teléfono, cédula,
  // dirección, nombre) no sale del teléfono. Un nombre que también es palabra de un producto ("Oliver") sí vale.
  const NOMBRES = new Set(`juan jose maria carlos luis jorge miguel angel pedro pablo diego fernando ricardo roberto eduardo francisco antonio manuel marcos mario
    martin javier gustavo hugo oscar ruben sergio raul victor daniel david rodrigo sebastian matias nicolas lucas mateo santiago gabriel alejandro alberto alfredo
    andres ariel arnaldo arturo augusto cesar christian cristian claudio derlis edgar emilio enrique ernesto esteban fabian federico felix gerardo gilberto
    guillermo ignacio isaac ismael ivan joaquin joel jonathan leonardo marcelo mauricio milciades nelson nestor osvaldo orlando osmar ramon rafael richard rolando
    ronaldo samuel tomas walter wilson ana rosa carmen laura lucia sofia gloria graciela patricia claudia andrea adriana alicia beatriz blanca carolina cecilia
    cynthia diana elena elizabeth elsa estela fatima gabriela gladys isabel jessica julia juana karen karina katherine leticia lidia liliana liz lorena lourdes
    luz magdalena marcela mariana marlene marta mercedes miriam mirta monica nancy natalia nidia noelia norma olga paola raquel romina ruth sandra silvia sonia
    susana teresa valeria vanessa veronica viviana ximena yolanda gonzalez benitez martinez lopez gimenez vera duarte ramirez villalba fernandez rojas acosta ayala
    rodriguez ortiz caceres gomez romero ruiz baez sanchez galeano nunez perez cabrera cardozo bogado mendoza aquino chavez franco torres riveros garcia
    aguilera medina sosa ortega britez insfran amarilla espinola ferreira alvarez barrios centurion colman davalos escobar estigarribia figueredo florentin
    garay godoy jara ledesma leiva lezcano maldonado mareco meza morinigo ojeda olmedo ovelar paredes penayo portillo quintana recalde rolon samaniego silva
    valdez valiente vargas vazquez velazquez zarate zarza calle avenida avda barrio cedula telefono ruc`.split(/\s+/));
  function busquedaLimpia(texto) {
    const t = D.sinAcentos(String(texto)).toLowerCase().replace(/\s+/g, " ").trim();
    if (t.length < 3 || /@|https?:|www\.|\.com\b|\d(?:[\s.()/-]*\d){5,}/.test(t)) return "";
    const pal = t.replace(/[^a-z0-9 .,"+/-]/g, " ").split(/\s+/).filter(Boolean);
    if (!pal.length || pal.length > 8) return ""; // una frase larga no es una búsqueda
    const raras = pal.filter((w) => NOMBRES.has(w.replace(/[^a-z]/g, "")));
    if (raras.length && !todos().some((p) => raras.every((w) => p.texto.split(/[^a-z0-9]+/).includes(w)))) return "";
    return pal.join(" ").slice(0, 40).trim();
  }
  // "Sin resultado" recién cuando llegó la segunda tanda de productos: antes puede estar todavía en camino.
  async function contarBusqueda(texto) {
    if (faltanUnicas && !encontrar(texto, "").length) { await unicasListas; await new Promise((r) => setTimeout(r)); if (faltanUnicas) return; }
    const t = busquedaLimpia(texto);
    if (t) contarInteres(encontrar(texto, "").length ? "busqueda" : "sin-resultado", t);
  }

  // Cuántas veces se tocó el enlace de cada tienda: solo tienda, categoría y si ahí estaba la cuota o el contado más bajo.
  // Ni producto, ni origen, ni nada de la persona. Una vez por producto y tienda en cada visita.
  // No cuenta copias de prueba (otra dirección) ni los teléfonos del equipo: se marcan una vez abriendo /?equipo=1, y
  // /?equipo=0 los desmarca. El parámetro se borra de la dirección, para no pasarlo al compartir.
  if (/^[01]$/.test(params.get("equipo") || "")) {
    try { params.get("equipo") === "1" ? localStorage.setItem("chetek_equipo", "1") : localStorage.removeItem("chetek_equipo"); } catch {}
    const limpia = new URLSearchParams(location.search);
    limpia.delete("equipo");
    history.replaceState(null, "", location.pathname + (limpia.toString() ? "?" + limpia : "") + location.hash);
  }
  function contarSalida(p, o) {
    try {
      if (!CFG.REGISTRO_URL || ROBOT || location.origin !== CFG.SITIO_URL || localStorage.getItem("chetek_equipo")) return;
      const clave = "chetek_salida_" + p.nombre + "|" + o.tienda;
      if (sessionStorage.getItem(clave)) return;
      sessionStorage.setItem(clave, "1");
      const { cuota, contado } = gana(p, o);
      fetch(CFG.REGISTRO_URL, { method: "POST", mode: "no-cors", keepalive: true,
        body: new URLSearchParams({ tipo: "salida", tienda: o.tienda, categoria: p.categoria, cuota: cuota ? "si" : "no", contado: contado ? "si" : "no" }) }).catch(() => {});
    } catch {} // el enlace lo abre el navegador: si esto falla, no se entera nadie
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
    const gesto = (e) => {
      if (!e.isTrusted) return;
      senales.forEach((s) => removeEventListener(s, gesto, true));
      humano = true;
      contarPaso("visita");
      contarPaso("toco");
      contarPersona();
      contarMirado(); // quien llegó directo a un producto
    };
    senales.forEach((s) => addEventListener(s, gesto, { capture: true, passive: true }));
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

  // "Vio los precios": las cajas del producto que eligió (o al que llegó) estuvieron a la vista un segundo, sin nada encima.
  // El ejemplo que la portada muestra sola no cuenta. Va después de "toco": quien no tocó nada puede ser un robot.
  function contarPrecio() {
    let seguidas = 0;
    const reloj = setInterval(() => {
      const c = $("cajas");
      if (!c || registrado()) return clearInterval(reloj);
      const r = c.getBoundingClientRect(), alto = Math.min(r.bottom, innerHeight) - Math.max(r.top, 0);
      const seVen = CHEQUEADO && P && !olfateo && !document.hidden && !$("modal").classList.contains("on") && r.height > 0 && alto >= r.height / 2;
      seguidas = seVen ? seguidas + 1 : 0;
      try { if (seguidas < 3 || !sessionStorage.getItem("chetek_paso_toco")) return; } catch { return clearInterval(reloj); }
      clearInterval(reloj);
      contarPaso("precio");
    }, 500);
  }

  const PRODUCTO = window.CHETEK_PRODUCTO || null; // lo pone la página p/<slug>/index.html
  const VISTO = !!window.CHETEK_VISTO;             // lo pone visto.html
  const PASO = 48, SUGERENCIAS = 7;
  // P: el producto que se está mostrando. FIJO: el de la página p/<slug>/ a la que se llegó.
  // CHEQUEADO: la persona ya registrada eligió este producto (no es el que la portada muestra sola).
  let CHEQUEADO = false;
  let PRODS = [], UNICAS = [], faltanUnicas = true, PORTADA = [], P = null, FIJO = null, pendiente = null;
  let q = "", cat = "", limite = PASO, fechaPrecios = "", viejo = "", SLUGS = new Map();
  const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const irA = (id) => $(id).scrollIntoView({ block: "start", behavior: quieto ? "auto" : "smooth" });
  const num = (n) => D.gs(n).replace("Gs. ", "");
  const corta = (iso) => D.fechaLinda(iso).slice(0, 5);
  const todos = () => PRODS.concat(UNICAS);
  const nCuotas = (o) => { const m = /(\d+)\s*x/i.exec(o.cuota || ""); return m ? m[1] : ""; };
  const montoCuota = (o) => { if (o.conTarjeta) return null; const m = /(\d+)\s*x\s*Gs\.?\s*([\d.]+)/i.exec(o.cuota || ""); return m ? +m[2].replace(/\./g, "") : null; };
  const lista = (a) => (a.length > 1 ? a.slice(0, -1).join(", ") + " y " + a[a.length - 1] : a[0] || "");
  // Olfita destapa la tienda en cada producto (23/12): estar registrada no alcanza, hay que tocar una vez en cada uno.
  // Lo destapado queda solo en el teléfono, no va a la planilla, y se vuelve a tapar cuando cambian los precios.
  const CLAVE_DEST = "chetek_destapados_v1", DESTAPADOS = new Map(); // nombre -> lo que eligió ("cuotas", "contado" o "")
  function traerDestapados() {
    try {
      const d = JSON.parse(localStorage.getItem(CLAVE_DEST));
      if (d && d.f === fechaPrecios) for (const [n, como] of d.l) if (!DESTAPADOS.has(n)) DESTAPADOS.set(n, como);
    } catch {}
  }
  function recordarDestapado(p) {
    traerDestapados(); // puede haber otros, de otra pestaña
    DESTAPADOS.set(p.nombre, ELEGIDO.get(p.id) || "");
    try { localStorage.setItem(CLAVE_DEST, JSON.stringify({ f: fechaPrecios, l: [...DESTAPADOS] })); } catch {}
  }
  // ¿Se ve la respuesta? Sin stock en ninguna tienda no hay nada que destapar: con el registro alcanza.
  const seVe = (p) => registrado() && (!p.conStock || DESTAPADOS.has(p.nombre));
  const enTiendas = (p) => (p.ofertas.length === 1 ? "en una sola tienda" : `en ${p.ofertas.length} tiendas`);
  // Hay productos de una sola tienda con el mismo nombre (varias "TV Win 50"): la cuota en el enlace dice cuál es.
  const enlace = (p, ref) => {
    const s = SLUGS.get(p.nombre), mas = [s ? "" : "q=" + encodeURIComponent(p.nombre), p.unica && p.cuotaGancho ? "cuota=" + p.cuotaGancho.monto : "", ref ? "ref=" + encodeURIComponent(ref) : ""].filter(Boolean).join("&");
    return (s ? `/p/${s}/` : "/") + (mas ? "?" + mas : "");
  };
  function porNombre(nombre) {
    const l = todos().filter((x) => D.mismoNombre(x.nombre, nombre)), c = +new URLSearchParams(location.search).get("cuota");
    return (c && l.find((x) => x.unica && x.cuotaGancho && x.cuotaGancho.monto === c)) || l[0];
  }

  // "La misma heladera", según cómo empieza el nombre (en celulares el nombre empieza con la marca).
  const MISMO = {
    tv: "La misma tele", heladera: "La misma heladera", congelador: "El mismo congelador", horno: "El mismo horno", anafe: "El mismo anafe",
    cocina: "La misma cocina", microondas: "El mismo microondas", campana: "La misma campana", lavavajillas: "El mismo lavavajillas",
    licuadora: "La misma licuadora", cafetera: "La misma cafetera", freidora: "La misma freidora", aspiradora: "La misma aspiradora",
    plancha: "La misma plancha", sandwichera: "La misma sandwichera", batidora: "La misma batidora", hervidora: "La misma hervidora",
    mixer: "El mismo mixer", lavarropa: "El mismo lavarropas", lavarropas: "El mismo lavarropas", ventilador: "El mismo ventilador",
    aire: "El mismo aire", climatizador: "El mismo climatizador", moto: "La misma moto", sommier: "El mismo sommier", colchon: "El mismo colchón",
    silla: "La misma silla", sofa: "El mismo sofá", ropero: "El mismo ropero", mesa: "La misma mesa", escritorio: "El mismo escritorio",
    parlante: "El mismo parlante", speaker: "El mismo parlante", auricular: "El mismo auricular", barra: "La misma barra de sonido",
    minicomponente: "El mismo minicomponente",
  };
  const mismo = (p) => (p.categoria === "celulares" ? "El mismo celular" : MISMO[D.sinAcentos(p.nombre).split(/\s+/)[0]] || "El mismo producto");

  // ---- el producto ----
  // Ya destapado, el cierre: la que chequeó es ella y Olfita le trae las pruebas (la tabla, con fecha y enlaces).
  function cierre(p) {
    const n = p.ofertas.length;
    return n === 1 ? "Olfita lo encontró en una sola tienda. Esta es la prueba."
      : `Ya chequeaste ${n} tiendas. ${p.conStock ? "" : "Por ahora ninguna lo tiene en stock. "}Estas son las pruebas.`;
  }
  // Sin registro, la foto de la tienda más barata la delataría (datos.js): si no hay otra, va el dibujo de la categoría.
  // Con registro sirve cualquiera (1/1/2027: antes, lo de una sola tienda salía siempre sin foto).
  const foto = (p) => (registrado() ? p.imagenReg : p.imagen);
  // Si una foto no carga, la de otra tienda y, si ninguna sirve, el dibujo. `fotos` ya viene sin las que delatan a la más barata.
  const otras = (p) => (p.fotos || []).filter((f) => f !== foto(p)).slice(0, 3);
  document.addEventListener("error", (e) => {
    const i = e.target, quedan = i.dataset && i.dataset.otras ? i.dataset.otras.split("\n") : [];
    if (i.tagName !== "IMG" || !quedan.length) return;
    i.src = quedan.shift();
    i.dataset.otras = quedan.join("\n");
  }, true);
  const dibujo = (p) => `/img/cat/${p.categoria}.svg`;
  function cabeza(p) {
    const cerrado = seVe(p) && (p.conStock || CHEQUEADO);
    $("nombre").innerHTML = `<span class="sobre">${esc(p.visible)}, ${cerrado && fechaPrecios ? `precios del ${D.fechaLinda(fechaPrecios)}` : enTiendas(p)}</span> ` + (
      cerrado ? cierre(p)
      : p.unica ? "Por ahora lo encontramos en una sola tienda"
      : !p.conStock ? "Por ahora no hay stock en ninguna tienda"
      : p.ahorro > 0 ? `${mismo(p)}, <span class="nb">${D.gs(p.ahorro)}</span> de diferencia al contado`
      : `${mismo(p)}, el mismo precio al contado`);
    const f = $("foto");
    const src = foto(p);
    f.hidden = !src; f.alt = src ? p.visible : "";
    if (f.getAttribute("src") === (src || null)) return;
    // La foto anterior sigue a la vista hasta que llega la nueva: se esconde (dejando su lugar) para que no quede con otro nombre.
    f.style.visibility = "hidden";
    f.onload = () => { f.style.visibility = ""; };
    const mas = otras(p);
    f.onerror = () => { if (mas.length) f.src = mas.shift(); else f.hidden = true; };
    if (src) f.src = src; else f.removeAttribute("src");
  }

  // Sin registro no se ve la tienda ni el contado. Dos excepciones de siempre: quien llega de un anuncio ve la tienda de
  // la cuota prometida, y si no hay cuotas se ve el contado (sin decir dónde).
  // Lo de una sola tienda (Stefan, 2/1/2027): se ve la cuota con su plazo, y se tapan la tienda (siempre, también para quien
  // llega de un anuncio) y el contado. Si el total de las cuotas es el contado, el total tampoco se dice.
  const tapa = (w) => `<span class="tapa" style="width:${w}px" role="img" aria-label="${registrado() ? "Se ve al tocar el botón" : "Se ve al registrarte"}"></span>`;
  function caja(titulo, precio, detalle, donde, clase = "", aparte = "") {
    return `<div class="cj${clase}">${clase ? '<img class="lupi" src="/img/lupi.webp" width="71" height="74" alt="">' : ""}<small>${titulo}</small>${precio ? `<strong>${precio}</strong>` : ""}${detalle ? `<p>${detalle}</p>` : ""}${donde ? `<p class="en">En ${donde}</p>` : ""}${aparte ? `<p class="tj">${aparte}</p>` : ""}</div>`;
  }
  function cajas(p) {
    const reg = seVe(p), g = p.cuotaGancho, c = p.mejorContado, m = p.mejorCuotas;
    const donde = (txt) => (reg ? esc(txt) : tapa(120));
    const menos = reg && p.ahorro > 0 ? // sin registro ya lo dice el título
       `${D.gs(p.ahorro)} menos que en la más cara` : "";
    const contado = caja(p.unica ? "Precio al contado" : "Más barato al contado", reg || (!g && !p.unica) ? (p.unica ? D.gs(c.contado) : `<span class="cartel bueno">${D.gs(c.contado)}</span>`) : "Gs. " + tapa(130), menos, donde(p.dondeContado));
    const conTarjeta = (o) => `Con tarjeta de banco: ${nCuotas(o)} cuotas sin intereses`;
    if (g) {
      const total = reg || !p.unica || g.total > p.desde ? ` <span class="nb">Total ${D.gs(g.total)}</span>` : "";
      const iguales = lista(p.ofertas.filter((o) => o.valeCuota && montoCuota(o) === g.monto && +nCuotas(o) === g.n).map((o) => o.tiendaNombre));
      // Con tarjeta puede haber una con menor total: va como dato aparte, y la tienda solo con registro.
      const aparte = reg && m && m.conTarjeta ? `${conTarjeta(m)} en ${esc(m.tiendaNombre)}` : "";
      return caja("Cuota más baja", p.unica ? D.gs(g.monto) : `<span class="cartel bueno">${D.gs(g.monto)}</span>`, `por mes, ${g.n} cuotas.${total}<br>Con crédito de la tienda`,
        deAnuncio(p) && !reg ? esc(g.oferta.tiendaNombre) : donde(iguales || g.oferta.tiendaNombre), " b", aparte) + contado;
    }
    if (m && m.conTarjeta) return caja("En cuotas", `${nCuotas(m)} cuotas`, "sin intereses, con tarjeta de banco", donde(m.tiendaNombre), " b") + contado;
    if (m) return caja("Más barato en cuotas", reg ? esc(m.cuota.replace(" x ", " × ")) : "Gs. " + tapa(130), reg ? `Total ${D.gs(m.total)}` : "", donde(m.tiendaNombre), " b") + contado;
    return contado + caja("En cuotas", "", "Sin precio en cuotas", "");
  }

  // En qué gana esa oferta. Con una sola tienda no hay comparación: no gana nadie.
  function gana(p, o) {
    if (p.unica || !o.valeCuota) return { cuota: false, contado: false };
    return { cuota: !!p.cuotaGancho && montoCuota(o) === p.cuotaGancho.monto, contado: o.vale && o.contado === p.mejorContado.contado };
  }

  // El semáforo sin decir qué tienda es cada una: cuántas hay de cada color y entre qué cuotas. Nunca el contado.
  const COLOR = { bueno: "Bueno", medio: "Medio", caro: "Caro" }, SENAL = { bueno: "✓", medio: "=", caro: "▲" };
  function panel(p) {
    const s = D.semaforo(p, "cuotas");
    if (!s) return "";
    const filas = Object.keys(COLOR).map((c) => {
      const l = s.lista.filter((x) => x.color === c);
      if (!l.length) return "";
      const de = l[0].monto, varios = l[l.length - 1].monto > de;
      return `<li><span class="nivel"><b>${SENAL[c]} ${COLOR[c]}</b><small>${l.length} tienda${l.length > 1 ? "s" : ""}${varios ? ", desde" : ""}</small></span><span class="cartel ${c}">${D.gs(de)}</span></li>`;
    }).join("");
    return `<h3>¿Buen precio o caro?</h3><p>Cuota por mes en ${s.lista.length} tiendas, todas a ${s.n} cuotas.</p><ul>${filas}</ul><p class="regla">Caro: 20% más que la cuota más baja, o más.</p>`;
  }

  function tabla(p) {
    // Resaltado: el contado y la cuota más bajos. Sin stock, outlet y últimas unidades no ganan, y lo dicen.
    const montos = p.ofertas.filter((o) => o.valeCuota).map(montoCuota).filter((x) => x != null);
    const minC = montos.length ? Math.min(...montos) : null;
    // Se pinta la columna que eligió (cuotas, si no eligió) y las filas van de la más baja a la más alta de esa columna.
    const elegida = eligio(p) === "contado" || !D.semaforo(p, "cuotas") ? "contado" : "cuotas", s = D.semaforo(p, elegida);
    const SEM = { cuotas: new Map(), contado: new Map() };
    if (s) { SEM[elegida] = new Map(s.lista.map((x) => [x.o, x])); SEM[elegida].n = s.n; }
    const luz = (x) => `<span class="cartel ${x.color}">${num(x.monto)}</span>`;
    const masQue = (x) => `${x.color}${x.mas ? ` +${x.mas}%` : ""}`;
    // Ninguna queda sin clasificar (Stefan, 30/12): la que no se compara va en gris y dice por qué. Al elegir
    // cuotas, las tiendas sin crédito propio (solo tarjeta de banco o solo contado) van al fondo, en un grupo aparte.
    const porTarjeta = (o) => elegida === "cuotas" && o.conTarjeta;
    const sinCredito = (o) => elegida === "cuotas" && (o.conTarjeta || montoCuota(o) == null);
    const motivo = (o) => sinCredito(o) ? "solo contado" : o.sinStock ? "sin stock" : elegida === "contado" ? (o.sinContado ? "solo cuotas" : o.aviso ? o.aviso.toLowerCase() : "único precio")
      : o.aviso ? o.aviso.toLowerCase() : `otro plazo: ${nCuotas(o)} cuotas`;
    const gris = (o, monto) => monto ? `<span class="cartel gris">${monto}</span><small>${esc(motivo(o))}</small>` : `<span class="cartel gris dice-por-que">${esc(motivo(o))}</span>`;
    // Primero las de color, después las grises y al fondo las sin crédito propio. En cada parte manda la cuota (o el
    // contado, si eligió eso).
    const grupo = (o) => (SEM[elegida].has(o) ? 0 : porTarjeta(o) ? 2 : sinCredito(o) ? 3 : 1);
    const puesto = (o) => (SEM[elegida].has(o) ? SEM[elegida].get(o).monto : elegida === "contado" ? (o.sinContado ? Infinity : o.contado) : sinCredito(o) ? 0 : montoCuota(o));
    const filas = p.ofertas.map((o, i) => ({ o, i })).sort((a, b) => grupo(a.o) - grupo(b.o) || (puesto(a.o) === puesto(b.o) ? a.i - b.i : puesto(a.o) - puesto(b.o)));
    const primera = filas.find(({ o }) => sinCredito(o));
    const marca = (gana, txt) => (gana ? `<span class="cartel bueno">${txt}</span><small>el más bajo</small>` : txt);
    return `<tr><th>Tienda</th><th>Al contado</th><th>${SEM.cuotas.n ? `Por mes, a ${SEM.cuotas.n} cuotas` : "Por mes"}</th></tr>` + filas.map(({ o, i }) => {
      const aviso = SEM[elegida].has(o) || sinCredito(o) ? (o.sinStock ? "Sin stock" : o.aviso) : ""; // en gris ya lo dice el cartel
      const cuota = SEM.cuotas.has(o) ? luz(SEM.cuotas.get(o)) + `<small>${masQue(SEM.cuotas.get(o))}</small>` : o.conTarjeta ? `${porTarjeta(o) ? `<span class="cartel gris">${nCuotas(o)} cuotas</span><small>` : `<small>${nCuotas(o)} cuotas<br>`}con tarjeta${o.bancos ? " " + esc(D.listaO(o.bancos)) : ""}</small>`
        : elegida === "cuotas" ? gris(o, montoCuota(o) != null && num(montoCuota(o)))
        : montoCuota(o) != null ? marca(o.valeCuota && montoCuota(o) === minC, num(montoCuota(o))) + `<small>${nCuotas(o)} cuotas</small>` : "<small>Sin cuotas</small>";
      const gana = minC != null && eligio(p) !== "contado" ? o.valeCuota && montoCuota(o) === minC : o.vale && o.contado === p.mejorContado.contado;
      return (primera && primera.o === o ? '<tr class="aparte"><td colspan="3"><b>Sin crédito propio</b><small>No publican cuotas de la tienda: solo tarjeta de banco o contado</small></td></tr>' : "") + `<tr${gana ? ' class="baja"' : ""}><td><a href="${esc(aDonde(p, o))}" data-i="${i}" target="_blank" rel="noopener nofollow">${esc(o.tiendaNombre)}</a>${aviso ? `<small><b>${esc(aviso)}</b></small>` : ""}</td>
        <td>${SEM.contado.has(o) ? luz(SEM.contado.get(o)) + `<small>${masQue(SEM.contado.get(o))}</small>` : elegida === "contado" ? gris(o, !o.sinContado && num(o.contado)) : marca(o.vale && o.contado === p.mejorContado.contado, o.sinContado ? "<small>No publica</small>" : num(o.contado))}</td><td>${cuota}</td></tr>`;
    }).join("");
  }

  // Ventas de Electroban: el enlace de esa tienda abre su WhatsApp con el producto escrito y, si eligió cuotas, el plazo.
  // Si la lista no llega, el producto no está o está agotado, queda el enlace de siempre. El orden de las tiendas no cambia.
  let VENTAS = null;
  if (CFG.ELECTROBAN_WSP) import("/electroban.js?v=47d7a9a9").then((m) => { VENTAS = m; dibujar(); }).catch(() => {});
  function aDonde(p, o) {
    const v = VENTAS && !o.sinStock && VENTAS.deVentas(o.url);
    return v ? VENTAS.chat(CFG.ELECTROBAN_WSP, v, eligio(p) === "cuotas" && !o.conTarjeta && nCuotas(o)) : o.url;
  }

  // WhatsApp de Olfita: el botón sale solo si su programa contesta que está abierto. Si falla, la página queda como siempre.
  let OLFITA = false;
  if (CFG.OLFITA_WSP && CFG.OLFITA_URL) {
    fetch(CFG.OLFITA_URL + "/estado").then((r) => r.json()).then((d) => { OLFITA = d.abierto === true; if (OLFITA) dibujar(); }).catch(() => {});
  }
  // La revelación y "Compartir mi caso" están en caso.js: se trae al abrir el registro, o al entrar ya registrada.
  // Si no llega, todo sigue andando: se ven las tiendas y se comparte el enlace por WhatsApp.
  let CASO = null, trayendo = null;
  // "¿Cuotas o contado?" (23/12): se pregunta siempre que estén las dos, aunque gane la misma tienda, para no dar pistas.
  // Quien llega de un anuncio ya ve la tienda de la cuota: a esa persona se le destapa el contado, sin preguntar.
  // Lo elegido queda solo en el teléfono: no se manda a la planilla.
  const ELEGIDO = new Map();
  const eligio = (p) => ELEGIDO.get(p.id) || DESTAPADOS.get(p.nombre) || undefined;
  const deAnuncio = (p) => DESDE_ANUNCIO && p === FIJO && !p.unica && !!p.cuotaGancho;
  const sePregunta = (p) => p.conStock && !p.unica && !!p.cuotaGancho && !deAnuncio(p); // en una sola tienda no hay qué elegir
  const traerCaso = () => (trayendo = trayendo || import("/caso.js?v=47d7a9a9").then((m) => (CASO = m)).catch(() => (trayendo = null)));
  function abrirCaso(p, directo, corta) {
    return !!CASO && CASO.abrir({
      p, directo, corta, fecha: fechaPrecios ? D.fechaLinda(fechaPrecios) : "", enlace: (CFG.SITIO_URL || location.origin) + enlace(p, "caso"),
      deAnuncio: deAnuncio(p), como: eligio(p), contar: (paso) => contarPaso(paso, true),
      verTiendas: () => { $("todas").open = true; irA("todas"); },
    });
  }
  // Un toque destapa. La página se dibuja abierta recién con la revelación encima: así no se adelanta la respuesta.
  let destapando = false;
  async function destapar(p) {
    if (destapando) return;
    destapando = true;
    anotarVista(p);
    await Promise.race([traerCaso(), new Promise((listo) => setTimeout(listo, 1500))]);
    destapando = false;
    if (P !== p) return;
    const corta = DESTAPADOS.size > 0; // la primera es la fiesta; las siguientes, más cortas
    if (p.conStock) recordarDestapado(p);
    CHEQUEADO = true; dibujar();
    if (!abrirCaso(p, false, corta)) $("todas").open = true; // después de la revelación, la lista arranca cerrada
  }
  addEventListener("popstate", (e) => { if (CASO && CASO.atras()) e.stopImmediatePropagation(); });

  // ---- movimientos (23/12) ---- Cada uno cuenta algo, uno por vez. Con movimiento reducido no hay ninguno.
  const mover = (el, pasos, opciones) => (quieto || !el || !el.animate ? null : el.animate(pasos, opciones));
  // Una etiqueta colgada que se balancea una sola vez: "esta es la más baja".
  const balancear = (el, delay = 0) => mover(el, [0, 5, -4, 2.5, -1, 0].map((g) => ({ transform: `rotate(${g}deg)` })), { duration: 650, delay, easing: "ease-in-out" });
  function alVerse(el, hacer, parte = 0.6) {
    if (!el || quieto) return;
    if (!window.IntersectionObserver) return hacer();
    const o = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { o.disconnect(); hacer(); } }, { threshold: parte });
    o.observe(el);
  }
  const cuotaBaja = () => document.querySelector("#cajas .cj.b strong");
  // Portada: Olfita olfatea una vez al abrir y después solo parpadea cada tanto, si está a la vista.
  function olfitaViva(o) {
    if (!o || quieto) return;
    setTimeout(() => { o.classList.add("olfatea"); setTimeout(() => o.classList.remove("olfatea"), 1500); }, 400);
    let seVe = true;
    if (window.IntersectionObserver) new IntersectionObserver((e) => { seVe = e[e.length - 1].isIntersecting; }).observe(o);
    const parpadear = () => {
      if (seVe && !document.hidden) { o.classList.add("cierra"); setTimeout(() => o.classList.remove("cierra"), 140); }
      setTimeout(parpadear, 4500 + Math.random() * 3500);
    };
    setTimeout(parpadear, 4000);
  }
  // Cuando la persona pide un producto, Olfita sale a buscarlo: una espera de 3,5 segundos en la primera búsqueda de la
  // visita y de 2 en las siguientes. Cualquier toque o tecla la saltea. Al llegar de una publicación, un anuncio
  // o un enlace, el producto se ve de inmediato y Olfita solo pasa por encima.
  const olfateados = new Set();
  let olfateo = null; // lo que corta el movimiento en curso
  const trote = (desde, hasta, y = 5) => [0, 1, 2, 3, 4, 5, 6].map((i) => ({ transform: `translate(${Math.round(desde + ((hasta - desde) * i) / 6)}px, ${i % 2 ? -y : 0}px) rotate(${i % 2 ? 3 : 0}deg)` }));
  function olfatear(p, pidio) {
    if (olfateo) olfateo();
    if (quieto || !$("cajas").animate || p.nConStock < 2 || olfateados.has(p.id) || (pidio && seVe(p))) return alVerse(cuotaBaja(), () => balancear(cuotaBaja()));
    olfateados.add(p.id);
    if (pidio) esperar(p); else pasar();
  }
  // Pone la capa, y la saca al terminar o si la cortan.
  function capaOlfateo(donde, html) {
    donde.insertAdjacentHTML("beforeend", html);
    const capa = donde.lastElementChild;
    const fin = () => { if (olfateo !== fin) return false; olfateo = null; capa.remove(); document.body.classList.remove("olfateando"); return true; };
    olfateo = fin;
    return { capa, terminar: () => { if (fin()) balancear(cuotaBaja()); } };
  }
  function pasar() {
    const caja = document.querySelector("#cajas .cj.b");
    if (!caja) return;
    const { capa, terminar } = capaOlfateo(caja, '<div class="olfateo" aria-hidden="true"><img src="/img/inspectora-olfatea.svg" alt=""></div>');
    const perra = capa.firstElementChild, DURA = 1200;
    mover(perra, trote(-perra.offsetWidth, caja.offsetWidth), { duration: DURA, fill: "both" });
    setTimeout(terminar, DURA);
  }
  // Lo que Olfita hizo de verdad. Alguna tienda puede tener precios de otra
  // fecha: con ellas no se dice que las revisó todas ese día.
  function loRevisado(p) {
    const ese = !p.ofertas.some((o) => o.tienda === "tupi" || ATRASADAS[o.tienda]), n = p.ofertas.length, dia = corta(fechaPrecios);
    return `Olfita revisó ${n} tiendas${!dia ? "" : ese ? ` el ${dia}` : `. Precios al ${dia}`}`;
  }
  const primeraBusqueda = () => { try { const ya = sessionStorage.getItem("chetek_busco"); sessionStorage.setItem("chetek_busco", "1"); return !ya; } catch { return !olfateados.size; } };
  // `consulta`: hoy los precios ya están. Si algún día se consulta el producto en el momento, va acá y la espera dura lo que tarde.
  // Las etiquetas son todas iguales y no llevan datos. Los nombres van por orden alfabético, aparte de las etiquetas, para que
  // el freno no señale a ninguna. Con dos tiendas no se nombran: sería casi decir cuál es.
  function esperar(p, consulta = Promise.resolve()) {
    const DURA = primeraBusqueda() ? 3500 : 2000, n = Math.min(p.nConStock, 5), k = Math.max(1, n - 2);
    const nombres = [...new Set(p.ofertas.map((o) => o.tiendaNombre))].sort((a, b) => a.localeCompare(b, "es"));
    const { capa, terminar } = capaOlfateo($("cajas"), `<div class="olfateo rastreo" aria-hidden="true"><div class="cuerda">${"<i></i>".repeat(n)}<img src="/img/inspectora-olfatea.svg" alt=""></div>`
      + `<div class="dice"><strong>${loRevisado(p)}</strong><p>${nombres.length > 2 ? nombres.map((x) => `<span>${esc(x)}</span>`).join(" ") : ""}</p></div></div>`);
    document.body.classList.add("olfateando");
    const cuerda = capa.firstElementChild, perra = cuerda.lastElementChild, ancho = perra.offsetWidth;
    const hasta = (i) => { const e = cuerda.children[i]; return e.offsetLeft + e.offsetWidth / 2 - ancho * 0.88; };
    // Se para a olfatear en cada etiqueta (todas igual), vuelve a la que encontró y se queda quieta: ahí está la prueba.
    const en = (x, offset, y = 0, giro = 0) => ({ transform: `translate(${Math.round(x)}px, ${y}px) rotate(${giro}deg)`, offset });
    const ANDA = 0.54, tramo = ANDA / n, pasos = [en(-ancho, 0)];
    for (let i = 0; i < n; i++) {
      const x = hasta(i), de = i ? hasta(i - 1) : -ancho, t = tramo * i;
      pasos.push(en((de + x) / 2, t + tramo * 0.25, -5, 3), en(x, t + tramo * 0.5), en(x, t + tramo * 0.75, 4, 5), en(x, t + tramo));
      mover(cuerda.children[i], [0, 5, -4, 0].map((g) => ({ transform: `rotate(${g}deg)` })), { duration: DURA * tramo * 0.6, delay: DURA * (t + tramo * 0.5), easing: "ease-in-out" });
    }
    mover(perra, [...pasos, en(hasta(k), 0.62), en(hasta(k), 1)], { duration: DURA, fill: "both" });
    capa.querySelectorAll("span").forEach((s, i, l) => mover(s, [{ opacity: 0 }, { opacity: 1 }], { duration: 120, delay: (DURA * 0.45 * i) / l.length, fill: "both" }));
    mover(cuerda.children[k], [0, 16, -13, 8, -4, 0].map((g) => ({ transform: `rotate(${g}deg)` })), { duration: DURA * 0.2, delay: DURA * 0.62, easing: "ease-in-out" });
    const saltear = () => { removeEventListener("click", saltear, true); removeEventListener("keydown", saltear, true); terminar(); };
    setTimeout(() => { addEventListener("click", saltear, true); addEventListener("keydown", saltear, true); }); // no el toque que la abrió
    Promise.all([new Promise((listo) => setTimeout(listo, DURA)), consulta]).then(saltear);
  }

  // Compartir por WhatsApp: la cuota a la vista pero no la tienda, y ?ref=whatsapp para contar cuántas personas trae.
  function mensaje(p) {
    const precio = p.cuotaGancho ? `: ${p.cuotaGancho.n} cuotas de ${D.gs(p.cuotaGancho.monto)}` : "";
    return `Mirá lo que encontré en Chetek 👀 ${p.visible}${precio}. ${p.unica ? "Te dice en qué tienda está" : "Compara las tiendas y te dice en cuál está más barato"}, gratis: ${location.origin}${enlace(p, "whatsapp")}`;
  }

  // El texto fijo de p/<slug>/ lo escribe herramientas/paginas_producto.py (texto_fijo): si cambia uno, cambiar el otro.
  function textoFijo(p) {
    const n = p.ofertas.length, k = p.nConStock, entre = k < n ? ` entre ${k} de ellas` : "";
    const donde = n === 1 ? "por ahora lo encontramos en una sola tienda de Paraguay." : `comparamos su precio en ${n} tiendas de Paraguay.`;
    const dif = n === 1 ? "" : !k ? " Por ahora ninguna lo tiene en stock." : k === 1 ? "" : p.ahorro > 0 ? ` Al contado hay ${D.gs(p.ahorro)} de diferencia${entre}.` : ` Al contado cuesta lo mismo${entre}.`;
    return `${p.visible}: ${donde}${dif}${fechaPrecios ? ` Precios del ${D.fechaLinda(fechaPrecios)}, confirmá siempre en la tienda.` : ""}`;
  }

  function dibujar() {
    if (!P || !$("caso")) return;
    if (olfateo) olfateo();
    const reg = registrado(), p = P, n = p.ofertas.length, ve = seVe(p);
    cabeza(p);
    $("cajas").innerHTML = cajas(p);
    // Las páginas p/<slug>/ hechas antes del semáforo no traen su lugar: se agrega.
    if (!$("luces")) $("todas").insertAdjacentHTML("beforebegin", '<div class="luces" id="luces" hidden></div>');
    $("luces").innerHTML = ve ? "" : panel(p); $("luces").hidden = !$("luces").innerHTML;
    dibujarParecidos();
    if ($("fijo") && !$("fijo").hidden) $("fijo").textContent = textoFijo(p);
    if (reg) traerCaso();
    $("wsp").textContent = p.conStock ? "Compartir mi caso" : "Compartir por WhatsApp";
    const preguntar = sePregunta(p) && !ve;
    $("elige").hidden = !preguntar;
    $("ver").hidden = ve || preguntar; $("todas").hidden = $("wsp").hidden = !ve;
    $("ver").textContent = deAnuncio(p) ? `Mostrar las ${n} tiendas y el contado` : p.unica && p.cuotaGancho ? "Ver en qué tienda está" : "Mostrar precio y tienda";
    // Quien ya está en la página quiere ver el precio acá (Stefan, 1/1/2027): el botón grande lo muestra, y escribirle a
    // Olfita queda al final, chico, para quien prefiere preguntar.
    const chat = OLFITA && !reg && !!$("olf");
    if ($("olf")) $("olf").hidden = $("olfa").hidden = !chat;
    if (!reg) { $("elige").hidden = true; $("ver").hidden = false; }
    if (chat) {
      // Olfita, al final de todo: que la gente se quede en la página (Stefan, 2/1/2027). La política queda con el botón. En las
      // páginas guardadas de antes estaban juntos, más arriba.
      $("ver").after($("olfa")); $("caso").append($("olf"));
      $("olf").href = `https://wa.me/${CFG.OLFITA_WSP}?text=${encodeURIComponent(`Hola Olfita, busco ${p.nombre}. Acepto la política de privacidad: chetekcompara.com/privacidad${deDonde ? "?ref=" + deDonde : ""}`)}`;
    }
    $("tt").textContent = n > 1 ? `Ver las ${n} tiendas` : "Ver la tienda";
    $("lista").innerHTML = ve ? tabla(p) : ""; // tapado, los datos ni siquiera están en la página
    // "¿Ya te dieron un precio?" va solo con el producto destapado: probando números se adivina el contado.
    $("ya").hidden = !ve || p.unica || !p.conStock;
    // El aviso va pegado a los botones que haya: los de cuotas o contado, o el de ver la tienda.
    if ($("elige").hidden) $("ver").before($("gratis")); else $("pregunta").after($("gratis"));
    $("gratis").hidden = reg;
    $("cuando").textContent = (reg && !ve ? "Ya tenés tu registro: tocá y lo ves al instante. " : "") + (fechaPrecios ? `Precios del ${corta(fechaPrecios)}.` : "");
  }

  function mostrar(p) {
    P = p; viejo = "";
    document.querySelectorAll(".viejo").forEach((x) => x.remove());
    $("ya").open = false; $("todas").open = CHEQUEADO && seVe(p); // al volver a uno ya destapado, está todo
    $("oferta").value = ""; $("resp").hidden = true;
    dibujar(); grilla();
  }
  // Un producto que la persona eligió: queda en la dirección (se puede volver atrás, recargar y compartir).
  function elegir(p) {
    CHEQUEADO = true;
    contarPaso("busco");
    contarInteres("producto", p.nombre, p.categoria);
    q = cat = ""; $("q").value = ""; $("sug").hidden = true; limite = PASO;
    history.pushState(null, "", enlace(p));
    chips(); mostrar(p); irA("caso"); olfatear(p, true);
    if (registrado()) anotarVista(p);
  }

  // ---- búsqueda, categorías y etiquetas ----
  // Primero los que están en más tiendas. Todas las palabras tienen que estar en el nombre, la categoría o el título de una tienda.
  function encontrar(texto, categoria) {
    // Sin registro, lo de una sola tienda no se encuentra por el nombre de la tienda: sería decir dónde está.
    const pal = D.sinAcentos(texto.trim()).split(/\s+/).filter(Boolean), reg = registrado();
    return todos().filter((p) => (!categoria || p.categoria === categoria) && pal.every((w) => (reg || !p.unica ? p.texto : p.textoSinTienda).includes(w)))
      .sort((a, b) => b.ofertas.length - a.ofertas.length || a.mejorContado.contado - b.mejorContado.contado);
  }
  // La diferencia no cuenta a las que están sin stock ni las ofertas de outlet: si son menos que las de la ficha, se aclara.
  function entreCuales(p) {
    const n = p.nConStock, total = p.ofertas.length;
    return n === total ? `Entre ${n} tiendas` : p.ofertas.every((o) => o.vale || o.sinStock) ? `Entre las ${n} tiendas con stock` : `Entre ${n} de las ${total} tiendas`;
  }
  function etiqueta(p) {
    const g = p.cuotaGancho, modo = VISTO ? "cuota" : FILTROS && (q || cat) ? FILTROS.muestra(FILTROS.limpio(F, registrado())) : "";
    const txt = modo === "contado" && FILTROS.contado(p, registrado()) ? `Más barato al contado<em>${D.gs(p.desde)}</em>${enTiendas(p)}`
      : modo === "cuota" && g && (VISTO || FILTROS.cuota(p, registrado()) != null) ? `Cuota más baja<em>${D.gs(g.monto)}</em>${g.n} cuotas, ${enTiendas(p)}`
      : p.unica ? (g ? `Cuota más baja<em>${D.gs(g.monto)}</em>${g.n} cuotas, en una sola tienda` : "En una sola tienda") : p.ahorro > 0 ? `${entreCuales(p)} hay<em>${D.gs(p.ahorro)}</em>de diferencia al contado`
      : g ? `Cuota más baja<em>${D.gs(g.monto)}</em>${enTiendas(p)}` : enTiendas(p);
    return `<a class="tag" href="${esc(enlace(p, VISTO ? origen : ""))}" data-id="${esc(p.id)}"><img src="${esc(foto(p) || dibujo(p))}" alt="" loading="lazy" referrerpolicy="no-referrer" data-otras="${esc([...otras(p), dibujo(p)].join("\n"))}"><b>${esc(p.visible)}</b><span>${txt}</span></a>`;
  }
  // Filtros y orden (1/1/2027): filtros.js, que se trae al abrir una categoría o una búsqueda. Si no llega, la lista sale como
  // siempre. F: lo elegido; va en la dirección, para volver atrás y compartir.
  let FILTROS = null, trayendoFiltros = null, F = {}, barraHecha = "";
  const deLaDireccion = (d) => Object.fromEntries(["tipo", "marca", "tam", "precio", "varias", "orden"].map((k) => [k, d.get(k) || ""]).filter(([, v]) => v));
  const traerFiltros = () => (trayendoFiltros = trayendoFiltros || import("/filtros.js?v=47d7a9a9").then((m) => { FILTROS = m; grilla(); dibujarParecidos(); }).catch(() => (trayendoFiltros = null)));
  let alRegistrarse = null; // el contado que se quiso usar sin registro: se aplica apenas se registra
  function cambiarFiltro(k, v) {
    if (v === FILTROS.CANDADO) {
      abrirRegistro();
      alRegistrarse = () => { if (k === "orden") cambiarFiltro("orden", "contado"); };
      return;
    }
    if (!k) F = {}; else if (v) F[k] = v; else delete F[k];
    if (k === "tipo") delete F.tam; // los litros de un horno no son las hornallas de una cocina
    limite = PASO;
    history.replaceState(null, "", "/?" + new URLSearchParams({ ...(q ? { q } : { cat }), ...F }));
    barraHecha = ""; grilla();
    const foco = $("filtros").querySelector(k === "varias" ? "[data-varias]" : `[data-lista=${k || "orden"}]`);
    if (foco) foco.focus({ preventScroll: true });
  }
  // "Marca: Samsung", "Precio: Cuota por mes, hasta Gs. 300.000". El nombre sale de la opción que se tocó.
  // Lo que pone la página sola (lo elegido en un enlace, el contado después del registro) no cuenta.
  function contarFiltro(k, v, o) {
    const campo = { tipo: "Tipo", marca: "Marca", tam: "Tamaño", precio: "Precio", orden: "Orden" }[k];
    if (!v || !campo) return;
    const grupo = k === "precio" && o.parentNode.getAttribute("aria-label") ? o.parentNode.getAttribute("aria-label") + " " : "";
    contarInteres("filtro", `${campo}: ${grupo}${o.querySelector("span").textContent.replace(/^🔒\s*/, "")}${v === FILTROS.CANDADO ? " (pide registro)" : ""}`, cat);
  }
  function dibujarFiltros(r) {
    let b = $("filtros");
    if (!b) { // las páginas guardadas de antes no traen su lugar: se agrega
      $("grilla").insertAdjacentHTML("beforebegin", '<div class="filtros" id="filtros" role="group" aria-label="Filtrar y ordenar"></div>');
      b = $("filtros");
      b.addEventListener("click", (e) => {
        const x = e.target.closest("button");
        if (!x) return;
        if (x.dataset.lista) return FILTROS.abrir(x, (k, v, o) => { contarFiltro(k, v, o); cambiarFiltro(k, v); }, () => setTimeout(grilla));
        if ("varias" in x.dataset && !F.varias) contarInteres("filtro", "En 2 o más tiendas", cat);
        FILTROS.cerrar(); "borrar" in x.dataset ? cambiarFiltro("") : cambiarFiltro("varias", F.varias ? "" : "1");
      });
    }
    const html = r ? FILTROS.barra(r, F, registrado()) : "";
    b.hidden = !html;
    if (html === barraHecha) return;
    // Con una lista abierta no se toca (la segunda tanda de productos llega sola): se pone al día al cerrarla.
    if (html && FILTROS.hayAbierta()) return;
    b.innerHTML = barraHecha = html;
  }
  // "La más barata de cada marca" (1/1/2027): marcas.js, arriba de la lista al elegir un tamaño.
  let MARCAS = null, trayendoMarcas = null, M = {}, marcasDe = "";
  const traerMarcas = () => (trayendoMarcas = trayendoMarcas || import("/marcas.js?v=47d7a9a9").then((m) => { MARCAS = m; grilla(); dibujarParecidos(); }).catch(() => (trayendoMarcas = null)));
  function dibujarMarcas(l) {
    let b = $("marcas");
    if (l && F.tam && !MARCAS) traerMarcas();
    const va = l && MARCAS && MARCAS.sirve(cat, F);
    if (!b) {
      if (!va) return;
      $("nota").insertAdjacentHTML("afterend", '<div class="marcas" id="marcas" hidden></div>');
      b = $("marcas");
      b.addEventListener("click", (e) => {
        const x = e.target.closest("button"), a = tocada(e, "a");
        if (a) return elegir(todos().find((p) => p.id === a.dataset.id));
        if (!x) return;
        if (!("todas" in x.dataset)) contarInteres("filtro", `Cada marca: ${x.textContent.replace(/🔒|, gratis con tu registro/g, "").replace(/\s+/g, " ").trim()}${"registro" in x.dataset ? " (pide registro)" : ""}`.replace(/\d+ marcas? más/, "más marcas"), cat);
        if ("registro" in x.dataset) { // al terminar el registro queda en lo que tocó
          const n = +x.dataset.registro;
          abrirRegistro(); alRegistrarse = () => { M = { ...M, n, todas: false }; grilla(); };
          return;
        }
        if ("todas" in x.dataset) M.todas = true; else if (x.dataset.clase) M = { ...M, clase: x.dataset.clase, todas: false }; else M.n = +x.dataset.plazo;
        grilla();
      });
    }
    if ($("filtros")) $("filtros").after(b);
    const de = cat + F.tipo + F.tam;
    if (marcasDe !== de) { marcasDe = de; M = {}; }
    b.innerHTML = va ? MARCAS.panel(l, M, registrado(), { cat, ficha: FILTROS.ficha, gs: D.gs, enlace, dibujo, enTiendas }) : "";
    b.hidden = !b.innerHTML;
  }
  // Debajo de un producto de una sola tienda, lo mismo en otras marcas (Stefan, 2/1/2027): mismo tamaño y tipo, con su cuota.
  let parecidosDe = "";
  function dibujarParecidos() {
    const p = P, va = !!p && p.unica && p.conStock && !!p.cuotaGancho;
    let b = $("parecidos");
    if (!b) {
      if (!va || !$("luces")) return;
      $("luces").insertAdjacentHTML("afterend", '<div class="marcas" id="parecidos" hidden></div>');
      b = $("parecidos");
      b.addEventListener("click", (e) => { const a = tocada(e, "a[data-id]"); if (a) elegir(todos().find((x) => x.id === a.dataset.id)); });
    }
    if (va && !FILTROS) traerFiltros();
    if (va && !MARCAS) traerMarcas();
    const listo = va && FILTROS && MARCAS, de = listo ? p.id + registrado() : "";
    if (parecidosDe === de && de) return;
    parecidosDe = de;
    const l = listo ? encontrar("", p.categoria) : [];
    if (listo) FILTROS.aplicar(l, {}, registrado()); // completa los tamaños que faltan
    b.innerHTML = listo ? MARCAS.parecidos(p, l, registrado(), { ficha: FILTROS.ficha, gs: D.gs, enlace, dibujo, enTiendas }) : "";
    b.hidden = !b.innerHTML;
  }
  function grilla() {
    if (VISTO) return;
    const buscando = !!(q || cat);
    document.body.classList.toggle("buscando", buscando || !P);
    let l = PORTADA.filter((p) => p !== P), titulo = "Otros productos", nota = "Tocá uno para compararlo.";
    let vacio = "No encontramos ese producto todavía. Probá con otra palabra, por ejemplo solo la marca.";
    if (buscando) {
      l = encontrar(q, cat);
      titulo = q ? `Resultados de “${q}”` : D.CATEGORIAS[cat];
      const habia = l.length, r = FILTROS && habia > 1 ? FILTROS.aplicar(l, F, registrado()) : null;
      if (!FILTROS) traerFiltros();
      if (r) l = r.lista;
      dibujarFiltros(r);
      dibujarMarcas(r && l);
      nota = l.length ? `${l.length} producto${l.length > 1 ? "s" : ""}${faltanUnicas ? ", y estamos buscando más" : ""}. Tocá uno para compararlo.` : "";
      if (r && r.alFinal && l.length) nota += F.orden === "diferencia" ? " Los que no se pueden comparar van al final." : F.orden === "contado" ? " Los que no tienen contado o stock van al final." : " Los que no tienen la cuota a la vista van al final.";
      if (!l.length && habia && !faltanUnicas) vacio = "No hay productos con esos filtros. Probá sacando alguno.";
    } else if ($("filtros")) { dibujarFiltros(null); dibujarMarcas(null); }
    $("titulo").textContent = titulo; $("nota").textContent = nota;
    $("grilla").innerHTML = l.length ? l.slice(0, limite).map(etiqueta).join("")
      : !buscando ? ""
      : faltanUnicas ? '<div class="vacio carga"><img src="/img/lupi.webp" width="71" height="74" alt=""><p>Lupi está buscando...</p></div>'
      : '<div class="vacio"><img src="/img/inspectora-sorprendida.svg" width="110" height="161" alt=""><p>' + vacio + "</p></div>";
    $("masb").hidden = l.length <= limite;
    $("masb").textContent = l.length > limite ? `Ver más (quedan ${l.length - limite})` : "";
  }
  function chips() {
    const cats = Object.keys(D.CATEGORIAS).filter((c) => todos().some((p) => p.categoria === c));
    $("cats").innerHTML = cats.map((c) => `<button type="button" data-c="${c}" aria-pressed="${c === cat}">${D.CATEGORIAS[c]}</button>`).join("");
  }
  function sugerir() {
    const texto = $("q").value.trim(), s = $("sug");
    s.hidden = !texto || !PRODS.length;
    if (s.hidden) return;
    const l = encontrar(texto, "");
    s.innerHTML = l.slice(0, SUGERENCIAS).map((p) => `<a href="${esc(enlace(p))}" data-id="${esc(p.id)}">${esc(p.visible)}<small>${enTiendas(p)}</small></a>`).join("")
      + (l.length > SUGERENCIAS ? `<a class="todos" href="/?q=${encodeURIComponent(texto)}" data-todos>Ver los ${l.length} resultados</a>` : "")
      + (l.length ? "" : `<p>${faltanUnicas ? "Lupi está buscando en más productos..." : "No encontramos ese producto todavía. Probá con otra palabra, por ejemplo solo la marca."}</p>`);
  }
  function filtrar(texto, categoria) {
    if (texto || categoria) contarPaso("busco");
    if (texto) contarBusqueda(texto); else contarInteres("categoria", categoria, categoria);
    if (VISTO) { location.href = "/?" + new URLSearchParams(texto ? { q: texto } : { cat: categoria }); return; }
    q = texto; cat = categoria; limite = PASO; F = {};
    $("sug").hidden = true; $("q").value = texto; $("q").blur();
    history.pushState(null, "", texto ? "/?q=" + encodeURIComponent(texto) : categoria ? "/?cat=" + categoria : "/");
    chips(); grilla(); irA(q || cat ? "mas" : "hero");
  }
  const tocada = (e, dentro) => {
    const a = e.target.closest(dentro);
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey || VISTO) return null; // en otra pestaña, o desde visto.html: el enlace común
    e.preventDefault();
    return a;
  };
  $("sug").addEventListener("click", (e) => {
    const a = tocada(e, "a");
    if (!a) return;
    if ("todos" in a.dataset) return filtrar($("q").value.trim(), "");
    contarBusqueda($("q").value.trim()); // antes de elegir(), que vacía el buscador
    elegir(todos().find((p) => p.id === a.dataset.id));
  });
  $("grilla").addEventListener("click", (e) => { const a = tocada(e, ".tag"); if (a) elegir(todos().find((p) => p.id === a.dataset.id)); });
  $("cats").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) filtrar("", b.dataset.c === cat ? "" : b.dataset.c); });
  $("masb").addEventListener("click", () => { limite += PASO; grilla(); });
  let espera;
  // Quien escribe, ve que no hay nada y se va sin apretar Enter también cuenta: a los 2 segundos de dejar de escribir.
  let pausa;
  $("q").addEventListener("input", () => {
    clearTimeout(espera); espera = setTimeout(sugerir, 150);
    clearTimeout(pausa); pausa = setTimeout(() => { const t = $("q").value.trim(); if (t.length > 3 && PRODS.length && !encontrar(t, "").length) contarBusqueda(t); }, 2000);
  });
  $("q").addEventListener("focus", sugerir);
  $("q").addEventListener("keydown", (e) => {
    if (e.key === "Escape") $("sug").hidden = true;
    if (e.key === "Enter") { e.preventDefault(); clearTimeout(espera); const t = $("q").value.trim(); if (t || q) filtrar(t, ""); }
  });
  document.addEventListener("click", (e) => { if (!e.target.closest(".busca")) $("sug").hidden = true; });

  // ---- ¿Ya te dieron un precio? ----
  if ($("chequeo")) {
    $("oferta").addEventListener("input", (e) => { const d = e.target.value.replace(/\D/g, "").slice(0, 9); e.target.value = d ? D.gs(+d) : ""; });
    $("chequeo").addEventListener("submit", (e) => {
      e.preventDefault();
      if (!seVe(P)) return;
      const v = +$("oferta").value.replace(/\D/g, ""), r = $("resp"), o = P.ofertas.filter((x) => x.vale), n = o.length;
      const menor = P.mejorContado.contado, mayor = P.peorContado.contado, k = o.filter((x) => x.contado < v).length;
      const raro = !v ? ["Falta el precio", "Escribí cuánto te pidieron al contado."]
        : v < menor * 0.4 ? ["Revisá ese número", "Parece el valor de una cuota. Poné el precio al contado."]
        : v > mayor * 4 ? ["Revisá ese número", "Está muy lejos de lo que vi. Fijate si sobra un cero."] : null;
      const tiendas = n === 1 ? "la tienda que chequeé" : `las ${n} tiendas que chequeé`;
      r.innerHTML = raro ? `<div><strong>${raro[0]}</strong><span>${raro[1]}</span></div>`
        : `<img src="/img/inspectora-${k ? "olfatea" : "festeja"}.svg" alt=""><div><strong>${k === 0 ? `No encontré un precio más bajo en ${tiendas}` : k === n && n > 1 ? `Las ${n} tiendas que chequeé lo tienen más barato` : `Hay más barato en ${k} de ${n} tienda${n > 1 ? "s" : ""}`}</strong><span>Según los precios del ${corta(fechaPrecios)}. Vos decidís.</span></div>`;
      r.hidden = false;
    });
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
  const EN_REDES = /FBAN|FBAV|FB_IAB|Instagram/i.test(navigator.userAgent);
  const CON_GOOGLE = !!CFG.GOOGLE_CLIENT_ID && !EN_REDES;
  if (EN_REDES) $("form").classList.add("justa"); // ahí la ventana es más baja: el formulario va más apretado para que entre entero
  if (CON_GOOGLE) {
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

  const idRegistro = Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  async function registrar(ev) {
    ev.preventDefault();
    const f = ev.target, err = $("err");
    err.textContent = "";
    const nombre = f.nombre.value.trim().replace(/\s+/g, " ");
    const cel = celularPY(f.celular.value);
    if (f.web.value) return; // trampa para robots
    if (nombre.length < 2) return (err.textContent = "Escribí tu nombre.");
    if (!cel) return (err.textContent = "Revisá el celular: tiene que ser un número de Paraguay, por ejemplo 0981 123 456.");
    if (!CFG.REGISTRO_URL) return (err.textContent = "El registro todavía no está habilitado. Volvé a intentar en unos días.");
    const btn = $("enviar");
    btn.disabled = true; btn.textContent = "Enviando...";
    const datos = new URLSearchParams({
      id: idRegistro,
      nombre, celular: cel, alertas: "si", acepto: "si", gtoken: f.gtoken ? f.gtoken.value : "",
      producto: pendiente ? pendiente.nombre : "",
      origen, politica: "v16-2027-01",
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
      cerrarRegistro();
      dibujar(); grilla();
      if (alRegistrarse) { alRegistrarse(); alRegistrarse = null; }
      const p = pendiente;
      pendiente = null;
      if (p && $("caso")) { irA("caso"); await destapar(p); }
    } catch {
      err.textContent = "No pudimos enviar. Revisá tu conexión e intentá de nuevo.";
    } finally {
      btn.disabled = false; btn.textContent = "Mostrarme las tiendas";
    }
  }

  // ---- abrir y cerrar el registro ----
  let volverA = null;
  function abrirRegistro(p) {
    if (olfateo) olfateo();
    pendiente = p || null; alRegistrarse = null; volverA = document.activeElement;
    $("modal").classList.add("on"); document.documentElement.style.overflow = "hidden";
    contarPaso("visita"); // por si el toque no se detectó antes: nadie abre el formulario sin haber entrado
    contarPaso("formulario");
    if (p) traerCaso();
    iniciarGoogle();
    // En celular no se enfoca el nombre: abre el teclado y el navegador agranda la página (Brave/iPhone, 08/12),
    // y tapa el botón de Google.
    if (!matchMedia("(pointer: coarse)").matches) ($("lnombre").hidden ? $("form").celular : $("form").nombre).focus();
  }
  function cerrarRegistro() {
    $("modal").classList.remove("on"); document.documentElement.style.overflow = "";
    if (volverA && volverA.focus) volverA.focus({ preventScroll: true });
  }
  $("form").addEventListener("submit", registrar);
  $("cerrar").addEventListener("click", () => { cerrarRegistro(); pendiente = null; });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && $("modal").classList.contains("on")) { cerrarRegistro(); pendiente = null; } });
  if ($("caso")) {
    $("ver").addEventListener("click", () => { if (P) (registrado() ? destapar : abrirRegistro)(P); });
    $("elige").addEventListener("click", (e) => {
      const b = e.target.closest("button"), p = P;
      if (!b || !p) return;
      ELEGIDO.set(p.id, b.dataset.como);
      (registrado() ? destapar : abrirRegistro)(p);
    });
    for (const ev of ["click", "auxclick"]) $("lista").addEventListener(ev, (e) => {
      const a = e.button < 2 && e.target.closest("a[data-i]");
      if (a && P) contarSalida(P, P.ofertas[a.dataset.i]);
    });
    $("todas").addEventListener("toggle", () => {
      if (!$("todas").open || !P || !seVe(P)) return;
      anotarVista(P);
      const fila = $("lista").querySelector("tr.baja"); // la más baja en lo que eligió
      if (fila) alVerse(fila, () => fila.querySelectorAll("a, .cartel").forEach((x) => balancear(x, olfateo ? 2600 : 200)), 1); // uno por vez
    });
    if ($("olf")) $("olf").addEventListener("click", () => contarPaso("olfita"));
    $("wsp").addEventListener("click", (e) => {
      if (P.conStock && abrirCaso(P, true)) return e.preventDefault();
      $("wsp").href = "https://wa.me/?text=" + encodeURIComponent(mensaje(P));
    });
  }

  // 17/12: llegada desde el correo (?registro=1&n=Nombre&ref=correo-...): se abre el registro con el nombre ya puesto.
  // El nombre y el aviso se borran de la dirección, así no quedan a la vista si comparte el enlace.
  if (params.get("registro") === "1" || params.has("n")) {
    const n = (params.get("n") || "").replace(/[^\p{L} .'-]/gu, "").replace(/\s+/g, " ").trim().slice(0, 60);
    if (n) $("form").nombre.value = n;
    if (params.get("registro") === "1" && !registrado()) {
      abrirRegistro();
    }
    const limpia = new URLSearchParams(location.search);
    limpia.delete("n"); limpia.delete("registro");
    history.replaceState(null, "", location.pathname + (limpia.toString() ? "?" + limpia : "") + location.hash);
  }

  // ---- ¿Lo viste en redes? ----
  // visto.json: lo publicado, de lo más nuevo a lo más viejo: [{ "desde": "2026-12-23T19:00", "productos": ["slug", ...] }].
  // Lo que todavía no salió no se muestra. Con ?p=slug,slug son los productos de una publicación.
  async function visto() {
    const pedidos = (params.get("p") || "").split(",").map((s) => s.trim()).filter(Boolean);
    let slugs = pedidos;
    if (!pedidos.length) {
      const l = await fetch("/visto.json", { cache: "no-cache" }).then((r) => r.json()).catch(() => []);
      const ya = l.filter((x) => new Date(x.desde + ":00-03:00") <= new Date()).sort((a, b) => b.desde.localeCompare(a.desde));
      slugs = ya.flatMap((x) => x.productos);
    }
    const nombres = new Map([...SLUGS].map(([n, s]) => [s, n]));
    const hallar = () => [...new Set(slugs)].map((s) => nombres.get(s) && todos().find((p) => D.mismoNombre(p.nombre, nombres.get(s)))).filter(Boolean).slice(0, 24);
    let l = hallar();
    if (l.length < new Set(slugs).size && faltanUnicas) { UNICAS = await unicasListas; faltanUnicas = false; l = hallar(); }
    if (pedidos.length && l.length) $("titulo").textContent = "Los productos de la publicación";
    $("nota").textContent = l.length ? `Tocá la foto y mirá el precio en cada tienda.${fechaPrecios ? ` Precios del ${corta(fechaPrecios)}.` : ""}`
      : "Buscá abajo el producto que viste.";
    $("grilla").innerHTML = l.map(etiqueta).join("");
  }

  // Lo que dice la dirección: un producto (p/<slug>/ o ?q=<nombre exacto>), una búsqueda, una categoría o la portada.
  function segunDireccion() {
    const d = new URLSearchParams(location.search), s = /^\/p\/([^/]+)/.exec(location.pathname);
    q = (d.get("q") || "").trim(); cat = D.CATEGORIAS[d.get("cat")] ? d.get("cat") : ""; limite = PASO; F = deLaDireccion(d);
    const nombre = s ? (PRODUCTO && s[1] === PRODUCTO.slug ? PRODUCTO.nombre : ([...SLUGS].find(([, x]) => x === s[1]) || [])[0]) : q;
    const p = nombre && porNombre(nombre);
    if (p) q = cat = "";
    $("q").value = q;
    chips();
    return p || null;
  }

  let unicasListas = Promise.resolve([]), ATRASADAS = {}; // ATRASADAS: {tienda: fecha} de las que tienen precios de una fecha anterior
  olfitaViva($("olfita"));
  contarVisita();
  contarPrecio();
  reenviarPendiente();
  addEventListener("online", reenviarPendiente);

  const slugs = fetch("/p/indice.json").then((r) => (r.ok ? r.json() : {})).catch(() => ({}))
    .then((r) => { SLUGS = new Map(Object.entries(r).map(([s, v]) => [v.nombre, s])); });
  D.cargar().then(async ({ prods, unicas, fecha, atrasadas }) => {
    PRODS = prods; unicasListas = unicas; fechaPrecios = fecha; ATRASADAS = atrasadas; traerDestapados();
    PORTADA = D.portada(prods);
    const viejas = Object.entries(atrasadas).map(([t, f]) => `${D.TIENDAS[t] || t}, al ${D.fechaLinda(f)}`);
    if (fecha) $("fecha").textContent = `Precios al ${D.fechaLinda(fecha)}${viejas.length ? ` (${viejas.join("; ")})` : ""}. Pueden cambiar`;
    if (VISTO) { await slugs; chips(); return visto(); }
    // Página de un producto que no está en la primera lista: puede ser de una sola tienda, hay que esperar la segunda.
    if (params.has("cuota") || (PRODUCTO && !PRODS.some((p) => D.mismoNombre(p.nombre, PRODUCTO.nombre)))) { UNICAS = await unicas; faltanUnicas = false; }
    P = segunDireccion();
    if (PRODUCTO) FIJO = P;
    if (PRODUCTO && !P && !q && !cat) {
      // Publicación vieja: el producto ya no está en la comparación de esta semana. Busca con las primeras palabras del
      // nombre (marca y modelo), achicando hasta que aparezca algo.
      const pal = PRODUCTO.nombre.split(/\s+/).slice(0, 3);
      while (pal.length > 1 && !encontrar(pal.join(" "), "").length) pal.pop();
      q = pal.join(" ");
      $("mas").querySelector(".ancho").insertAdjacentHTML("afterbegin", `<p class="viejo">El precio que viste era del ${esc(D.fechaLinda(PRODUCTO.fecha))}. Mirá los precios de hoy de productos parecidos:</p>`);
    }
    const directo = !!P;
    CHEQUEADO = directo;
    if (!P) P = PORTADA[0] || PRODS[0] || null;
    dibujar(); grilla();
    if (directo) olfatear(P); else alVerse(cuotaBaja(), () => balancear(cuotaBaja(), Math.max(0, 2200 - performance.now()))); // después del olfateo
    if (directo && seVe(P)) $("todas").open = true;
    if (directo && registrado()) anotarVista(P);
    slugs.then(grilla); // ya con el enlace propio de cada producto
    // La segunda lista (productos de una sola tienda) es la más pesada: se suma cuando llega, sin cerrar nada.
    if (faltanUnicas) unicas.then((u) => {
      UNICAS = u; faltanUnicas = false; chips();
      if (q && !directo) { const p = porNombre(q); if (p) { q = ""; $("q").value = ""; CHEQUEADO = true; mostrar(p); contarMirado(); olfatear(p); return; } }
      if (q || cat) grilla();
      if (!$("sug").hidden) sugerir();
    });
    addEventListener("popstate", () => {
      if (FILTROS) FILTROS.cerrar();
      const p = segunDireccion(), buscando = !!(q || cat);
      CHEQUEADO = !!p;
      if (!p && !buscando && PRODUCTO) return location.reload(); // de la página de un producto se vuelve a la portada entera
      mostrar(p || (buscando && P) || PORTADA[0] || P);
    });
  }).catch((e) => {
    console.error(e);
    if ($("cajas")) $("cajas").innerHTML = "";
    $("nota").textContent = "No pudimos cargar los precios. Probá recargar la página en un rato.";
    if ($("nombre") && !PRODUCTO) $("nombre").textContent = "No pudimos cargar los precios. Probá recargar la página en un rato.";
  });
})();
