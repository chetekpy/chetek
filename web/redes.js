(function () {
  const D = window.ChetekDatos, CFG = window.CHETEK || {};
  const $ = (id) => document.getElementById(id);
  const VERDE = "#0b7a4b", VERDE_OSC = "#075c38", AMARILLO = "#ffd23f", TINTA = "#14201a", GRIS = "#5b6660", CLARO = "#e4f5ec";
  const FUENTE = 'system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif';
  const sitio = (CFG.SITIO_URL || "").replace(/^https?:\/\//, "").replace(/\/$/, "");
  let SLIDES = [], FECHA = "", TOP = "";
  // 08/12: Olfita (la perrita) y Lupi (su lupa) en las piezas, si cargan; si no, la pieza sale igual.
  const MASCOTA = {};
  const mascotaLista = Promise.all(Object.entries({ olfateando: "img/olfita-olfateando.webp", sorprendida: "img/olfita-sorprendida.webp", lupi: "img/lupi.webp" })
    .map(([k, u]) => new Promise((ok) => { const im = new Image(); im.onload = () => { MASCOTA[k] = im; ok(); }; im.onerror = ok; im.src = u; })));
  // Dibuja la mascota k con su base en (x, yBase), de alto h, centrada en x (o pegada a la derecha si der;
  // con der = "izq", pegada a la izquierda).
  function mascota(ctx, k, x, yBase, h, der = false) {
    const im = MASCOTA[k]; if (!im) return;
    const w = im.width * h / im.height;
    ctx.drawImage(im, der === "izq" ? x : der ? x - w : x - w / 2, yBase - h, w, h);
  }
  // 11/12: Instagram bloqueó la cuenta por publicaciones que parecían repetidas. El diseño de las fotos cambia
  // cada día (fondo, mascota, lado del logo y orden de foto y precio); las piezas de un mismo día lo comparten.
  // Son 5 diseños y 7 textos: la misma combinación vuelve recién a los 35 días.
  const DISENOS = [
    { fondo: VERDE, circulo: VERDE_OSC, mascota: "lupi", espejo: false, textoArriba: false },
    { fondo: "#0a5f6b", circulo: "#074650", mascota: "olfateando", espejo: true, textoArriba: true },
    { fondo: VERDE_OSC, circulo: VERDE, mascota: "sorprendida", espejo: false, textoArriba: true },
    { fondo: TINTA, circulo: VERDE_OSC, mascota: "lupi", espejo: true, textoArriba: false },
    { fondo: VERDE, circulo: "rgba(255,210,63,.22)", mascota: "olfateando", espejo: false, textoArriba: true },
  ];
  const diseno = () => {
    const n = window.__CHETEK_DISENO ?? Math.floor((Date.now() - 3 * 36e5) / 864e5);  // día de Paraguay
    return DISENOS[((n % DISENOS.length) + DISENOS.length) % DISENOS.length];
  };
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
  // Logo: "Chetek." sobre una caja verde oscuro, con el punto amarillo (diseño del 07/12/2026).
  function logo(ctx, x, y, size = 64) {
    ctx.font = `800 ${size}px ${FUENTE}`; ctx.textAlign = "left"; ctx.textBaseline = "top";
    const total = ctx.measureText("Chetek.").width, pad = size * 0.3;
    caja(ctx, x - pad, y - pad * 0.6, total + pad * 2, size * 1.15 + pad * 1.2, size * 0.25, VERDE_OSC);
    ctx.fillStyle = "#fff"; ctx.fillText("Chetek", x, y);
    const w = ctx.measureText("Chetek").width;
    // Punto redondo amarillo, con la base alineada a la línea de las letras (08/12/2026).
    ctx.fillStyle = AMARILLO; ctx.beginPath();
    ctx.arc(x + w + size * 0.21, y + size * 0.9 - size * 0.15, size * 0.15, 0, 7); ctx.fill();
  }
  function logoAncho(ctx, size = 64) {
    ctx.font = `800 ${size}px ${FUENTE}`;
    return ctx.measureText("Chetek.").width + size * 0.3;
  }
  // Dirección web con fondo amarillo (pedido del 07/12/2026): la frase en blanco y la dirección sobre amarillo.
  function pie(ctx, W, H) {
    const y = H - 150, size = 40, a = "Compará gratis en ", b = sitio;
    ctx.font = `700 ${size}px ${FUENTE}`; ctx.textAlign = "left"; ctx.textBaseline = "top";
    const wa = ctx.measureText(a).width, wb = ctx.measureText(b).width;
    const x = W / 2 - (wa + wb) / 2;
    ctx.fillStyle = "#fff"; ctx.fillText(a, x, y);
    caja(ctx, x + wa - 8, y - 8, wb + 16, size * 1.4, 14, AMARILLO);
    ctx.fillStyle = TINTA; ctx.fillText(b, x + wa, y);
    texto(ctx, `Precios de cada tienda${FECHA ? " al " + FECHA : ""}. Pueden cambiar: confirmá en la tienda.`, W / 2, H - 92,
      { size: 24, color: "rgba(255,255,255,.8)", centro: true, ancho: W - 140 });
  }

  function dibujar(ctx, W, H, s) {
    const d = diseno(), oferta = s.tipo !== "portada" && s.tipo !== "cierre", espejo = oferta && d.espejo;
    ctx.fillStyle = d.fondo; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = d.circulo; ctx.beginPath(); ctx.arc(espejo ? -60 : W + 60, -40, 360, 0, 7); ctx.fill();
    const extra = (H - 1350) / 2; // en vertical se centra el contenido
    logo(ctx, espejo ? W - 70 - logoAncho(ctx) : 70, 60 + extra * 0.35);
    if (s.tipo === "portada") {
      let y = 250 + extra;
      y = texto(ctx, "Los precios de esta semana", 70, y, { size: 104, peso: 800, color: "#fff", ancho: W - 140 });
      y = texto(ctx, `Comparamos ${N_TIENDAS} tiendas de Paraguay. Encontrá dónde está más barato, al contado y en cuotas.`, 70, y + 40,
        { size: 48, color: "#fff", ancho: W - 140 });
      caja(ctx, 70, y + 50, W - 140, 170, 24, "rgba(255,255,255,.12)");
      texto(ctx, "📱 Celulares   📺 Teles   🧊 Heladeras   🏍️ Motos   🛋️ Muebles", 100, y + 80,
        { size: 40, peso: 700, color: "#fff", ancho: W - 200 });
      texto(ctx, "Deslizá y comprá inteligente →", 70, y + 270, { size: 52, peso: 800, color: AMARILLO, ancho: W - 140 });
      mascota(ctx, "olfateando", W - 50, 245 + extra, 200, true);
    } else if (s.tipo === "cierre") {
      let y = 280 + extra;
      y = texto(ctx, "Comprá inteligente", 70, y, { size: 104, peso: 800, color: "#fff", ancho: W - 140 });
      y = texto(ctx, "¿En qué tienda está más barato? Registrate gratis y miralo, al contado y en cuotas.", 70, y + 30, { size: 48, color: "#fff", ancho: W - 140 });
      caja(ctx, 70, y + 60, W - 140, 130, 65, AMARILLO);
      texto(ctx, sitio, W / 2, y + 96, { size: 56, peso: 800, color: TINTA, centro: true, ancho: W - 180 });
      texto(ctx, "👆 Link en la bio", W / 2, y + 240, { size: 64, peso: 800, color: "#fff", centro: true, ancho: W - 140 });
      mascota(ctx, "sorprendida", W - 50, 330 + extra, 230, true);
    } else {
      tarjeta(ctx, W, H, extra, s.p, FOTOS.get(s.p.imagen), d.textoArriba);
      mascota(ctx, d.mascota, espejo ? 70 : W - 70, 150 + extra * 0.35, d.mascota === "lupi" ? 120 : 140, espejo ? "izq" : true);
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
  // 04/12: en Paraguay lo que importa es la cuota. Gancho = la cuota mensual más baja con crédito de la tienda
  // (sin las de tarjeta de banco), en stock. Si ninguna tienda publica cuotas, null (se usa el contado).
  function cuotaGancho(p) {
    let mejor = null;
    for (const o of p.ofertas) {
      if (o.sinStock || o.conTarjeta || !o.cuota) continue;
      const m = /(\d+)\s*x\s*Gs\.?\s*([\d.]+)/i.exec(o.cuota);
      if (!m) continue;
      const n = +m[1], monto = +m[2].replace(/\./g, "");
      if (!mejor || monto < mejor.monto || (monto === mejor.monto && n < mejor.n)) mejor = { n, monto };
    }
    return mejor;
  }
  // "Cuotas desde" + monto grande + "por mes (16 cuotas)"; o "Desde" + contado. Devuelve la y final.
  function gancho(ctx, p, x, y, { etiqueta, grande, chico, color, colorEt, ancho }) {
    const q = cuotaGancho(p);
    y = texto(ctx, q ? "Cuotas desde" : "Desde", x, y, { size: etiqueta, color: colorEt });
    y = texto(ctx, D.gs(q ? q.monto : p.desde), x, y, { size: grande, peso: 800, color, ancho, max: 1 });
    if (q) y = texto(ctx, `por mes (${q.n} cuotas)`, x, y, { size: chico, peso: 700, color: colorEt, ancho, max: 1 });
    return y;
  }

  // Tarjeta del carrusel (1080×1350): foto grande, nombre y "desde".
  let BOTON_TARJETA = "Tocá y compará gratis 👆";  // en la foto suelta de Instagram: "link en la bio"
  function tarjeta(ctx, W, H, extra, p, im, textoArriba = false) {
    const cx = 60, cw = W - 120, cy = 170 + extra, ch = 1000;
    caja(ctx, cx, cy, cw, ch, 36, "#fff");
    if (textoArriba) {  // 11/12: variante con nombre y cuota arriba y la foto abajo, sobre el botón
      let y = texto(ctx, catNombre(p), cx + 50, cy + 50, { size: 28, peso: 700, color: VERDE });
      y = texto(ctx, p.nombre, cx + 50, y + 10, { size: 56, peso: 800, ancho: cw - 100, max: 2 });
      y = gancho(ctx, p, cx + 50, y + 20, { etiqueta: 36, grande: 100, chico: 36, color: VERDE_OSC, colorEt: GRIS, ancho: cw - 100 });
      const fy = y + 30, fh = cy + ch - 190 - fy;
      if (fh > 120) foto(ctx, im, cx + 60, fy, cw - 120, fh, p.categoria);
      else console.warn("redes: no entra la foto en la tarjeta", p.nombre);
      boton(ctx, cx + 40, cy + ch - 160, cw - 80, 124, 50, BOTON_TARJETA);
      return;
    }
    // 09/12: con nombre de 2 líneas y cuota, "por mes (N cuotas)" quedaba debajo del botón: se achica la foto
    // y el monto para que todo entre arriba del botón.
    ctx.font = `800 56px ${FUENTE}`;
    const apretado = lineas(ctx, p.nombre, cw - 100).length > 1 && cuotaGancho(p);
    const fh = apretado ? 350 : 420;
    foto(ctx, im, cx + 60, cy + 40, cw - 120, fh, p.categoria);
    let y = texto(ctx, catNombre(p), cx + 50, cy + fh + 70, { size: 28, peso: 700, color: VERDE });
    y = texto(ctx, p.nombre, cx + 50, y + 10, { size: 56, peso: 800, ancho: cw - 100, max: 2 });
    y = gancho(ctx, p, cx + 50, y + 24, { etiqueta: 36, grande: apretado ? 92 : 100, chico: 36, color: VERDE_OSC, colorEt: GRIS, ancho: cw - 100 });
    if (y > cy + ch - 176) console.warn("redes: texto de la tarjeta toca el botón", p.nombre);
    boton(ctx, cx + 40, cy + ch - 160, cw - 80, 124, 50, BOTON_TARJETA);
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
    y = texto(ctx, p.nombre, 630, y + 8, { size: 44, peso: 800, color: "#fff", ancho: 530, max: cuotaGancho(p) ? 2 : 3 });
    gancho(ctx, p, 630, y + 14, { etiqueta: 30, grande: 76, chico: 28, color: AMARILLO, colorEt: "rgba(255,255,255,.85)", ancho: 540 });
    boton(ctx, 615, 478, 560, 112, 42);
  }

  // Pieza de marca (1200×630, enlace a la web): frase corta y grande + tiendas con candado, una destacada.
  // Para que se entienda de una qué es Chetek y den ganas de tocar por curiosidad.
  // Botón naranja grande con sombra (elegido el 04/12), igual en todas las piezas.
  function boton(ctx, x, y, w, h, size, txt = "Tocá y compará gratis 👉") {
    ctx.save(); ctx.shadowColor = "rgba(0,0,0,.35)"; ctx.shadowBlur = 18; ctx.shadowOffsetY = 6;
    caja(ctx, x, y, w, h, h / 2, "#ff6a13");
    ctx.restore();
    texto(ctx, txt, x + w / 2, y + (h - size * 1.18) / 2 + 2, { size, peso: 800, color: "#fff", centro: true, ancho: w - 50, max: 1 });
  }
  // Historia (1080×1920) de Facebook e Instagram (04/12). Arriba y abajo quedan tapados por la app: lo importante
  // (foto, cuota y botón) va en el medio, que es también lo que se ve en la miniatura de la barra de historias.
  function historiaImg(ctx, p, im) {
    const W = 1080, H = 1920;
    ctx.globalAlpha = 1;
    const d = diseno();
    ctx.fillStyle = d.fondo; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = d.circulo; ctx.beginPath(); ctx.arc(d.espejo ? -60 : W + 60, -40, 520, 0, 7); ctx.fill();
    ctx.beginPath(); ctx.arc(d.espejo ? W + 80 : -80, H + 60, 420, 0, 7); ctx.fill();
    logo(ctx, d.espejo ? W - 80 - logoAncho(ctx, 76) : 80, 190, 76);
    caja(ctx, 60, 330, W - 120, 1210, 44, "#fff");
    foto(ctx, im, 120, 380, W - 240, 560, p.categoria);
    let y = texto(ctx, catNombre(p), 120, 975, { size: 34, peso: 700, color: VERDE });
    y = texto(ctx, p.nombre, 120, y + 8, { size: 60, peso: 800, ancho: W - 240, max: 2 });
    gancho(ctx, p, 120, y + 24, { etiqueta: 42, grande: 120, chico: 42, color: VERDE_OSC, colorEt: GRIS, ancho: W - 240 });
    boton(ctx, 90, 1590, W - 180, 150, 60, "Link en el perfil 👆");
    const mk = d.mascota === "lupi" ? "olfateando" : d.mascota;  // Lupi solo es chico; en la historia va Olfita
    mascota(ctx, mk, d.espejo ? 70 : W - 70, 330, 220, d.espejo ? "izq" : true);
    texto(ctx, `Precios de cada tienda${FECHA ? " al " + FECHA : ""}. Pueden cambiar.`, W / 2, 1490,
      { size: 26, color: GRIS, centro: true, ancho: W - 200 });
  }
  function marcaFb(ctx, titulo, sub) {
    const W = 1200, H = 630;
    ctx.globalAlpha = 1;
    ctx.fillStyle = VERDE; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = VERDE_OSC; ctx.beginPath(); ctx.arc(W + 40, H + 40, 360, 0, 7); ctx.fill();
    logo(ctx, 60, 48, 46);
    const largo = titulo.length > 22;  // frases largas, letra más chica para que no choque con el botón
    let y = texto(ctx, titulo, 60, largo ? 135 : 150, { size: largo ? 68 : 84, peso: 800, color: AMARILLO, ancho: 660, alto: 1.05, max: 3 });
    texto(ctx, sub, 60, y + 18, { size: 38, peso: 600, color: "#fff", ancho: 620, max: 2 });
    boton(ctx, 50, 470, 640, 120, 46);
    mascota(ctx, "lupi", 1150, 100, 80, true);
    [0, 1, 2].forEach((i) => {
      const ultimo = i === 2, x = 760, yy = 110 + i * 150;
      caja(ctx, x, yy, 380, 120, 26, ultimo ? AMARILLO : "#fff");
      texto(ctx, `Tienda ${i + 1}`, x + 30, yy + 24, { size: 30, peso: 700, color: ultimo ? TINTA : GRIS });
      texto(ctx, ultimo ? "¿La cuota más baja? ✔" : "Cuota 🔒", x + 30, yy + 64, { size: 34, peso: 800,
        color: ultimo ? VERDE_OSC : TINTA, ancho: 330, max: 1 });
      if (!ultimo) {
        ctx.strokeStyle = "rgba(200,40,40,.85)"; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(x + 26, yy + 84); ctx.lineTo(x + 200, yy + 84); ctx.stroke();
      }
    });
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
    texto(ctx, `Precios de cada tienda${FECHA ? " al " + FECHA : ""}. Pueden cambiar: confirmá en la tienda.`, W / 2, H - 110,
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
  const EMOJI = { heladeras: "🧊", congeladores: "🧊", cocinas: "🍳", pequenos: "☕", lavarropas: "🫧", limpieza: "🧹", ventiladores: "🌀", televisores: "📺", celulares: "📱", motos: "🏍️", sommiers: "🛏️", muebles: "🛋️", aires: "❄️", audio: "🔊" };
  const ETIQ_CAT = { heladeras: "#heladeras", congeladores: "#congeladores", cocinas: "#cocina", pequenos: "#electrodomesticos", lavarropas: "#lavarropas", limpieza: "#hogar", ventiladores: "#ventiladores", televisores: "#smarttv", celulares: "#celulares",
    motos: "#motos", sommiers: "#sommier", muebles: "#muebles", aires: "#aireacondicionado", audio: "#audio" };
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
  const aviso = () => `Precios de cada tienda${FECHA ? " al " + FECHA : ""}; pueden cambiar, confirmá antes de comprar.`;
  const NUEVO = { heladeras: "una heladera nueva", congeladores: "un congelador nuevo", cocinas: "una cocina nueva", pequenos: "un electrodoméstico nuevo", lavarropas: "un lavarropas nuevo", limpieza: "una aspiradora o plancha nueva", ventiladores: "un ventilador nuevo", televisores: "una tele nueva",
    celulares: "un celular nuevo", motos: "una moto nueva", sommiers: "un sommier nuevo", muebles: "muebles nuevos", aires: "un aire nuevo",
    audio: "un parlante nuevo" };

  // Estilo C (elegido): tono positivo, sin "te están cobrando de más".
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
      cuota: cuotaGancho(p),
      conStock: p.conStock, slug: slugDe.get(p.nombre) || slugJs(p.nombre),
      imagenes: p.fotos,
      precios: p.ofertas.filter((o) => !o.sinStock).map((o) => o.contado).sort((a, b) => b - a),
      categoriaNombre: D.CATEGORIAS[p.categoria] || p.categoria,
    }));
    window.__CHETEK_PIEZA = async (nombre, formato, url) => {
      const p = porNombre.get(nombre), im = await fotoDe(url);
      if (formato === "enlace") { const c = lienzo(1200, 630); enlaceFb(c.getContext("2d"), p, im); return c.toDataURL("image/jpeg", 0.92); }
      const c = lienzo(1080, 1350), ctx = c.getContext("2d");
      if (formato === "historia") { const c = lienzo(1080, 1920); historiaImg(c.getContext("2d"), p, im); return c.toDataURL("image/jpeg", 0.9); }
      if (formato === "ig") {  // foto suelta de Instagram (04/12): el enlace no se toca, va en la bio
        BOTON_TARJETA = "Link en la bio 👆";
        dibujar(ctx, 1080, 1350, { tipo: "oferta", p: { ...p, imagen: url } });
        BOTON_TARJETA = "Tocá y compará gratis 👆";
      } else if (formato === "tarjeta") dibujar(ctx, 1080, 1350, { tipo: "oferta", p: { ...p, imagen: url } });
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
    window.__CHETEK_MARCA = (titulo, sub) => {
      const c = lienzo(1200, 630); marcaFb(c.getContext("2d"), titulo, sub); return c.toDataURL("image/jpeg", 0.92);
    };
    window.__CHETEK_REEL_SEG = REEL_SEG;
    window.__CHETEK_INFO = { fecha: FECHA_ISO, fechaLinda: FECHA, sitio, tiendas: N_TIENDAS };
    // La primera foto que se puede dibujar (si una tienda la bloquea o no existe, prueba la siguiente; si ninguna, null).
    window.__CHETEK_PRIMERA_FOTO = async (urls) => { for (const u of urls || []) if (await fotoDe(u)) return u; return null; };
    await mascotaLista;
    window.__CHETEK_LISTO = true;
  }).catch(() => { $("grilla").textContent = "No pudimos cargar los precios."; });
})();
