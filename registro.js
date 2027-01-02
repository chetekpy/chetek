// Registro único (Stefan, 2/1/2027): nombre y apellido, correo y WhatsApp, una sola vez. Se confirma mandándole a Olfita el
// mensaje ya escrito; en otro equipo alcanza con el correo. El otro lado está en olfita/src/registro.js. Lo trae app.js.
const CLAVE_ALTA = "chetek_alta_v1", VENCE = 864e5; // lo que espera confirmación, hasta 24 horas: { t, codigo, secreto, producto, cel }
const POLITICA = "v17-2027-01";

function celularPY(s) {
  let d = String(s).replace(/\D/g, "");
  if (d.startsWith("595")) d = "0" + d.slice(3);
  if (d.length === 9 && d.startsWith("9")) d = "0" + d;
  return /^09\d{8}$/.test(d) ? "595" + d.slice(1) : null;
}
const lindo = (cel) => "0" + cel.slice(3, 6) + " " + cel.slice(6, 9) + " " + cel.slice(9);
// Los errores de dedo de siempre. Con el correo se vuelve a entrar: uno mal escrito deja afuera a la persona.
const DEDO = { "gmial.com": "gmail.com", "gmai.com": "gmail.com", "gamil.com": "gmail.com", "gmail.con": "gmail.com", "gmal.com": "gmail.com", "gmail.co": "gmail.com", "hotmial.com": "hotmail.com", "hotmai.com": "hotmail.com", "hotmal.com": "hotmail.com", "hotmail.con": "hotmail.com", "outlok.com": "outlook.com", "outlook.con": "outlook.com", "yaho.com": "yahoo.com", "yahoo.con": "yahoo.com" };
const corregido = (c) => { const [a, b] = c.split("@"); return DEDO[b] ? a + "@" + DEDO[b] : c; };

const PANTALLAS = `<form class="hoja" id="form" novalidate>
  <img src="/img/inspectora-olfatea.svg" width="738" height="1014" alt="">
  <h2 id="mtit">Registrate una sola vez</h2>
  <p id="mtxt"><b>Gratis.</b> Ves todos los precios y tiendas.</p>
  <div id="google" hidden><div id="gboton"></div><p>o con tus datos</p></div>
  <p class="gok" id="gok" hidden></p>
  <label>Nombre y apellido<input type="text" name="nombre" autocomplete="name" required maxlength="80"></label>
  <label>Correo<input type="email" name="correo" placeholder="nombre@gmail.com" autocomplete="email" inputmode="email" autocapitalize="none" required maxlength="120"></label>
  <label>Número de WhatsApp<input type="tel" name="celular" placeholder="0981 123 456" autocomplete="tel" inputmode="tel" required maxlength="20" aria-describedby="para"></label>
  <p class="para" id="para">Guardamos tus datos para darte acceso y avisarte de ofertas. Podés darte de baja en cualquier momento.</p>
  <input class="oculto" type="text" name="web" tabindex="-1" autocomplete="off" aria-hidden="true">
  <p class="err" id="err" role="alert"></p>
  <button class="bt" type="submit" id="enviar">Registrarme con WhatsApp</button>
  <p class="acepta"><a href="/privacidad.html" target="_blank">Política de privacidad</a></p>
  <div class="dos"><button class="no" type="button" data-ir="entrar">Ya me registré</button><button class="no" type="button" data-cerrar id="cerrar">Ahora no</button></div>
 </form>
 <div class="hoja" id="espera" hidden>
  <img src="/img/inspectora-olfatea.svg" width="738" height="1014" alt="">
  <h2 id="etit">Mandale el mensaje a Olfita</h2>
  <p>Ya está escrito: solo tocá <b>enviar</b>.</p>
  <a class="bt" id="abrirwsp" target="_blank" rel="noopener">Abrir WhatsApp</a>
  <p class="gok" id="estado" role="status">Esperando tu mensaje...</p>
  <p class="para" id="otrotel"></p>
  <div class="dos"><button class="no" type="button" data-ir="form">Corregir datos</button><button class="no" type="button" data-cerrar>Ahora no</button></div>
 </div>
 <form class="hoja" id="entrar" novalidate hidden>
  <img src="/img/inspectora-olfatea.svg" width="738" height="1014" alt="">
  <h2 id="ctit">Entrá con tu correo</h2>
  <p id="ctxt">¿Ya te registraste? No hace falta hacerlo de nuevo.</p>
  <label>Correo<input type="email" name="correo" placeholder="nombre@gmail.com" autocomplete="email" inputmode="email" autocapitalize="none" required maxlength="120"></label>
  <p class="err" id="cerr" role="alert"></p>
  <button class="bt" type="submit">Entrar</button>
  <p class="nuevo" id="nuevo">¿Es tu primera vez?</p>
  <button class="bt sol alta" type="button" data-ir="form" id="alta">Registrarme gratis</button>
  <button class="no" type="button" data-cerrar>Ahora no</button>
 </form>`;
