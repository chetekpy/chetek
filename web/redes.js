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
    // Una sola línea (precios, botones): se achica la letra hasta que entre entera, nunca se corta con "…".
    if (max === 1) {
      const w = ctx.measureText(String(txt)).width;
      if (w > ancho) { size = Math.floor(size * ancho / w); ctx.font = `${peso} ${size}px ${FUENTE}`; }
      max = 99;
      ancho = Infinity;
    }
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
      let y = 250 + extra;
      y = texto(ctx, "Los precios de esta semana", 70, y, { size: 104, peso: 800, color: "#fff", ancho: W - 140 });
      y = texto(ctx, `Comparamos ${N_TIENDAS} tiendas de Paraguay. Encontrá dónde está más barato, al contado y en cuotas.`, 70, y + 40,
        { size: 48, color: "#fff", ancho: W - 140 });
      caja(ctx, 70, y + 50, W - 140, 170, 24, "rgba(255,255,255,.12)");
      texto(ctx, "📱 Celulares   📺 Teles   🧊 Heladeras   🏍️ Motos   🛋️ Muebles", 100, y + 80,
        { size: 40, peso: 700, color: "#fff", ancho: W - 200 });
      texto(ctx, "Deslizá y comprá inteligente →", 70, y + 270, { size: 52, peso: 800, color: AMARILLO, ancho: W - 140 });
    } else if (s.tipo === "cierre") {
      let y = 280 + extra;
      y = texto(ctx, "Comprá inteligente", 70, y, { size: 104, peso: 800, color: "#fff", ancho: W - 140 });
      y = texto(ctx, "¿En qué tienda está más barato? Registrate gratis y miralo, al contado y en cuotas.", 70, y + 30, { size: 48, color: "#fff", ancho: W - 140 });
      caja(ctx, 70, y + 60, W - 140, 130, 65, AMARILLO);
      texto(ctx, sitio, W / 2, y + 96, { size: 56, peso: 800, color: TINTA, centro: true, ancho: W - 180 });
      texto(ctx, "👆 Link en la bio", W / 2, y + 240, { size: 64, peso: 800, color: "#fff", centro: true, ancho: W - 140 });
    } else {
      tarjeta(ctx, W, H, extra, s.p, FOTOS.get(s.p.imagen));
    }
    pie(ctx, W, H);
  }

  // ---------- Piezas con foto y precio de gancho (diseño del 03/12/2026) ----------
  // Nunca se dice en qué tienda está el precio de gancho: eso se ve en Chetek, registrándose.
  function foto(ctx, im, x, y, w, h, cat) {
    if (im) {
      const k = Math.min(w / im.width, h / im.height), fw = im.width * k, fh = im.height * k;
      ctx.drawImage(im, x + (w - fw) / 2, y + (h - fh) / 2, fw, fh);
    } else {
      ctx.font = `${Math.round(Math.min(w, h) * 0.55)}px ${FUENTE}`; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillStyle = TINTA; ctx.fillText(EMOJI[cat] || "🛒", x + w / 2, y + h / 2);
    }
  }
  const catNombre = (p) => (D.CATEGORIAS[p.categoria] || p.categoria).toUpperCase();

  // Tarjeta del carrusel (1080×1350): foto grande, nombre y "desde".
  function tarjeta(ctx, W, H, extra, p, im) {
    const cx = 60, cw = W - 120, cy = 170 + extra, ch = 1000;
    caja(ctx, cx, cy, cw, ch, 36, "#fff");
    foto(ctx, im, cx + 60, cy + 40, cw - 120, 420, p.categoria);
    let y = texto(ctx, `${catNombre(p)} · EN ${p.ofertas.length} TIENDAS`, cx + 50, cy + 490, { size: 28, peso: 700, color: VERDE });
    y = texto(ctx, p.nombre, cx + 50, y + 10, { size: 56, peso: 800, ancho: cw - 100, max: 2 });
    y = texto(ctx, "Desde", cx + 50, y + 24, { size: 36, color: GRIS });
    texto(ctx, D.gs(p.desde), cx + 50, y + 2, { size: 104, peso: 800, color: VERDE_OSC, ancho: cw - 100, max: 1 });
    caja(ctx, cx + 40, cy + ch - 150, cw - 80, 110, 20, AMARILLO);
    texto(ctx, "¿En qué tienda? Miralo gratis 👆", W / 2, cy + ch - 122, { size: 44, peso: 800, centro: true, ancho: cw - 120, max: 1 });
  }

  // Imagen de la publicación de enlace de Facebook (1200×630): se toca y lleva a la página del producto.
  function enlaceFb(ctx, p, im) {
    const W = 1200, H = 630;
    ctx.fillStyle = VERDE; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = VERDE_OSC; ctx.beginPath(); ctx.arc(W + 40, -60, 320, 0, 7); ctx.fill();
    caja(ctx, 40, 40, 550, 550, 32, "#fff");
    foto(ctx, im, 70, 70, 490, 490, p.categoria);
    logo(ctx, 630, 44, 44);
    let y = texto(ctx, catNombre(p), 630, 120, { size: 26, peso: 700, color: AMARILLO, ancho: 530 });
    y = texto(ctx, p.nombre, 630, y + 8, { size: 46, peso: 800, color: "#fff", ancho: 530, max: 3 });
    y = texto(ctx, "Desde", 630, y + 16, { size: 30, color: "rgba(255,255,255,.85)" });
    texto(ctx, D.gs(p.desde), 630, y, { size: 76, peso: 800, color: AMARILLO, ancho: 540, max: 1 });
    caja(ctx, 630, 500, 530, 90, 45, AMARILLO);
    texto(ctx, "¿En qué tienda? Tocá y miralo", 895, 524, { size: 32, peso: 800, color: TINTA, centro: true, ancho: 500, max: 1 });
  }

  // Reel (1080×1920, 15 s): cuadro del segundo t. Pregunta → precios de varias tiendas → "desde" + link en la bio.
  const REEL_SEG = 15;
  const lim = (x) => Math.max(0, Math.min(1, x));
  const suave = (x) => 1 - Math.pow(1 - lim(x), 3);
  const mezcla = (a, b, k) => a + (b - a) * k;
  function preciosReel(p) {
    const ps = p.ofertas.filter((o) => !o.sinStock).map((o) => o.contado).sort((a, b) => b - a);
    if (ps.length <= 5) return ps;
    return [0, 1, 2, 3].map((i) => ps[Math.round((i * (ps.length - 1)) / 4)]).concat(ps[ps.length - 1]);
  }
  function cuadroReel(ctx, p, im, t) {
    const W = 1080, H = 1920;
    ctx.globalAlpha = 1;
    ctx.fillStyle = VERDE; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = VERDE_OSC; ctx.beginPath(); ctx.arc(W + 80, -60, 460, 0, 7); ctx.fill();
    logo(ctx, 70, 90, 72);
    // 1) Foto grande con zoom suave; desde los 2 s se achica hacia arriba.
    // Sin fundido de entrada: el primer cuadro es la miniatura del Reel (04/12 salía un fondo verde vacío).
    const k = suave((t - 2) / 0.8), entra = 1;
    const lado = mezcla(900, 340, k), fx = mezcla(90, 90, k), fy = mezcla(300, 240, k);
    const zoom = mezcla(1.08, 1, suave(t / 2));
    ctx.globalAlpha = entra;
    caja(ctx, fx, fy, lado, lado, 40, "#fff");
    ctx.save(); ctx.translate(fx + lado / 2, fy + lado / 2); ctx.scale(zoom, zoom);
    foto(ctx, im, -lado / 2 + lado * 0.07, -lado / 2 + lado * 0.07, lado * 0.86, lado * 0.86, p.categoria);
    ctx.restore();
    // Pregunta: debajo de la foto al principio, al lado de la foto después.
    if (k < 1) {
      ctx.globalAlpha = entra * (1 - k);
      let y = texto(ctx, "¿Dónde está más barato el", 90, 1260, { size: 58, color: "#fff", ancho: 900 });
      texto(ctx, p.nombre + "?", 90, y + 6, { size: 76, peso: 800, color: AMARILLO, ancho: 900, max: 3 });
    }
    if (k > 0) {
      ctx.globalAlpha = k;
      let y = texto(ctx, catNombre(p), 470, 250, { size: 30, peso: 700, color: AMARILLO, ancho: 540 });
      texto(ctx, p.nombre, 470, y + 8, { size: 50, peso: 800, color: "#fff", ancho: 540, max: 4 });
    }
    // 2) Precios de las tiendas, de mayor a menor, sin decir cuál tienda es; el más bajo se destaca.
    const ps = preciosReel(p);
    if (t >= 2 && t < 9.6) {
      const salida = 1 - suave((t - 9) / 0.6);
      ps.forEach((precio, i) => {
        const a = suave((t - 2.6 - i * 1.15) / 0.5);
        if (a <= 0) return;
        const ultimo = i === ps.length - 1, y = 720 + i * 215, dx = (1 - a) * 300;
        ctx.globalAlpha = a * salida;
        caja(ctx, 90 + dx, y, 900, 180, 28, ultimo ? AMARILLO : "#fff");
        texto(ctx, `Tienda ${i + 1} 🔒`, 130 + dx, y + 62, { size: 44, peso: 700, color: ultimo ? TINTA : GRIS });
        ctx.font = `800 ${ultimo ? 64 : 52}px ${FUENTE}`; ctx.textAlign = "right"; ctx.textBaseline = "middle";
        ctx.fillStyle = ultimo ? VERDE_OSC : TINTA; ctx.fillText(D.gs(precio), 950 + dx, y + 92);
        if (!ultimo && t > 2.6 + (ps.length - 1) * 1.15) { // tachado cuando aparece el más barato
          ctx.strokeStyle = "rgba(200,40,40,.8)"; ctx.lineWidth = 6;
          ctx.beginPath(); ctx.moveTo(620 + dx, y + 92); ctx.lineTo(955 + dx, y + 92); ctx.stroke();
        }
      });
    }
    // 3) Cierre: desde + link en la bio latiendo.
    const c = suave((t - 9.4) / 0.7);
    if (c > 0) {
      ctx.globalAlpha = c;
      let y = texto(ctx, "Desde", W / 2, 820, { size: 60, color: "#fff", centro: true });
      y = texto(ctx, D.gs(p.desde), W / 2, y, { size: 150, peso: 800, color: AMARILLO, centro: true, ancho: 1000, max: 1 });
      y = texto(ctx, "¿En qué tienda?", W / 2, y + 30, { size: 72, peso: 800, color: "#fff", centro: true });
      y = texto(ctx, `Miralo gratis en ${sitio}`, W / 2, y + 14, { size: 46, color: "#fff", centro: true, ancho: 960 });
      const late = 1 + 0.06 * Math.sin(t * 7);
      ctx.save(); ctx.translate(W / 2, y + 150); ctx.scale(late, late);
      caja(ctx, -380, -75, 760, 150, 75, AMARILLO);
      texto(ctx, "👆 Link en la bio", 0, -38, { size: 64, peso: 800, color: TINTA, centro: true });
      ctx.restore();
    }
    ctx.globalAlpha = 1;
    texto(ctx, `Precios de las webs de cada tienda${FECHA ? " al " + FECHA : ""}. Pueden cambiar: confirmá en la tienda.`, W / 2, H - 110,
      { size: 26, color: "rgba(255,255,255,.75)", centro: true, ancho: W - 140 });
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
  const EMOJI = { heladeras: "🧊", lavarropas: "🫧", televisores: "📺", celulares: "📱", motos: "🏍️", sommiers: "🛏️", muebles: "🛋️", aires: "❄️" };
  const ETIQ_CAT = { heladeras: "#heladeras", lavarropas: "#lavarropas", televisores: "#smarttv", celulares: "#celulares",
    motos: "#motos", sommiers: "#sommier", muebles: "#muebles", aires: "#aireacondicionado" };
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
    celulares: "un celular nuevo", motos: "una moto nueva", sommiers: "un sommier nuevo", muebles: "muebles nuevos", aires: "un aire nuevo" };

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
    // ---- Piezas nuevas para el agente: elige en Python (redes_eleccion.py) y dibuja acá. ----
    const porNombre = new Map(prods.map((p) => [p.nombre, p]));
    const slugs = await fetch("p/indice.json").then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
    const slugDe = new Map(Object.entries(slugs).map(([s, v]) => [v.nombre, s]));
    const slugJs = (n) => D.sinAcentos(n).replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 80).replace(/-+$/, "") || "producto";
    async function fotoDe(url) { if (!url) return null; if (!FOTOS.has(url)) await cargarFotos([url]); return FOTOS.get(url) || null; }
    function lienzo(W, H) { const c = document.createElement("canvas"); c.width = W; c.height = H; return c; }
    window.__CHETEK_PRODUCTOS = () => prods.map((p) => ({
      nombre: p.nombre, categoria: p.categoria, desde: p.desde, desdeTxt: D.gs(p.desde), tiendas: p.ofertas.length,
      conStock: p.conStock, slug: slugDe.get(p.nombre) || slugJs(p.nombre),
      imagenes: p.fotos,
      precios: p.ofertas.filter((o) => !o.sinStock).map((o) => o.contado).sort((a, b) => b - a),
      categoriaNombre: D.CATEGORIAS[p.categoria] || p.categoria,
    }));
    window.__CHETEK_PIEZA = async (nombre, formato, url) => {
      const p = porNombre.get(nombre), im = await fotoDe(url);
      if (formato === "enlace") { const c = lienzo(1200, 630); enlaceFb(c.getContext("2d"), p, im); return c.toDataURL("image/jpeg", 0.92); }
      const c = lienzo(1080, 1350), ctx = c.getContext("2d");
      if (formato === "tarjeta") dibujar(ctx, 1080, 1350, { tipo: "oferta", p: { ...p, imagen: url } });
      else dibujar(ctx, 1080, 1350, { tipo: formato });
      return c.toDataURL("image/jpeg", 0.92);
    };
    let reelLienzo = null;
    window.__CHETEK_REEL = async (nombre, url, t) => {
      const p = porNombre.get(nombre), im = await fotoDe(url);
      reelLienzo = reelLienzo || lienzo(1080, 1920);
      cuadroReel(reelLienzo.getContext("2d"), p, im, t);
      return reelLienzo.toDataURL("image/jpeg", 0.85);
    };
    window.__CHETEK_REEL_SEG = REEL_SEG;
    window.__CHETEK_INFO = { fecha: FECHA_ISO, fechaLinda: FECHA, sitio, tiendas: N_TIENDAS };
    // La primera foto que se puede dibujar (si una tienda la bloquea o no existe, prueba la siguiente; si ninguna, null).
    window.__CHETEK_PRIMERA_FOTO = async (urls) => { for (const u of urls || []) if (await fotoDe(u)) return u; return null; };
    window.__CHETEK_LISTO = true;
  }).catch(() => { $("grilla").textContent = "No pudimos cargar los precios."; });
})();
