// Armado de productos y ofertas.
(function () {
  const TIENDAS = {
    bristol: "Bristol", gonzalito: "Tienda Gonzalito", alex: "Alex", electroban: "Electroban",
    gonzalezgimenez: "González Giménez", olier: "Olier", suenolar: "Sueñolar", koala: "Koala",
    nissei: "Nissei", inverfin: "Inverfin", chacomer: "Chacomer", electrojet: "Electrojet",
    tupi: "Tupi", electromax: "Electromax", wilmar: "Wilmar Center", rubendario: "Rubén Darío Comercial",
    gohome: "Go Home", bigcenter: "Big Center", mecal: "Mecal", universo: "Universo", pits: "Pits",
    visuar: "Visuar", shoppingchina: "Shopping China", centralshop: "Central Shop", hogarfeliz: "Hogar Feliz",
    alemaniacell: "Alemania Cell", reimpex: "Reimpex", megaelectronicos: "Mega Electrónicos",
    electrostock: "ElectroStock", tecnostore: "TecnoStore",
    matalon: "Matalon", xmarket: "XMarket", artaza: "Artaza Hermanos", essenziale: "Essenziale", unicentro: "Unicentro", piramide: "Pirámide",
    sada: "Sada", lemirson: "Lemirson", acuotitas: "A Cuotitas", mercadodigital: "Mercado Digital", zulia: "Zulia",
    sanrafael: "Comercial San Rafael", perezramirez: "Pérez Ramírez", grandshop: "GrandShop",
    personal: "Personal", claro: "Claro", tigo: "Tigo",
    misionera: "Misionera", comforthouse: "Comfort House", jk: "JK", casadaniela: "Casa Daniela", sauce: "Sauce",
    tioiphonero: "Tío Iphonero", megared: "Megared", hometienda: "Home Tienda", ibitec: "Ibitec",
    rincon: "Rincón", fullhogar: "Full Hogar", electromuebles: "Electromuebles", innovagame: "Innovagame", fazzil: "Fazzil",
    syopar: "Syopar", americashop: "America Shop", lahora: "La Hora de las Compras", computex: "Computex", creditop: "Creditop",
  };
  const CATEGORIAS = {
    celulares: "Celulares", televisores: "Televisores", heladeras: "Heladeras", congeladores: "Congeladores",
    cocinas: "Cocinas y hornos", pequenos: "Pequeños electro",
    lavarropas: "Lavarropas", aires: "Climatización", motos: "Motos", sommiers: "Sommiers", muebles: "Muebles",
    audio: "Audio",
  };

  // Las listas pesan 17 MB: leídas de un tirón congelaban varios segundos un teléfono económico (23/12). Se leen de a
  // pedacitos de 10 milésimas, para que mientras tanto se pueda tocar, escribir y mirar los movimientos.
  let turno = performance.now();
  const cansado = () => performance.now() - turno > 10;
  const respirar = () => new Promise((sigue) => {
    const c = new MessageChannel();
    c.port1.onmessage = () => { c.port1.close(); turno = performance.now(); sigue(); };
    c.port2.postMessage(0);
  });

  async function parseCSV(txt) {
    const filas = [], n = txt.length;
    let cab = null, i = 0;
    while (i < n) {
      if (cansado()) await respirar();
      const fila = [];
      for (;;) {
        if (txt[i] === '"') {
          let k = txt.indexOf('"', i + 1);
          while (k >= 0 && txt[k + 1] === '"') k = txt.indexOf('"', k + 2);
          if (k < 0) k = n;
          fila.push(txt.slice(i + 1, k).replace(/""/g, '"')); i = k + 1;
        } else {
          let k = i;
          for (; k < n; k++) { const x = txt.charCodeAt(k); if (x === 44 || x === 10 || x === 13) break; }
          fila.push(txt.slice(i, k)); i = k;
        }
        if (txt[i] !== ",") break;
        i++;
      }
      if (txt[i] === "\r") i++;
      if (txt[i] === "\n") i++;
      if (fila.length === 1 && fila[0] === "") continue;
      if (!cab) { cab = fila; continue; }
      const o = {};
      for (let j = 0; j < cab.length; j++) o[cab[j]] = fila[j] ?? "";
      filas.push(o);
    }
    return filas;
  }

  // Se muestran con su cartel, pero nunca ganan (21/12): desaparecen en horas.
  const AVISOS = { outlet: "Outlet", ultimas: "Últimas unidades", detalles: "Con detalles", pedido: "A pedido", bloqueado: "Bloqueado a su red", confirmar: "Precio a confirmar" };

  const A_MANO = new Set(["tigo"]);

  const num = (s) => (s === "" || s == null ? null : Number(s));
  const gs = (n) => (n == null ? "" : "Gs. " + Math.round(n).toLocaleString("es-PY").replace(/,/g, "."));
  const sinAcentos = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  // Hasta el 22/12 los iPhone figuraban como "Apple 16 128GB": se siguen encontrando con el nombre viejo.
  const nombreViejo = (n) => n.replace(/^iPhone /, "Apple ");
  const mismoNombre = (a, b) => nombreViejo(a) === nombreViejo(b);

  // No son fotos del producto: imágenes vacías de Universo, logo de Mecal y "sin imagen" de Hogar Feliz. Y tampoco la que una
  // tienda repite en categorías distintas (la del aire Tokyo era la misma que la de un iPhone: tarjeta en blanco, 1/1/2027).
  const SIN_FOTO = /universo\.com\.py\/storage\/(tags|images)\/|\/logo\.svg|\/sin-imagen\./;
  function sacarRepetidas(grupos) {
    const donde = new Map(), repetidas = new Set();
    for (const g of grupos) for (const o of g.ofertas) if (o.imagen) { if ((donde.get(o.imagen) || g.categoria) !== g.categoria) repetidas.add(o.imagen); donde.set(o.imagen, g.categoria); }
    if (repetidas.size) for (const g of grupos) for (const o of g.ofertas) if (repetidas.has(o.imagen)) o.imagen = "";
  }

  // ---- el nombre que se ve ---- (1/1/2027) En las teles sin código de modelo, el nombre arrastra restos del título de la
  // tienda ("TV Win 32\" 1366 768 2 vga e isdb"). `nombre` NO cambia: con él se arman los enlaces y se agrupa. Esto es `visible`.
  const MARCAS_TV = [["HD Play", /hd ?play/], ["TCL"], ["LG"], ["JVC"], ["FTX", /\bftx/], ["BAK"], ["ASM"], ["AIO"], ["HYE"], ["ONN"], ["Joog"], ["Interbras"], ["Audisat"], ["Ecogreen"], ["Mtek", /\bmtek\b|\bmkq?\d/], ["Insignia"], ["Magnavox"],
    ["Ecopower"], ["Konka"], ["Quick"], ["Tensei"], ["Level"], ["Xion"], ["Win"], ["Haustec"], ["Quanta"], ["Vizzion"], ["Goline"], ["Luo"]].map(([n, re]) => [n, re || new RegExp(`\\b${n.toLowerCase()}\\b`)]);
  const LINEAS_TV = [["Neo QLED", /neo ?qled/], ["QD-Mini LED", /qd[ -]?mini ?-?led|qd[ -]mini/], ["Mini LED", /mini ?-?led/], ["Micro RGB", /micro ?rgb/], ["Microled", /micro ?led/], ["OLED", /\boled/], ["ULED", /\buled/], ["QLED", /\bqled/], ["NanoCell", /\bnano/], ["Crystal", /\bcrystal/]];
  const DETALLES_TV = [["The Frame", /the frame/], ["Serif", /\bserif\b/], ["Albirroja", /albirroja/], ["Slim", /\bslim\b/], ["Edge", /\bedge(less)?\b/], ["Portátil", /portatil/], ["Reacondicionado", /reacondicionad/], ["con soundbar", /\bsound ?bar|barra de sonido/], ["120 Hz", /\b120 ?hz/], ["144 Hz", /\b144 ?hz/]];
  const NO_MODELO_TV = /^(\d+|hdr\d*\+?|\d+k|\d+hz|\d+plg|\d+v|\d+(mp|w|gb|nits|bit|core|da|hdmi|usb|cm)|isdb\w*|hdmi\d*|usb\d*|full|uhd|fhd|hd|tv|led\d*|qled|oled|uled|wifi\d*|web ?os\d*|whaleos\d*|vidaa\d*|android\d*|bt\d*|\d+x\d+p?|\d+p)$/;
  function visible(g) {
    // "Home theater" le dicen las tiendas al mueble para la tele (1/1/2027). Igual en chetek/normalize.py, nombre_para_mostrar.
    if (g.categoria === "muebles" && /\bhome theat(er|re)\b/i.test(g.nombre)) return ("Mueble para TV " + g.nombre.replace(/\bhome theat(er|re)\b|\bestante\b|\+?\s*\baspiradora\b( de)?( regalo)?/gi, " ")).replace(/\s+/g, " ").replace(/\b(\S+) \1\b/g, "$1").trim();
    if (/ Altura Diametro \d+"$/.test(g.nombre)) { const d = /con (\d+) ?cm de diametro/.exec(sinAcentos(g.ofertas[0].titulo)); if (d) return g.nombre.replace(/ Altura Diametro .*/, ` ${d[1]} cm`); } // esas pulgadas eran la altura
    if (/^(muebles|cocinas)$/.test(g.categoria) && /^(TV|Lavarropa) /.test(g.nombre)) return g.ofertas[0].titulo; // estaba en otra categoría: su nombre decía TV o lavarropa
    const m = g.categoria === "televisores" && /^TV (.*?) ?(\d{2,3})?" ?(.*)$/.exec(g.nombre);
    if (!m) return g.nombre;
    const titulos = g.ofertas.map((o) => sinAcentos(o.titulo)), hay = (re) => titulos.some((t) => re.test(t));
    if (/\b(receptor|sofa|combo|bancada|panel|home|proyector)\b/.test(titulos[0]) && !/\bled\b/.test(titulos[0])) return g.nombre; // no es una tele
    const suya = MARCAS_TV.find(([, re]) => re.test(sinAcentos(m[1])) || ((!m[1] || /^(google|roku)$/i.test(m[1])) && hay(re)));
    const marca = suya ? suya[0] : m[1], cabeza = ["TV", marca, m[2] ? m[2] + '"' : ""].filter(Boolean).join(" ");
    if (/ Google$|^4K$/.test(m[3])) return g.nombre; // los del catálogo ya están bien
    if (/^[A-Z0-9]{6,}$/.test(m[3])) return `${cabeza} ${m[3]}`; // ya dice el código de modelo
    const codigo = m[3].replace(/\.(?=\s|$)/g, "").split(" ").filter((w) => /\d/.test(w) && /[a-z]/i.test(w) && !NO_MODELO_TV.test(w.toLowerCase())).sort((a, b) => b.length - a.length)[0];
    const calidad = hay(/\b8k\b/) ? "8K" : hay(/\b4k|\buhd\b|ultra ?hd/) ? "4K" : hay(/\bfhd\b|full ?hd/) ? "Full HD" : hay(/\bhd\b(?! ?play)/) ? "HD" : "";
    const linea = (LINEAS_TV.find(([, re]) => hay(re)) || [""])[0], mas = DETALLES_TV.filter(([, re]) => re.test(sinAcentos(m[3]))).map(([n]) => n);
    return [cabeza, linea, calidad, ...mas, codigo ? codigo.toUpperCase() : ""].filter(Boolean).join(" ");
  }

  async function armarProductos(filas, unica = false) {
    const grupos = new Map();
    for (const r of filas) {
      if (cansado()) await respirar();
      if (!grupos.has(r.grupo)) grupos.set(r.grupo, { id: (unica ? "u" : "") + r.grupo, nombre: r.producto, categoria: r.categoria, unica, ofertas: [] });
      grupos.get(r.grupo).ofertas.push({
        tienda: r.tienda, tiendaNombre: TIENDAS[r.tienda] || r.tienda, titulo: r.titulo_tienda,
        contado: num(r.contado), lista: num(r.precio_lista), cuota: r.plan_cuota_mas_baja, planes: r.planes || "",
        total: num(r.total_financiado), recargo: num(r.recargo_pct), url: r.url,
        tieneCuotas: num(r.total_financiado) != null,
        conTarjeta: r.tipo_cuotas === "tarjeta", bancos: r.bancos_cuotas || "", imagen: SIN_FOTO.test(r.imagen || "") ? "" : r.imagen || "",
        sinStock: r.en_stock === "0", aviso: AVISOS[r.aviso] || "", sinContado: r.contado === "",
      });
    }
    sacarRepetidas([...grupos.values()]);
    const prods = [];
    for (const g of grupos.values()) {
      if (cansado()) await respirar();
      // Las tiendas sin stock van al final de la tabla, con su aviso: no ganan ni agrandan la diferencia (23/12). Si la
      // tienda no informa el stock (campo vacío), cuenta como disponible.
      // Outlet y últimas unidades tampoco ganan, salvo que no haya otra en stock.
      const puesto = (o) => (o.sinContado ? 3 : o.sinStock ? 2 : o.aviso ? 1 : 0);
      g.ofertas.sort((a, b) => puesto(a) - puesto(b) || a.contado - b.contado);
      const comunes = g.ofertas.filter((o) => !puesto(o));
      const conStock = comunes.length ? comunes : g.ofertas.filter((o) => !o.sinStock && !o.sinContado);
      for (const o of g.ofertas) o.vale = conStock.includes(o);
      // La que publica solo las cuotas (Tigo, 29/12) compite por la cuota, no por el contado.
      for (const o of g.ofertas) o.valeCuota = o.vale || (o.sinContado && !o.sinStock && !o.aviso);
      const conCuota = g.ofertas.filter((o) => o.valeCuota);
      g.conStock = conStock.length > 0;
      const valen = g.conStock ? conStock : g.ofertas;
      const conCuotas = (conCuota.length ? conCuota : valen).filter((o) => o.tieneCuotas).sort((a, b) => a.total - b.total);
      g.mejorContado = g.ofertas[0];
      g.peorContado = g.conStock ? conStock[conStock.length - 1] : g.mejorContado;
      g.nConStock = conStock.length;
      g.mejorCuotas = conCuotas[0] || null;
      const empatadas = valen.filter((o) => o.contado === g.mejorContado.contado).map((o) => o.tiendaNombre);
      g.dondeContado = empatadas.length > 1 ? empatadas.slice(0, -1).join(", ") + " y " + empatadas[empatadas.length - 1] : empatadas[0];
      // Precio de gancho: el contado más bajo de una tienda que no informa "sin stock" (se muestra sin decir dónde).
      g.desde = g.mejorContado.contado;
      // Gancho en cuotas (04/12: en Paraguay importa la cuota): la cuota mensual más baja con crédito de la tienda
      // (sin tarjeta de banco), en stock. Se muestra sin decir en qué tienda; es la misma que muestran las redes.
      g.cuotaGancho = null;
      for (const o of conCuota) {
        if (o.conTarjeta || !o.cuota) continue;
        const m = /(\d+)\s*x\s*Gs\.?\s*([\d.]+)/i.exec(o.cuota);
        if (!m) continue;
        const n = +m[1], monto = +m[2].replace(/\./g, "");
        if (!g.cuotaGancho || monto < g.cuotaGancho.monto || (monto === g.cuotaGancho.monto && n < g.cuotaGancho.n)) g.cuotaGancho = { n, monto, total: o.total, oferta: o };
      }
      const delataCuota = (o) => g.cuotaGancho && o.cuota && o.cuota.replace(/\./g, "").includes(String(g.cuotaGancho.monto));
      // Fotos solo de tiendas más caras que el "desde" (y que no sean la de la cuota más baja): la foto de la más
      // barata la delataría sin registrarse.
      const delatan = new Set(g.ofertas.filter((o) => o.contado <= g.desde || delataCuota(o)).map((o) => o.imagen));
      g.fotos = [...new Set(g.ofertas.filter((o) => o.contado > g.desde && o.imagen && !delatan.has(o.imagen)).map((o) => o.imagen))];
      g.imagen = g.fotos[0] || "";
      // Con registro ya no hay nada que tapar: sirve la foto de cualquier tienda.
      g.imagenReg = g.imagen || (g.ofertas.find((o) => o.imagen) || {}).imagen || "";
      g.visible = visible(g);
      g.titulos = g.ofertas.map((o) => o.titulo); // para los filtros, que no miran la tienda
      g.ahorro = g.peorContado.contado - g.mejorContado.contado;
      g.ahorroPct = g.peorContado.contado ? g.ahorro / g.peorContado.contado : 0;
      g.textoSinTienda = sinAcentos([g.nombre, g.visible, nombreViejo(g.nombre), CATEGORIAS[g.categoria] || g.categoria, ...g.titulos].join(" "));
      g.texto = g.textoSinTienda + " " + sinAcentos(g.ofertas.map((o) => o.tiendaNombre).join(" "));
      prods.push(g);
    }
    return prods;
  }

  // Semáforo (30/12, pedido de Stefan): cada precio contra el más bajo del mismo plazo. Bueno: el más bajo, o casi igual
  // (hasta 3% y hasta Gs. 50.000 más en total, como PAREJO de caso.js). Caro: 20% más o más. En el medio, medio.
  // Se comparan solo tiendas con stock y crédito propio; con menos de dos no hay color. Sirve para las cuotas (el plazo de
  // la cuota más baja) y para el contado (n = 1).
  const SEMAFORO = { parejo: 0.03, gs: 50000, caro: 0.2 };
  function color(monto, base, n) {
    const mas = monto / base - 1, total = (monto - base) * n;
    return mas <= SEMAFORO.parejo && total <= SEMAFORO.gs ? "bueno" : mas >= SEMAFORO.caro && total > SEMAFORO.gs ? "caro" : "medio";
  }
  const enPlazo = (o, n) => { const m = new RegExp(`(?:^|\\D)${n}x(\\d+)`).exec(o.planes); return m ? +m[1] : null; };
  // El mismo producto, con la cuota de un plazo en lugar de la más baja de todas. Si nadie publica ese plazo, o si ya es el de la
  // más baja, devuelve el de siempre. `base`: el producto original; `plazo`: las cuotas.
  function aPlazo(p, n) {
    p = p.base || p;
    if (!n || !p.cuotaGancho || p.cuotaGancho.n === n) return p;
    const ofertas = p.ofertas.map((o) => { const m = o.conTarjeta ? null : enPlazo(o, n); return m ? { ...o, cuota: `${n} x ${gs(m)}`, total: n * m, montoPlazo: m } : o; });
    const o = ofertas.filter((x) => x.valeCuota && x.montoPlazo).sort((a, b) => a.montoPlazo - b.montoPlazo)[0];
    if (!o) return p;
    // Sin registro, tampoco la foto de una tienda que da esta cuota: la delataría.
    const delatan = new Set(ofertas.filter((x) => x.montoPlazo === o.montoPlazo).map((x) => x.imagen)), fotos = p.fotos.filter((f) => !delatan.has(f));
    return { ...p, base: p, plazo: n, ofertas, fotos, imagen: fotos[0] || "", cuotaGancho: { n, monto: o.montoPlazo, total: o.total, oferta: o } };
  }
  function semaforo(p, como) {
    const n = como === "contado" ? 1 : p.cuotaGancho ? p.cuotaGancho.n : 0;
    if (!n) return null;
    const l = p.ofertas.map((o) => ({ o, monto: como === "contado" ? (o.vale ? o.contado : null) : o.valeCuota && !o.conTarjeta ? enPlazo(o, n) : null }))
      .filter((x) => x.monto).sort((a, b) => a.monto - b.monto);
    if (l.length < 2) return null;
    const base = l[0].monto;
    return { n, base, lista: l.map((x) => ({ ...x, color: color(x.monto, base, n), mas: Math.round((x.monto / base - 1) * 100) })) };
  }

  // Las mejores ofertas de la semana: mayor diferencia en guaraníes entre la tienda más barata y la más cara,
  // sin repetir producto y con un máximo por categoría para que haya variedad.
  // Primero los que están en 3 o más tiendas (la diferencia es más confiable que entre solo 2). Solo cuentan las que tienen stock.
  function mejoresOfertas(prods, n = 10, maxPorCategoria = 3) {
    const orden = [...prods].filter((p) => p.nConStock >= 2 && p.ahorro > 0 && p.ahorroPct < 0.6)
      .sort((a, b) => (b.nConStock >= 3) - (a.nConStock >= 3) || b.ahorro - a.ahorro);
    const out = [], porCat = {}, vistos = new Set();
    for (const p of orden) {
      const clave = sinAcentos(p.nombre).replace(/[^a-z0-9]/g, "");
      if (vistos.has(clave) || (porCat[p.categoria] || 0) >= maxPorCategoria) continue;
      vistos.add(clave); porCat[p.categoria] = (porCat[p.categoria] || 0) + 1;
      out.push(p);
      if (out.length >= n) break;
    }
    return out;
  }

  // Portada (23/12): un producto por categoría, el que está en más tiendas con stock, con foto, cuota y precio normal
  // para su categoría. El primero va grande y los demás abajo. Nadie paga por estar.
  function portada(prods, n = 12) {
    const medio = {}, porCat = {};
    for (const c of Object.keys(CATEGORIAS)) {
      const v = prods.filter((p) => p.categoria === c).map((p) => p.desde).sort((a, b) => a - b);
      medio[c] = v[v.length >> 1];
    }
    const sirven = prods.filter((p) => p.nConStock >= 4 && p.imagen && p.cuotaGancho && p.ahorroPct >= 0.08 && p.ahorroPct < 0.45 && p.desde <= medio[p.categoria] * 1.3)
      .sort((a, b) => b.nConStock - a.nConStock || b.ahorro - a.ahorro);
    for (const p of sirven) porCat[p.categoria] = porCat[p.categoria] || p;
    const out = Object.values(porCat).sort((a, b) => b.nConStock - a.nConStock || b.ahorro - a.ahorro);
    return (out.length ? out : mejoresOfertas(prods, n)).slice(0, n);
  }

  async function cargar() {
    const [csv, info] = await Promise.all([
      fetch("reporte/comparacion.csv", { cache: "no-cache" }).then((r) => {
        // Si el archivo no existe, algunos hostings devuelven la página principal (HTML) en su lugar.
        if (!r.ok || (r.headers.get("content-type") || "").includes("text/html")) throw new Error("sin datos");
        return r.text();
      }),
      fetch("reporte/info.json", { cache: "no-cache" }).then((r) => (r.ok && (r.headers.get("content-type") || "").includes("json") ? r.json() : {})).catch(() => ({})),
    ]);
    const primera = parseCSV(csv).then((filas) => armarProductos(filas));
    // Productos que vende una sola tienda (ej. motos Buler de Bristol): sección aparte, sin comparación.
    // Es la lista más pesada: va como promesa, para mostrar las ofertas sin esperarla.
    const unicas = fetch("reporte/exclusivas.csv", { cache: "no-cache" })
      .then((r) => (r.ok && !(r.headers.get("content-type") || "").includes("text/html") ? r.text() : ""))
      .then(async (t) => { await primera; return t.trim() ? armarProductos(await parseCSV(t), true) : []; }).catch(() => []);
    const prods = await primera;
    // Solo las que quedaron con precios de otro día; las cargadas a mano muestran siempre su fecha.
    const atrasadas = Object.fromEntries(Object.entries(info.atrasadas || {}).filter(([t, f]) => f !== info.fecha || A_MANO.has(t)));
    return { prods, unicas, fecha: info.fecha || null, atrasadas };
  }

  function fechaLinda(iso) {
    if (!iso) return "";
    const [a, m, d] = iso.slice(0, 10).split("-");
    return `${d}/${m}/${a}`;
  }

  // "Basa, Interfisa, Bancop" -> "Basa, Interfisa o Bancop"
  function listaO(txt) {
    const b = String(txt || "").split(",").map((x) => x.trim()).filter(Boolean);
    return b.length > 1 ? b.slice(0, -1).join(", ") + " o " + b[b.length - 1] : b[0] || "";
  }

  window.ChetekDatos = { version: "7b5e452a", cargar, semaforo, aPlazo, mejoresOfertas, portada, gs, listaO, sinAcentos, fechaLinda, mismoNombre, TIENDAS, CATEGORIAS };
})();
