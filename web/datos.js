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

  // No son fotos del producto: etiqueta vacía de Universo y logo de Mecal.
  const SIN_FOTO = /universo\.com\.py\/storage\/tags\/|\/logo\.svg/;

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
      g.ahorro = g.peorContado.contado - g.mejorContado.contado;
      g.ahorroPct = g.peorContado.contado ? g.ahorro / g.peorContado.contado : 0;
      g.texto = sinAcentos([g.nombre, nombreViejo(g.nombre), CATEGORIAS[g.categoria] || g.categoria, ...g.ofertas.map((o) => o.titulo + " " + o.tiendaNombre)].join(" "));
      // "Entre las N tiendas con stock": todas las que no cuentan están sin stock.
      g.soloStock = g.ofertas.every((o) => o.vale || o.sinStock);
      g.abierto = true; // trae las ofertas; el que viene del índice público (cerrado) no las trae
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
  function semaforo(p, como) {
    if (p.abierto === false) return null; // tapado no hay ofertas: lo que se puede mostrar está en niveles()
    const n = como === "contado" ? 1 : p.cuotaGancho ? p.cuotaGancho.n : 0;
    if (!n) return null;
    const l = p.ofertas.map((o) => ({ o, monto: como === "contado" ? (o.vale ? o.contado : null) : o.valeCuota && !o.conTarjeta ? enPlazo(o, n) : null }))
      .filter((x) => x.monto).sort((a, b) => a.monto - b.monto);
    if (l.length < 2) return null;
    const base = l[0].monto;
    return { n, base, lista: l.map((x) => ({ ...x, color: color(x.monto, base, n), mas: Math.round((x.monto / base - 1) * 100) })) };
  }

  // El semáforo sin decir qué tienda es cada una: cuántas hay de cada color y desde qué cuota. Es lo único del semáforo
  // que va en el índice público (resumir), y por eso sirve igual con el producto tapado.
  function niveles(p) {
    if (p.abierto === false) return p.niveles || null;
    const s = semaforo(p, "cuotas");
    if (!s) return null;
    const colores = {};
    for (const c of ["bueno", "medio", "caro"]) {
      const l = s.lista.filter((x) => x.color === c);
      if (l.length) colores[c] = [l.length, l[0].monto, l[l.length - 1].monto > l[0].monto ? 1 : 0];
    }
    return { n: s.n, tiendas: s.lista.length, colores };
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

  // ---- La lista completa: solo para los programas que arman el índice, Olfita y las pruebas. La página no la pide. ----
  async function cargarListas() {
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

  // ---- Índice público (plan 12, enero de 2027) ----
  // La página ya no baja la lista de precios: baja un índice con lo que se ve sin registro (nombre, cuántas tiendas, la
  // cuota más baja, la diferencia) y pide las tiendas de a un producto, con el pase del registro (functions/api/producto.js).
  // Lo arma herramientas/armar_indice.mjs con estas mismas funciones: si cambia lo que se ve tapado, cambia acá.
  const palabras = (s) => sinAcentos(s).split(/[^a-z0-9]+/).filter(Boolean);
  const baseTexto = (nombre, categoria, tiendas) => sinAcentos([nombre, nombreViejo(nombre), CATEGORIAS[categoria] || categoria, ...tiendas.map((t) => TIENDAS[t] || t)].join(" "));

  // Lo público de un producto. NUNCA qué tienda tiene qué precio, ni el contado cuando hoy se muestra tapado.
  function resumir(p) {
    const tiendas = p.ofertas.map((o) => o.tienda).sort((a, b) => (TIENDAS[a] || a).localeCompare(TIENDAS[b] || b, "es"));
    const g = p.cuotaGancho, m = p.mejorCuotas, base = baseTexto(p.nombre, p.categoria, tiendas);
    const e = { i: p.id, n: p.nombre, c: p.categoria, t: tiendas, k: p.nConStock, a: p.ahorro };
    if (!p.soloStock) e.x = 1;
    // De una sola tienda no viaja ningún precio: decir el precio sería decir el de esa tienda (sin registro va tapado).
    if (g && !p.unica) e.g = [g.n, g.monto, g.total];
    // El contado "desde" se ve sin registro solo si no hay cuota y lo venden varias tiendas (cajas() en app.js).
    else if (!p.unica && p.desde != null) e.d = p.desde;
    if (m) e.m = m.conTarjeta && !p.unica ? [+(/(\d+)\s*x/i.exec(m.cuota || "") || [0, 0])[1]] : 1;
    if (p.imagen) e.f = p.imagen;
    const nv = niveles(p);
    if (nv) e.e = nv;
    // Palabras de los títulos de las tiendas que no están ya en el nombre: para que el buscador encuentre igual que antes.
    const extra = [...new Set(p.ofertas.flatMap((o) => palabras(o.titulo)))].filter((w) => !base.includes(w));
    if (extra.length) e.w = extra.join(" ");
    return e;
  }

  // El producto tapado, con la misma forma que usa la página. `orden`: su lugar por precio (el índice viene ordenado).
  function cerrado(e, unica, orden, v) {
    const g = e.g ? { n: e.g[0], monto: e.g[1], total: e.g[2], oferta: null } : null, d = e.d != null ? e.d : null;
    return {
      id: e.i, nombre: e.n, categoria: e.c, unica, abierto: false, v, orden,
      ofertas: e.t.map((t) => ({ tienda: t, tiendaNombre: TIENDAS[t] || t })),
      conStock: e.k > 0, nConStock: e.k, soloStock: !e.x, ahorro: e.a, desde: d,
      mejorContado: { contado: d }, peorContado: null, dondeContado: "",
      mejorCuotas: !e.m ? null : e.m === 1 ? { conTarjeta: false, cuota: "" } : { conTarjeta: true, cuota: `${e.m[0]} x` },
      cuotaGancho: g, imagen: e.f || "", niveles: e.e || null,
      texto: baseTexto(e.n, e.c, e.t) + (e.w ? " " + e.w : ""),
    };
  }

  const json = (ruta) => fetch(ruta, { cache: "no-cache" }).then((r) => {
    // Si el archivo no existe, algunos hostings devuelven la página principal (HTML) en su lugar.
    if (!r.ok || !(r.headers.get("content-type") || "").includes("json")) throw new Error("sin datos");
    return r.json();
  });
  async function cargar() {
    const ind = await json("reporte/indice.json");
    const prods = ind.prods.map((e, k) => cerrado(e, false, k, ind.v)), porId = new Map(prods.map((p) => [p.id, p]));
    const unicas = json("reporte/indice-unicas.json").then((u) => (u.v === ind.v ? u.prods.map((e, k) => cerrado(e, true, k, ind.v)) : [])).catch(() => []);
    return { prods, unicas, fecha: ind.fecha || null, atrasadas: ind.atrasadas || {}, portada: (ind.portada || []).map((i) => porId.get(i)).filter(Boolean) };
  }

  // ---- Las tiendas de un producto: se piden de a una, con el pase del registro ----
  const CLAVE_PASE = "chetek_pase_v1";
  let pidiendo = null;
  function pase(nuevo) {
    if (!nuevo) try { const p = localStorage.getItem(CLAVE_PASE); if (p) return Promise.resolve(p); } catch {}
    return (pidiendo = pidiendo || fetch("/api/pase", { method: "POST" }).then((r) => (r.ok ? r.json() : Promise.reject(new Error("sin pase"))))
      .then((d) => { try { localStorage.setItem(CLAVE_PASE, d.pase); } catch {} return d.pase; }).finally(() => { pidiendo = null; }));
  }
  const pedir = (p, extra, cabeceras) => fetch(`/api/producto?id=${encodeURIComponent(p.id)}&v=${encodeURIComponent(p.v || "")}${extra || ""}`, { headers: cabeceras || {}, cache: "no-store" });
  // Deja el producto abierto (con sus ofertas), en el mismo objeto. Devuelve "ok", "tope" (abrió demasiados hoy),
  // "nuevos" (los precios cambiaron mientras tenía la página abierta) o "falla".
  async function abrir(p) {
    if (p.abierto) return "ok";
    try {
      let r = await pedir(p, "", { "x-pase": await pase() });
      if (r.status === 401) r = await pedir(p, "", { "x-pase": await pase(true) }); // pase vencido o de otra época
      if (r.status === 429) return "tope";
      if (r.status === 409) return "nuevos";
      if (!r.ok) return "falla";
      const d = await r.json(), filas = d.filas.map((f) => Object.fromEntries(d.columnas.map((c, k) => [c, f[k] == null ? "" : String(f[k])])));
      const [g] = await armarProductos(filas, p.unica);
      if (!g || !mismoNombre(g.nombre, p.nombre)) return "nuevos";
      Object.assign(p, g, { id: p.id, orden: p.orden, v: p.v, texto: p.texto, abierto: true });
      return "ok";
    } catch { return "falla"; }
  }
  // Quien llega de un anuncio ve la tienda de la cuota prometida sin registrarse (12/12): es lo único que se pide sin pase.
  const tiendaAnuncio = (p) => pedir(p, "&anuncio=1").then((r) => (r.ok ? r.json() : {})).then((d) => d.tienda || "").catch(() => "");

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

  window.ChetekDatos = { version: "f6dcb14d", cargar, cargarListas, leerCSV: parseCSV, resumir, abrir, tiendaAnuncio, niveles, semaforo, mejoresOfertas, portada, gs, listaO, sinAcentos, fechaLinda, mismoNombre, TIENDAS, CATEGORIAS };
})();
