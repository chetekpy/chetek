(function () {
  const D = window.ChetekDatos, CFG = window.CHETEK || {};
  const $ = (id) => document.getElementById(id);
  const VERDE = "#0b7a4b", VERDE_OSC = "#075c38", AMARILLO = "#ffd23f", TINTA = "#14201a", GRIS = "#5b6660", CLARO = "#e4f5ec";
  const FUENTE = 'system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif';
  const sitio = (CFG.SITIO_URL || "").replace(/^https?:\/\//, "").replace(/\/$/, "");
  let SLIDES = [], FECHA = "", TOP = "";
  const FOTOS = new Map(); // url → imagen ya cargada (si la tienda no la deja usar, la pieza sale sin foto)
  function cargarFotos(urls) {
    return Promise.all([...new Set(urls.filter(Boolean))].map((u) => new Promise((listo) => {
      const im = new Image(); im.crossOrigin = "anonymous";
      const fin = () => listo(); setTimeout(fin, 15000);
      im.onload = () => {
        try { const c = document.createElement("canvas"); c.width = c.height = 1; const x = c.getContext("2d"); x.drawImage(im, 0, 0); c.toDataURL(); FOTOS.set(u, im); } catch (e) { /* bloqueada */ }
        fin();
      };
      im.onerror = fin; im.src = u;
    })));
  }

  function lineas(ctx, txt, ancho) {
    const pal = String(txt).split(/\s+/), out = [];
    let l = "";
    for (const p of pal) {
      const prueba = l ? l + " " + p : p;
      if (ctx.measureText(prueba).width > ancho && l) { out.push(l); l = p; } else l = prueba;
    }
    if (l) out.push(l);
    return out;
  }
  function texto(ctx, txt, x, y, { size = 40, peso = 400, color = TINTA, ancho = 900, alto = 1.18, centro = false, max = 9 } = {}) {
    ctx.font = `${peso} ${size}px ${FUENTE}`;
    ctx.fillStyle = color;
    ctx.textAlign = centro ? "center" : "left";
    ctx.textBaseline = "top";
    let ls = lineas(ctx, txt, ancho);
    if (ls.length > max) { ls = ls.slice(0, max); ls[max - 1] += "…"; }
    ls.forEach((l, i) => ctx.fillText(l, x, y + i * size * alto));
    return y + ls.length * size * alto;
  }
  function caja(ctx, x, y, w, h, r, color) {
    ctx.fillStyle = color;
    ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fill();
  }
  function logo(ctx, x, y, size = 64) {
    ctx.font = `800 ${size}px ${FUENTE}`; ctx.textAlign = "left"; ctx.textBaseline = "top";
    ctx.fillStyle = "#fff"; ctx.fillText("Chetek", x, y);
    const w = ctx.measureText("Chetek").width;
    ctx.fillStyle = AMARILLO; ctx.fillText(".", x + w, y);
  }
  function pie(ctx, W, H) {
    texto(ctx, `Compará gratis en ${sitio}`, W / 2, H - 150, { size: 40, peso: 700, color: "#fff", centro: true, ancho: W - 120 });
    texto(ctx, `Precios de las webs de cada tienda${FECHA ? " al " + FECHA : ""}. Pueden cambiar: confirmá en la tienda.`, W / 2, H - 92,
      { size: 24, color: "rgba(255,255,255,.8)", centro: true, ancho: W - 140 });
  }

  function dibujar(ctx, W, H, s) {
    ctx.fillStyle = VERDE; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = VERDE_OSC; ctx.beginPath(); ctx.arc(W + 60, -40, 360, 0, 7); ctx.fill();
    const extra = (H - 1350) / 2; // en vertical se centra el contenido
    logo(ctx, 70, 60 + extra * 0.35);
    if (s.tipo === "portada") {
      // Estilo C elegido por Stefan (01/12/2026): tono positivo, "Tu próxima compra, al mejor precio".
      let y = 260 + extra;
      y = texto(ctx, "Tu próxima compra, al mejor precio", 70, y, { size: 96, peso: 800, color: "#fff", ancho: W - 140 });
      y = texto(ctx, `Chetek compara por vos los precios de ${N_TIENDAS} tiendas de Paraguay. Vos solo elegís.`, 70, y + 40,
        { size: 48, color: "#fff", ancho: W - 140 });
      caja(ctx, 70, y + 50, W - 140, 170, 24, "rgba(255,255,255,.12)");
      texto(ctx, "✔ Electrodomésticos   ✔ Celulares   ✔ Teles   ✔ Motos   ✔ Muebles", 100, y + 80,
        { size: 40, peso: 700, color: "#fff", ancho: W - 200 });
      texto(ctx, "Mirá las 10 oportunidades de la semana →", 70, y + 270, { size: 44, peso: 800, color: AMARILLO, ancho: W - 140 });
    } else if (s.tipo === "cierre") {
      let y = 300 + extra;
      y = texto(ctx, "Hacé una compra inteligente", 70, y, { size: 92, peso: 800, color: "#fff", ancho: W - 140 });
      y = texto(ctx, "Registrate gratis con tu nombre y celular y mirá en qué tienda te conviene, al contado y en cuotas.", 70, y + 30, { size: 46, color: "#fff", ancho: W - 140 });
      caja(ctx, 70, y + 60, W - 140, 120, 60, AMARILLO);
      texto(ctx, "Compará gratis en Chetek", W / 2, y + 96, { size: 50, peso: 800, color: TINTA, centro: true, ancho: W - 180 });
      texto(ctx, "Link en la bio · Precios nuevos lunes y jueves", W / 2, y + 220, { size: 34, color: "rgba(255,255,255,.85)", centro: true, ancho: W - 140 });
    } else {
      const p = s.p, c = p.mejorContado, q = p.mejorCuotas;
      const ax = W - 70 - 300;
      caja(ctx, ax, 66 + extra * 0.35, 300, 56, 28, AMARILLO);
      texto(ctx, `OPORTUNIDAD ${s.n}/10`, ax + 150, 79 + extra * 0.35, { size: 28, peso: 800, color: TINTA, centro: true });
      const cx = 60, cw = W - 120, cy = 190 + extra, ch = 960;
      caja(ctx, cx, cy, cw, ch, 36, "#fff");
      let y = texto(ctx, (D.CATEGORIAS[p.categoria] || p.categoria).toUpperCase() + ` · EN ${p.ofertas.length} TIENDAS`, cx + 50, cy + 50,
        { size: 28, peso: 700, color: VERDE });
      // Foto real del producto (de la web de la tienda) arriba a la derecha de la tarjeta.
      const foto = FOTOS.get(p.imagen), lado = 300, fx = cx + cw - 50 - lado, fy = cy + 40;
      if (foto) {
        const k = Math.min(lado / foto.width, lado / foto.height), fw = foto.width * k, fh = foto.height * k;
        ctx.drawImage(foto, fx + (lado - fw) / 2, fy + (lado - fh) / 2, fw, fh);
      }
      y = texto(ctx, p.nombre, cx + 50, y + 14, { size: foto ? 54 : 62, peso: 800, ancho: foto ? cw - 100 - lado - 30 : cw - 100, max: foto ? 4 : 3 });
      if (foto) y = Math.max(y, fy + lado);
      // Nunca se muestra la tienda más barata ni su precio: eso se ve en Chetek dejando nombre y celular.
      y += 40;
      texto(ctx, "Eligiendo bien la tienda, ahorrás hasta", cx + 50, y, { size: 36, color: GRIS });
      y = texto(ctx, D.gs(p.ahorro), cx + 50, y + 50, { size: 96, peso: 800, color: VERDE_OSC, ancho: cw - 100 });
      y = texto(ctx, `comparando ${p.ofertas.length} tiendas`, cx + 50, y + 4, { size: 44, peso: 700, ancho: cw - 100 });
      y += 40;
      caja(ctx, cx + 40, y, cw - 80, 150, 20, CLARO);
      texto(ctx, "¿Dónde te conviene, al contado y en cuotas?", cx + 70, y + 30, { size: 40, peso: 700, ancho: cw - 140, max: 2 });
      caja(ctx, cx + 40, cy + ch - 150, cw - 80, 110, 20, AMARILLO);
      texto(ctx, "Compará gratis en Chetek →", W / 2, cy + ch - 122, { size: 46, peso: 800, centro: true, ancho: cw - 120, max: 1 });
    }
    pie(ctx, W, H);
  }

  function png(W, H, s) {
    const cv = document.createElement("canvas");
    cv.width = W; cv.height = H;
    dibujar(cv.getContext("2d"), W, H, s);
    return cv.toDataURL("image/png");
  }
  function bajar(url, nombre) {
    const a = document.createElement("a");
    a.href = url; a.download = nombre; document.body.appendChild(a); a.click(); a.remove();
  }
  const nombreArchivo = (i) => `chetek-${FECHA_ISO}-${String(i + 1).padStart(2, "0")}.png`;
  let FECHA_ISO = "";

  // ---------- Textos con criterio de marketing ----------
  // Gancho en la primera línea (lo único que se ve antes de "más"), beneficio claro, llamado a dejar
  // nombre y celular (regla de Chetek: la tienda más barata y su precio solo se ven con registro),
  // una invitación a guardar/etiquetar (el algoritmo premia guardados y compartidos) y pocas etiquetas
  // (Instagram admite hasta 5). Nunca se pone % de diferencia: junto con el monto dejaría calcular el precio más bajo.
  // En Instagram y TikTok los enlaces del texto no se pueden tocar ("link en la bio/perfil");
  // en Facebook va el enlace completo con ?ref= para saber de dónde llegó cada registro.
  const enlace = (red) => `${(CFG.SITIO_URL || "").replace(/\/$/, "")}/?ref=${red}`;
  const EMOJI = { heladeras: "🧊", lavarropas: "🫧", televisores: "📺", celulares: "📱", motos: "🏍️", sommiers: "🛏️", muebles: "🛋️" };
  const ETIQ_CAT = { heladeras: "#heladeras", lavarropas: "#lavarropas", televisores: "#smarttv", celulares: "#celulares",
    motos: "#motos", sommiers: "#sommier", muebles: "#muebles" };
  let N_TIENDAS = 12;
  const semilla = (iso) => Math.floor(Date.parse(iso || "2026-01-01") / 864e5);
  const elegir = (lista, n) => lista[((n % lista.length) + lista.length) % lista.length];

  function etiquetas(cats, red) {
    const t = ["#Paraguay", "#ahorro"];
    for (const c of cats) if (ETIQ_CAT[c] && !t.includes(ETIQ_CAT[c]) && t.length < 4) t.push(ETIQ_CAT[c]);
    t.push(red === "tiktok" ? "#fyp" : "#Chetek");
    return t.join(" ");
  }
  function llamado(red) {
    const donde = red === "facebook" ? enlace(red) : `${sitio} (link en ${red === "tiktok" ? "el perfil" : "la bio"})`;
    return `👉 Compará gratis en ${donde}. Registrate con tu nombre y celular y mirá en qué tienda te conviene, al contado y en cuotas.`;
  }
  const aviso = () => `Precios de las webs de cada tienda${FECHA ? " al " + FECHA : ""}; pueden cambiar, confirmá antes de comprar.`;
  const NUEVO = { heladeras: "una heladera nueva", lavarropas: "un lavarropas nuevo", televisores: "una tele nueva",
    celulares: "un celular nuevo", motos: "una moto nueva", sommiers: "un sommier nuevo", muebles: "muebles nuevos" };

  // Estilo C (elegido por Stefan): tono positivo, sin "te están cobrando de más".
  const GANCHOS_SEMANA = [
    () => "Tu próxima compra, al mejor precio ✅",
    () => "¿Necesitás algo nuevo para tu casa? Hacé una compra inteligente con Chetek ✅",
    () => "Comprá tranquilo: Chetek compara los precios por vos ✅",
    (top) => `Esta semana, eligiendo bien la tienda, podés ahorrar hasta ${top} ✅`,
  ];
  const CIERRES = [
    "📌 Guardalo para cuando vayas a comprar.",
    "💬 Etiquetá a alguien que está por comprar algo de esta lista.",
    "🔁 Compartilo con quien esté por comprar algo nuevo.",
    "💬 ¿Cuál de estos estás por comprar? Contanos en los comentarios.",
  ];
  const CIERRES_UNA = [
    "📌 Guardalo para cuando vayas a comprar.",
    "💬 Etiquetá a alguien que lo esté buscando.",
    "🔁 Compartilo con quien lo esté buscando.",
    "💬 ¿Qué estás pensando comprar? Contanos en los comentarios.",
  ];

  function textoPost(ofertas, red) {
    const n = Math.floor(semilla(FECHA_ISO) / 7), top = D.gs(ofertas[0].ahorro);
    const gancho = elegir(GANCHOS_SEMANA, n)(top);
    const tags = etiquetas(ofertas.map((p) => p.categoria), red);
    if (red === "tiktok") return `${gancho}\n\nChetek compara por vos los precios de ${N_TIENDAS} tiendas de Paraguay: electrodomésticos, celulares, teles, motos y muebles. Vos solo elegís.\n\n${llamado(red)}\n\n${tags}`;
    const l = ofertas.map((p, i) => `${EMOJI[p.categoria] || "🔥"} ${i + 1}. ${p.nombre}: ahorrá hasta ${D.gs(p.ahorro)}`);
    return `${gancho}\n\nChetek compara por vos los precios de ${N_TIENDAS} tiendas de Paraguay. Vos solo elegís. Estas son las 10 oportunidades de ahorro de la semana${FECHA ? " (" + FECHA + ")" : ""}:\n\n` +
      `${l.join("\n")}\n\n${llamado(red)}\n\n${elegir(CIERRES, n)}\n\n${aviso()}\n\n${tags}`;
  }

  // Pieza diaria de una sola oferta: cada día cambia la forma de presentarla, siempre en tono positivo.
  const ANGULOS = [
    (p, a) => `${EMOJI[p.categoria] || "✅"} ¿Necesitás ${NUEVO[p.categoria] || "algo nuevo"}? Hacé una compra inteligente con Chetek.\n\n${p.nombre}: eligiendo bien la tienda, ahorrás hasta ${a}.`,
    (p, a) => `✅ Tu próxima compra, al mejor precio.\n\n${p.nombre} está en ${p.ofertas.length} tiendas de Paraguay y podés ahorrar hasta ${a} comparando.`,
    (p, a) => `💡 Comprá inteligente: ${p.nombre}, hasta ${a} de ahorro según dónde lo compres.`,
    (p, a) => `🛒 ¿Pensando en ${p.nombre}? Chetek compara ${p.ofertas.length} tiendas por vos: podés ahorrar hasta ${a}.`,
  ];
  function textoUna(p, k, red) {
    const cuerpo = elegir(ANGULOS, k)(p, D.gs(p.ahorro));
    return `${cuerpo}\n\n${llamado(red)}\n\n${elegir(CIERRES_UNA, k + 1)}\n\n${aviso()}\n\n${etiquetas([p.categoria], red)}`;
  }

  // Texto corto para compartir a mano en grupos de Facebook, estado de WhatsApp y chats (?ref=grupos mide cuántos registros trae).
  function textoCompartir(ofertas) {
    return `¿Alguien está por comprar heladera, tele, celular, moto o muebles? 🙌 Chetek compara gratis los precios de ${N_TIENDAS} tiendas de Paraguay, al contado y en cuotas. Esta semana hay ahorros de hasta ${D.gs(ofertas[0].ahorro)} en el mismo producto, solo eligiendo bien la tienda 👉 ${enlace("grupos")}`;
  }
  function textoCompartirUna(p) {
    return `¿Alguien busca ${p.nombre}? 🙌 Está en ${p.ofertas.length} tiendas de Paraguay y eligiendo bien la tienda se ahorra hasta ${D.gs(p.ahorro)}. En Chetek comparás gratis, al contado y en cuotas 👉 ${enlace("grupos")}`;
  }

  async function video() {
    const est = $("estadoVideo"), btn = $("hacerVideo");
    const W = 1080, H = 1920, POR = 3200, FUNDIDO = 400;
    const cv = $("lienzo"); cv.width = W; cv.height = H;
    const ctx = cv.getContext("2d");
    const tipos = ["video/mp4;codecs=avc1", "video/mp4", "video/webm;codecs=vp9", "video/webm"];
    const tipo = tipos.find((t) => window.MediaRecorder && MediaRecorder.isTypeSupported(t));
    if (!tipo) { est.textContent = "Este navegador no puede armar videos. Probá con Google Chrome."; return; }
    btn.disabled = true;
    const fotos = SLIDES.map((s) => { const c = document.createElement("canvas"); c.width = W; c.height = H; dibujar(c.getContext("2d"), W, H, s); return c; });
    const stream = cv.captureStream(30);
    const rec = new MediaRecorder(stream, { mimeType: tipo, videoBitsPerSecond: 6e6 });
    const partes = [];
    rec.ondataavailable = (e) => e.data.size && partes.push(e.data);
    const fin = new Promise((r) => (rec.onstop = r));
    rec.start(500);
    const total = fotos.length * POR, t0 = performance.now();
    await new Promise((listo) => {
      function cuadro() {
        const t = performance.now() - t0;
        if (t >= total) return listo();
        const i = Math.floor(t / POR), dentro = t - i * POR;
        ctx.globalAlpha = 1; ctx.drawImage(fotos[i], 0, 0);
        if (dentro > POR - FUNDIDO && fotos[i + 1]) { ctx.globalAlpha = (dentro - (POR - FUNDIDO)) / FUNDIDO; ctx.drawImage(fotos[i + 1], 0, 0); }
        est.textContent = `Armando el video... ${Math.round((t / total) * 100)}%`;
        requestAnimationFrame(cuadro);
      }
      cuadro();
    });
    rec.stop(); await fin;
    const blob = new Blob(partes, { type: tipo.split(";")[0] });
    const url = URL.createObjectURL(blob), ext = tipo.includes("mp4") ? "mp4" : "webm";
    $("video").src = url; $("video").hidden = false;
    bajar(url, `chetek-${FECHA_ISO}-video.${ext}`);
    est.textContent = `Listo. Se descargó "chetek-${FECHA_ISO}-video.${ext}".` + (ext === "webm" ? " TikTok lo acepta; para Reels de Instagram, conviene armarlo desde Google Chrome actualizado (sale en MP4)." : "");
    btn.disabled = false;
  }

  D.cargar().then(async ({ prods, fecha }) => {
    FECHA_ISO = (fecha || new Date().toISOString()).slice(0, 10);
    FECHA = D.fechaLinda(FECHA_ISO);
    const ofertas = D.mejoresOfertas(prods);
    TOP = ofertas.length ? D.gs(ofertas[0].ahorro) : "";
    N_TIENDAS = new Set(prods.flatMap((p) => p.ofertas.map((o) => o.tienda))).size || N_TIENDAS;
    await cargarFotos(ofertas.map((p) => p.imagen));
    SLIDES = [{ tipo: "portada" }, ...ofertas.map((p, i) => ({ tipo: "oferta", p, n: i + 1 })), { tipo: "cierre" }];
    const imgs = SLIDES.map((s) => png(1080, 1350, s));
    $("grilla").innerHTML = imgs.map((u, i) => `<figure><img src="${u}" alt="Imagen ${i + 1}"><a href="${u}" download="${nombreArchivo(i)}">Descargar ${i + 1}</a></figure>`).join("");
    $("bajarImgs").onclick = async () => { for (let i = 0; i < imgs.length; i++) { bajar(imgs[i], nombreArchivo(i)); await new Promise((r) => setTimeout(r, 350)); } };
    for (const red of ["instagram", "facebook", "tiktok"]) $("texto-" + red).value = textoPost(ofertas, red);
    document.querySelectorAll("[data-copiar]").forEach((b) => {
      b.onclick = () => { const t = $(b.dataset.copiar); t.select(); navigator.clipboard?.writeText(t.value); b.textContent = "¡Copiado!"; };
    });
    $("hacerVideo").onclick = video;
    // Para el agente de redes (herramientas/redes_auto.py): entrega todo sin descargar nada.
    window.__CHETEK_AUTO = () => ({
      fecha: FECHA_ISO, fechaLinda: FECHA, sitio, tiendas: N_TIENDAS,
      carrusel: imgs, vertical: SLIDES.map((s) => png(1080, 1920, s)),
      textos: { ...Object.fromEntries(["instagram", "facebook", "tiktok"].map((r) => [r, textoPost(ofertas, r)])),
        compartir: textoCompartir(ofertas) },
      ofertas: ofertas.map((p) => ({ nombre: p.nombre, ahorro: D.gs(p.ahorro), tiendas: p.ofertas.length,
        categoria: D.CATEGORIAS[p.categoria] || p.categoria })),
      textosUna: ofertas.map((p, k) => ({ ...Object.fromEntries(["instagram", "facebook"].map((r) => [r, textoUna(p, k, r)])),
        compartir: textoCompartirUna(p) })),
    });
    window.__CHETEK_LISTO = true;
  }).catch(() => { $("grilla").textContent = "No pudimos cargar los precios."; });
})();