const ES_CORREO = /^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i;
const TITULO = { form: "mtit", espera: "etit", entrar: "ctit" };

export function iniciar({ CFG, origen, contarPaso, viejo, cerrado, ruta, entro }) {
  const modal = document.getElementById("modal"), $ = (id) => document.getElementById(id);
  modal.innerHTML = PANTALLAS;
  const f = $("form"), c = $("entrar"), tactil = matchMedia("(pointer: coarse)").matches;
  let producto = "", volverA = null, reloj = 0, sugerido = "";

  const alta = () => { try { const a = JSON.parse(localStorage.getItem(CLAVE_ALTA)); return a && Date.now() - a.t < VENCE ? a : null; } catch { return null; } };
  const guardar = (a) => { try { a ? localStorage.setItem(CLAVE_ALTA, JSON.stringify(a)) : localStorage.removeItem(CLAVE_ALTA); } catch {} memoria = a; };
  let memoria = alta(); // por si el navegador no deja guardar
  const esperando = () => (memoria && Date.now() - memoria.t < VENCE ? memoria : null);
  async function pedir(que, datos) {
    const corte = new AbortController(), t = setTimeout(() => corte.abort(), 15000);
    try { return await (await fetch(CFG.OLFITA_URL + que, { method: "POST", body: new URLSearchParams(datos), signal: corte.signal })).json(); } finally { clearTimeout(t); }
  }

  // ---- pantallas ----
  function ver(cual) {
    for (const id in TITULO) $(id).hidden = id !== cual;
    modal.setAttribute("aria-labelledby", TITULO[cual]);
    if (!modal.classList.contains("on")) volverA = document.activeElement;
    modal.classList.add("on"); document.documentElement.style.overflow = "hidden";
    if (cual === "espera") {
      const a = esperando();
      $("abrirwsp").href = enlaceWsp(a);
      $("estado").textContent = "Esperando tu mensaje...";
      $("otrotel").innerHTML = `¿WhatsApp en otro teléfono? Mandá <b>REGISTRO ${a.codigo}</b> al ${lindo(CFG.OLFITA_WSP)}.`;
    }
    // En celular no se enfoca nada: abre el teclado y tapa el resto.
    const foco = $(cual).querySelector("input:not([type=hidden])");
    if (!tactil) (cual === "espera" ? $("abrirwsp") : foco).focus();
  }
  function cerrar() {
    modal.classList.remove("on"); document.documentElement.style.overflow = "";
    if (volverA && volverA.focus) volverA.focus({ preventScroll: true });
  }
  modal.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if ("cerrar" in b.dataset) { cerrar(); cerrado(); }
    if (b.dataset.ir) { if (b.dataset.ir === "form") { guardar(null); if (ES_CORREO.test(c.correo.value.trim())) f.correo.value = c.correo.value.trim().toLowerCase(); } ver(b.dataset.ir); }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && modal.classList.contains("on")) { cerrar(); cerrado(); } });

  // ---- WhatsApp ----
  const enlaceWsp = (a) => `https://wa.me/${CFG.OLFITA_WSP}?text=${encodeURIComponent(`Hola Olfita, quiero registrarme en Chetek. Mi código de registro es ${a.codigo}`)}`;
  async function listo(s) {
    const p = (esperando() || {}).producto || producto;
    clearTimeout(reloj); guardar(null);
    if (modal.classList.contains("on")) cerrar();
    await entro(s, p);
  }
  const MAL = { otro: "El mensaje llegó desde otro número. Poné el número del WhatsApp con el que escribís y mandá el mensaje nuevo.", correo: "Ese correo ya está registrado con otro número. Entrá con tu correo o usá otro." };
  // Pregunta si ya llegó el mensaje: solo con la página a la vista, cada 2,5 segundos los primeros 10 minutos y después cada 30.
  let preguntando = false;
  async function preguntar() {
    clearTimeout(reloj);
    const a = esperando();
    if (!a || document.hidden || preguntando) return;
    preguntando = true;
    try {
      const d = await pedir("/registro/estado", { secreto: a.secreto });
      if (a !== memoria) return;
      if (d.estado === "listo") return await listo(d.s);
      if (d.estado === "vencido") return guardar(null);
      if (MAL[d.estado]) {
        guardar(null);
        if (modal.classList.contains("on")) { ver("form"); $("err").textContent = MAL[d.estado]; }
        return;
      }
      if (d.estado === "numero") $("estado").textContent = "Falta que compartas tu número en el chat.";
    } catch {} finally { preguntando = false; }
    if (memoria) reloj = setTimeout(preguntar, Date.now() - a.t < 6e5 ? 2500 : 3e4);
  }
  document.addEventListener("visibilitychange", preguntar);
  addEventListener("pageshow", preguntar);

  // ---- Google: completa nombre y correo. El número no lo da ----
  // No deja entrar desde el navegador interno de Facebook e Instagram: ahí no se ofrece, para no mandar a un error.
  const EN_REDES = /FBAN|FBAV|FB_IAB|Instagram/i.test(navigator.userAgent), CON_GOOGLE = !!CFG.GOOGLE_CLIENT_ID && !EN_REDES;
  if (EN_REDES) modal.querySelectorAll(".hoja").forEach((h) => h.classList.add("justa")); // ahí la ventana es más baja
  if (CON_GOOGLE) document.head.append(Object.assign(document.createElement("script"), { src: "https://accounts.google.com/gsi/client", async: true }));
  let googleListo = false;
  function iniciarGoogle(intentos = 40) {
    if (googleListo || !CON_GOOGLE) return;
    if (!(window.google && google.accounts && google.accounts.id)) { if (intentos > 0) setTimeout(() => iniciarGoogle(intentos - 1), 250); return; }
    google.accounts.id.initialize({ client_id: CFG.GOOGLE_CLIENT_ID, ux_mode: "popup", callback: (r) => {
      let d = {};
      try { d = JSON.parse(decodeURIComponent(escape(atob(r.credential.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))))); } catch {}
      if (d.name) f.nombre.value = d.name;
      if (d.email) f.correo.value = d.email;
      $("google").hidden = true; $("gok").hidden = false;
      $("gok").textContent = `Hola${d.given_name ? ", " + d.given_name : ""} 👋 Revisá tus datos y poné tu WhatsApp.`;
      if (!tactil) f.celular.focus();
    } });
    google.accounts.id.renderButton($("gboton"), { theme: "outline", size: "large", shape: "pill", text: "continue_with", locale: "es", width: 280 });
    $("google").hidden = false;
    googleListo = true;
  }

  // ---- registrarse ----
  const SIN_RED = "No pudimos enviar. Revisá tu conexión e intentá de nuevo.", DESPACIO = "Muchos intentos seguidos. Esperá un minuto y probá de nuevo.";
  f.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $("err"), nombre = f.nombre.value.trim().replace(/\s+/g, " "), correo = f.correo.value.trim().toLowerCase(), celular = celularPY(f.celular.value), b = $("enviar");
    err.textContent = "";
    if (f.web.value) return; // trampa para robots
    if (nombre.split(" ").filter((x) => x.length > 1).length < 2) return (err.textContent = "Escribí tu nombre y tu apellido.");
    if (!ES_CORREO.test(correo)) return (err.textContent = "Revisá el correo, por ejemplo nombre@gmail.com.");
    if (corregido(correo) !== correo && sugerido !== correo) { sugerido = correo; return (err.textContent = `¿Tu correo es ${corregido(correo)}? Corregilo o, si está bien así, tocá de nuevo.`); }
    if (!celular) return (err.textContent = "Revisá el número: tiene que ser un celular de Paraguay, por ejemplo 0981 123 456.");
    if (!CFG.OLFITA_URL || !CFG.OLFITA_WSP) return (err.textContent = "El registro todavía no está habilitado. Volvé a intentar en unos días.");
    b.disabled = true; b.textContent = "Un segundo...";
    try {
      let equipo = location.origin !== CFG.SITIO_URL;
      try { equipo = equipo || !!localStorage.getItem("chetek_equipo"); } catch {}
      const d = await pedir("/registro", { nombre, correo, celular, producto, ruta: ruta(), origen, politica: POLITICA, acepto: "si", web: f.web.value, equipo: equipo ? "1" : "" });
      if (d.estado === "ya") { c.correo.value = correo; $("ctxt").textContent = "Ese correo ya está registrado: entrá sin completar nada más."; return ver("entrar"); }
      if (d.estado !== "ok") return (err.textContent = d.estado === "despacio" ? DESPACIO : d.estado === "revisar" ? "Revisá tus datos: falta algo o hay un error." : SIN_RED);
      contarPaso("envio");
      guardar({ t: Date.now(), codigo: d.codigo, secreto: d.secreto, producto, cel: celular });
      ver("espera");
      // WhatsApp se abre solo donde el navegador lo permite. En iPhone, después de esperar la respuesta, no: queda el botón.
      if (!/iPhone|iPad|iPod/.test(navigator.userAgent)) { if (tactil) location.href = enlaceWsp(memoria); else window.open(enlaceWsp(memoria), "_blank", "noopener"); }
      reloj = setTimeout(preguntar, 2500);
    } catch { err.textContent = SIN_RED; } finally { b.disabled = false; b.textContent = "Registrarme con WhatsApp"; }
  });

  for (const x of [f, c]) x.addEventListener("input", () => { x.querySelector(".err").textContent = ""; });

  // ---- entrar con el correo ----
  c.addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = $("cerr"), correo = c.correo.value.trim().toLowerCase(), b = c.querySelector(".bt");
    err.textContent = "";
    if (!ES_CORREO.test(correo)) return (err.textContent = "Revisá el correo, por ejemplo nombre@gmail.com.");
    if (corregido(correo) !== correo && sugerido !== correo) { sugerido = correo; return (err.textContent = `¿Tu correo es ${corregido(correo)}? Corregilo o, si está bien así, tocá de nuevo.`); }
    b.disabled = true;
    try {
      const d = await pedir("/entrar", { correo });
      if (d.estado === "listo") { contarPaso("correo", true); return await listo(d.s); }
      if (d.estado === "nuevo") { // no está registrado: sigue en el formulario, con el correo ya puesto
        f.correo.value = correo; ver("form");
        return ($("err").textContent = "Ese correo todavía no está registrado. Completá tus datos, es una sola vez.");
      }
      err.textContent = d.estado === "despacio" ? DESPACIO : SIN_RED;
    } catch { err.textContent = SIN_RED; } finally { b.disabled = false; }
  });

  return {
    abrir(p) {
      producto = p;
      if (viejo() && !f.celular.value) { // ya había dejado sus datos, sin confirmar
        f.celular.value = lindo(viejo());
        $("mtit").textContent = "Confirmá tu registro";
        $("nuevo").textContent = "¿Ya nos dejaste tus datos? Falta confirmarlos una vez.";
        $("alta").textContent = "Confirmar mi registro";
        $("mtxt").innerHTML = "Falta tu correo y confirmar tu WhatsApp. <b>Una sola vez.</b>";
      }
      ver(esperando() ? "espera" : "entrar"); // primero el correo; quien es nuevo toca "Registrarme" (Stefan, 2/1/2027)
      iniciarGoogle(); preguntar();
    },
    nombre(n) { if (n) f.nombre.value = n; },
    retomar: preguntar,
    // El botón que mandó Olfita: abre en el navegador del teléfono, que puede no ser el mismo donde se registró.
    async porEnlace(t) {
      try {
        const d = await pedir("/registro/enlace", { t });
        if (d.estado === "listo") { guardar(null); return d.s; }
      } catch {}
      $("ctxt").textContent = "Ese enlace ya se usó o venció. Entrá con el correo con el que te registraste.";
      ver("entrar");
      return "";
    },
  };
}
