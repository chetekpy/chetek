(function () {
  const D = window.ChetekDatos, CFG = window.CHETEK || {};
  const $ = (id) => document.getElementById(id);
  const VERDE = "#0b7a4b", VERDE_OSC = "#075c38", AMARILLO = "#ffd23f", TINTA = "#14201a", GRIS = "#5b6660", CLARO = "#e4f5ec";
  const FUENTE = 'system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif';
  const sitio = (CFG.SITIO_URL || "").replace(/^https?:\/\//, "").replace(/\/$/, "");
  let SLIDES = [], FECHA = "";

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
      let y = 300 + extra;
      caja(ctx, 70, y, 330, 64, 32, AMARILLO);
      texto(ctx, "ESTA SEMANA", 235, y + 14, { size: 34, peso: 800, color: TINTA, centro: true });
      y = texto(ctx, "Las 10 mejores ofertas", 70, y + 110, { size: 104, peso: 800, color: "#fff", ancho: W - 140 });
      y = texto(ctx, "en tiendas de Paraguay", 70, y + 10, { size: 56, peso: 600, color: AMARILLO, ancho: W - 140 });
      texto(ctx, "Mismo producto, hasta millones de guaraníes de diferencia entre tiendas. ¿Dónde está más barato? Descubrilo en Chetek.", 70, y + 50,
        { size: 40, color: "#fff", ancho: W - 160 });
      texto(ctx, "Deslizá →", W - 290, H - 260 - extra * 0.4, { size: 44, peso: 800, color: AMARILLO, ancho: 400 });
    } else if (s.tipo === "cierre") {
      let y = 330 + extra;
      y = texto(ctx, "¿Buscás otro producto?", 70, y, { size: 92, peso: 800, color: "#fff", ancho: W - 140 });
      y = texto(ctx, "Descubrí gratis en Chetek en qué tienda está más barato, al contado y en cuotas.", 70, y + 30, { size: 46, color: "#fff", ancho: W - 140 });
      caja(ctx, 70, y + 60, W - 140, 120, 60, AMARILLO);
      texto(ctx, sitio, W / 2, y + 96, { size: 50, peso: 800, color: TINTA, centro: true, ancho: W - 180 });
      texto(ctx, "Link en la bio · Se actualiza lunes y jueves", W / 2, y + 220, { size: 34, color: "rgba(255,255,255,.85)", centro: true, ancho: W - 140 });
    } else {
      const p = s.p, c = p.mejorContado, q = p.mejorCuotas;
      const ax = W - 70 - 300;
      caja(ctx, ax, 66 + extra * 0.35, 300, 56, 28, AMARILLO);
      texto(ctx, `OFERTA ${s.n} DE 10`, ax + 150, 79 + extra * 0.35, { size: 28, peso: 800, color: TINTA, centro: true });
      const cx = 60, cw = W - 120, cy = 190 + extra, ch = 960;
      caja(ctx, cx, cy, cw, ch, 36, "#fff");
      let y = texto(ctx, (D.CATEGORIAS[p.categoria] || p.categoria).toUpperCase() + ` · EN ${p.ofertas.length} TIENDAS`, cx + 50, cy + 50,
        { size: 28, peso: 700, color: VERDE });
      y = texto(ctx, p.nombre, cx + 50, y + 14, { size: 62, peso: 800, ancho: cw - 100, max: 3 });
      // Nunca se muestra la tienda más barata ni su precio: eso se ve en Chetek dejando nombre y celular.
      y += 40;
      texto(ctx, "Mismo producto, hasta", cx + 50, y, { size: 36, color: GRIS });
      y = texto(ctx, D.gs(p.ahorro), cx + 50, y + 50, { size: 96, peso: 800, color: VERDE_OSC, ancho: cw - 100 });
      y = texto(ctx, "de diferencia entre tiendas", cx + 50, y + 4, { size: 44, peso: 700, ancho: cw - 100 });
      y += 40;
      caja(ctx, cx + 40, y, cw - 80, 150, 20, CLARO);
      texto(ctx, "¿En cuál está más barato, al contado y en cuotas?", cx + 70, y + 30, { size: 40, peso: 700, ancho: cw - 140, max: 2 });
      caja(ctx, cx + 40, cy + ch - 150, cw - 80, 110, 20, AMARILLO);
      texto(ctx, "Descubrilo gratis en Chetek →", W / 2, cy + ch - 122, { size: 46, peso: 800, centro: true, ancho: cw - 120, max: 1 });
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

  // Un texto por red: en Instagram y TikTok los enlaces del texto no se pueden tocar ("link en la bio/perfil");
  // en Facebook va el enlace completo con ?ref= para saber de dónde llegó cada registro.
  const enlace = (red) => `${(CFG.SITIO_URL || "").replace(/\/$/, "")}/?ref=${red}`;
  const ETIQUETAS = "#Paraguay #ofertas #ahorro #cuotas #electrodomesticos #celulares #Asuncion #Chetek";
  let N_TIENDAS = 12;
  function textoPost(ofertas, red) {
    const l = ofertas.map((p, i) => `${i + 1}. ${p.nombre}: hasta ${D.gs(p.ahorro)} de diferencia entre tiendas`);
    const llamado = red === "facebook"
      ? `¿Dónde está más barato cada uno? 👉 Descubrilo gratis: ${enlace(red)}`
      : `¿Dónde está más barato cada uno? 👉 Descubrilo gratis en ${sitio} (link en ${red === "tiktok" ? "el perfil" : "la bio"})`;
    if (red === "tiktok") {
      return `🔥 Mismo producto, hasta ${D.gs(ofertas[0].ahorro)} de diferencia entre tiendas de Paraguay.\n\n` +
        `${llamado}\n\n${ETIQUETAS} #fyp`;
    }
    return `🔥 Las 10 mejores ofertas de la semana en tiendas de Paraguay${FECHA ? " (" + FECHA + ")" : ""}\n\n` +
      `Mismo producto, distinto precio. Comparamos ${N_TIENDAS} tiendas al contado y en cuotas:\n\n${l.join("\n")}\n\n` +
      `${llamado}\n\n` +
      `Precios tomados de las webs de cada tienda; pueden cambiar, confirmá antes de comprar.\n\n` + ETIQUETAS;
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

  D.cargar().then(({ prods, fecha }) => {
    FECHA_ISO = (fecha || new Date().toISOString()).slice(0, 10);
    FECHA = D.fechaLinda(FECHA_ISO);
    const ofertas = D.mejoresOfertas(prods);
    N_TIENDAS = new Set(prods.flatMap((p) => p.ofertas.map((o) => o.tienda))).size || N_TIENDAS;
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
      textos: Object.fromEntries(["instagram", "facebook", "tiktok"].map((r) => [r, textoPost(ofertas, r)])),
      ofertas: ofertas.map((p) => ({ nombre: p.nombre, ahorro: D.gs(p.ahorro), tiendas: p.ofertas.length,
        categoria: D.CATEGORIAS[p.categoria] || p.categoria })),
    });
    window.__CHETEK_LISTO = true;
  }).catch(() => { $("grilla").textContent = "No pudimos cargar los precios."; });
})();
