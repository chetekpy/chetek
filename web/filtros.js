// Filtros y orden de la lista de una categoría o de una búsqueda (pedido de Stefan, 1/1/2027). Lo trae app.js.
// La marca y el tamaño salen del nombre del producto y, si no lo dice, de cómo lo titulan las tiendas (p.titulos). El tipo,
// solo del nombre. Nunca se dice qué tienda lo dijo. De un código de modelo no se saca un tamaño: la Fama H-360 es de 275 litros.
// El precio: sin registro, SOLO la cuota que ya se ve; el contado va con candado, y lo de una sola tienda (precio tapado)
// queda al final al ordenar y afuera al filtrar, para no dar pistas. Con registro (reg) se usan también esos.
const llano = (s) => String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

// "clave" o "clave:Nombre como se muestra". Un espacio en la clave vale también pegado o con guion.
const COMUNES = `samsung, lg:LG, sony, tokyo, philips, aiwa, jvc:JVC, hisense, tcl:TCL, midas, zeven, electrostar, win, sansei, panasonic, jam, haustec,
 james, microsonic, kalley, smartlife, mondial, toshiba, xiaomi, redmi:Xiaomi, mi:Xiaomi, electrolux, whirlpool, whirpool:Whirlpool, consul, brastemp, midea, mideia:Midea,
 mueller, continental, bgh:BGH, electra, enxuta, mabe, frigidaire, goldstar, prae, kenwood, atlas, colormaq, suggar, britania, esmaltec, beko, hitachi,
 speed, comfee, daewoo, haier, general electric, ge:General Electric, fama, ugur, fricon, briket, gelopar, consumer, oster, rdc:RDC, carrier, gree, springer, york, trane,
 fujitsu, daikin, hyundai, sanyo, philco, elgin, westinghouse, goodweather, gw:Goodweather, olimpo, airwell, surrey, nakamura, visivo, jet, vcp:VCP, vivion,
 hd play:HD Play, smartfy, xion, bosch, candy, ariston, fischer, tramontina, nappo, quanta, parise, itatiaia, abbatec, dako, ferre, fog:FOG,
 electrobras, mega star, tecmax, kumtel, bloom, cadence, ooni, ariete, ftx:FTX, fastrax:FTX, livetech, italux, petrycoski, petrycosky:Petrycoski, venax, severin,
 cuisinart, black decker:Black+Decker, hamilton beach, matsui, decakila, gastromaq, multilaser, mox:MOX, qylar, bionica, kenok, maryland, smeg, kitchenaid:KitchenAid,
 maestro do brasil, ufesa, peabody, maxwell, cecotec, teka, siemens, llanos, franke, moulinex, ninja, gafa, orbis, longvie, ventus, sirman, progas,
 venancio, layr, mallory, arno, chigo, indurama, croix, katana, giorik, altech, caterpillar, wahson, ventos, level, jota, gol, ecopower, britanica, wanke,
 general:General, iiyama, motorola, huawei, honor, realme, oppo, lenovo, hp:HP, google, coby, enova, ata:ATA, delta, telefunken, nex:NEX, roadstar, semp, diggio, sharp, hausberg, annecy, lavor, homeville, argo, ventisol, audisat, kolke, mtek, perpetua, fogatti, abba, realce, movelmax, chiq:CHiQ, newmaq, new maq, nugar, star, turbo air, britana:Britania`;
const PEQUENOS = `nespresso, de longhi:De'Longhi, krups, nutribullet, magefesa, sunbeam, imaco, taurus, wap:WAP, lenoxx, agratto, dellar, cuori, coffeemax, breville, gaggia,
 saeco, rowenta, tefal, proctor, bella, princess, ultracomb, yelmo, winco, suono, liliana, kanji, gadnic, duraband, braun, russell hobbs, amoi, bialetti, flama, vitamix,
 cosori, tristar, orbegozo, jata, solac, prosper, sokany, sonifer, raf:RAF, silvercrest, dsp:DSP, haeger, lacor, rebel, prizm, satellite, xtreme, punktal, blanik, argo, emtop,
 yato, deerma, fanttik, mova, tineco, wasko, interbras, homeville, willpex, sthor, singer, gladiator, intex, jisulife, stihl, airboss, karcher, roborock, ecovacs, dreame,
 ezviz, lusqtoff, einhell, stanley, gamma, kojima, dyson, venti, spirit, wahl, shark, bissell, irobot:iRobot, dewalt:DeWalt, makita, ingco, truper, wadfow, hoover, loren,
 lorensid, solaster, martau, qualitas, steamax, melitta, outin, luxor, krab, lexical, molimix, dlux, jadever, onida, atma, berlingerhaus, dannyhome, kuvings, walita, nardelli, kolke`;
const MARCAS = {
  televisores: `vizzion, goline, luo, aio:AIO, asm:ASM, bak:BAK, hye:HYE, insignia, interbras, joog, konka, magnavox, onn:ONN, quick, tensei, ecogreen`,
  aires: `joog, emtop, jadever, air boss:Airboss, luxor, vestax, kdk:KDK, vankool, hoffman, comfort zone`,
  heladeras: `hoffman, ecosilkon, hoss`, congeladores: `frare, ecosilkon, atosa, lynch`, cocinas: `comfort zone, lynch, venezza, gastrobras, fagor`, pequenos: `quick, comfort zone, gastrobras, ceraflame, rainbow, kaufmann`,
  celulares: `iphone:Apple (iPhone), apple:Apple (iPhone), samsung, xiaomi, redmi:Xiaomi, poco:Xiaomi, motorola, moto:Motorola, honor, realme, infinix, tecno, oukitel, hotwav, zte:ZTE, nokia, huawei, oppo,
   vivo, tcl:TCL, blu:BLU, ulefone, doogee, umidigi, cubot, itel, google, blackview, fossibot, unnecto, oneplus, nothing, tokyo, consumer, jam, aiwa, philips, lg:LG, sony, alcatel, cat:CAT, rugking, env:ENV, mox:MOX, opppo:Oppo, ipro, kolke, smartfy, logic, upo:UPO`,
  motos: `kenton, yamaha, honda, suzuki, leopard, star, taiga, motomel, kawasaki, bajaj, tvs:TVS, zanella, mondial, keller, buler, kymco, royal enfield, benelli, cfmoto:CFMOTO, hero, vince, voge, morbidelli, smartfy, biemme, maruti, qjmotor, milano, ktm:KTM, bmw:BMW, winner`,
  sommiers: `koala, suenolar:Sueñolar, parana:Paraná, inducol, simmons, king koil, piero, gani, nogal, probel, ortobom, castor, cannon, dormilona, dreams, superspuma, super spuma:Superspuma, neoflex, impacto, go home, dormilar, beder,
   sleepking, prince, nobile, trebol, inmapol, serrat, fabricante prestigio:Prestigio, gazin, theramart, foshan, ecoflex, belspring`,
  muebles: `guararapes, henn, politorno, bechara, kappesberg, madesa, artely, movelmax, movel max:Movelmax, movel:Movelmax, nobile, colibri, tecnomobili, poliman, notavel:Notável, lukaliam, mobilarte, deymar, level, consumer, moval, unanime:Unánime, abba, coufa, cbc:CBC, artany,
   rudnick, imcal, macox, parana:Paraná, koala, superspuma, panther, tulip, fellicci, coimbra, farpar, andira, hb:HB, rivatti, ditalia, dorita, tokyo, suenolar:Sueñolar, xtreme, briz, peternella, empoli, cimol, tramontina, patrimar, madecor`,
  audio: `jbl:JBL, bose, edifier, soundcore, anker:Soundcore, skullcandy, beats, sennheiser, hyperx:HyperX, logitech, redragon, havit, lenovo, marshall, harman kardon, klipsch, klip, pioneer, kolke, noga, xtech, sonos, cafini, kingston, dyson, shokz,
   qcy:QCY, oraimo, airpods:Apple, apple, amazon, echo:Amazon, annecy, tronsmart, fuxi, atr:ATR, ecopower, honor, realme, motorola, huawei, poco:Xiaomi, oneplus, nothing, baseus, hoco, moxom, mb:MB, tys:TYS, britania, satellite, kodak, moonki, igloo, joog, fonestar, argom, devia, kooltunes, tribit, hifuture, nakamichi, boogielink, kef:KEF, soundpeats`,
};
// Palabras de la lista común que en ese rubro no son la marca.
const NO_ES = { televisores: ["google", "mi"], muebles: [], aires: ["delta"], cocinas: ["win"], pequenos: ["continental", "mi", "google"], audio: ["google", "mi"] };
const PROPIAS = new Set(["celulares", "motos", "sommiers", "muebles"]); // no suman la lista común

const armadas = {};
function buscadorMarca(cat) {
  if (armadas[cat]) return armadas[cat];
  const textos = [MARCAS[cat] || "", cat === "pequenos" || cat === "cocinas" ? PEQUENOS : "", PROPIAS.has(cat) ? "" : COMUNES].join(",");
  const m = new Map(), no = NO_ES[cat] || [];
  for (const x of textos.split(",").map((s) => s.trim()).filter(Boolean)) {
    const [k, v] = x.split(":");
    if (!m.has(k) && !no.includes(k)) m.set(k, v || k.replace(/(^| )[a-z]/g, (c) => c.toUpperCase()));
  }
  // La más larga primero: "general electric" antes que "general".
  const claves = [...m.keys()].sort((a, b) => b.length - a.length);
  const re = new RegExp(`(?:^|[^a-z0-9])(${claves.map((k) => k.replace(/ /g, "[ +&'-]*")).join("|")})(?![a-z0-9])`);
  const porClave = new Map([...m].map(([k, v]) => [k.replace(/ /g, ""), v]));
  return (armadas[cat] = (nombre) => { const r = re.exec(llano(nombre).replace(/\bftx(?=\d)/, "ftx ")); return r ? porClave.get(r[1].replace(/[ +&'-]/g, "")) : ""; });
}

const TIPOS = {
  cocinas: { "Cocina": /\bcocinas?\b/, "Anafe": /\b(anafes?|placa|cooktop|hornallas? electrica)/, "Horno": /\bhornos?\b/, "Microondas": /\bmicroondas?\b/, "Campana": /\b(campanas?|extractor|purificador|depurador)/, "Lavavajillas": /\blavavajillas?\b/ },
  aires: { "Aire acondicionado": /\b(aires?|acondicionador|split)\b/, "Ventilador de torre": /\bventilador.*\btorre\b/, "Ventilador de pie": /\bventilador.*\bpie\b/, "Ventilador de pared": /\bventilador.*\bpared\b/, "Ventilador de techo": /\bventilador.*\btecho\b/, "Ventilador de mesa": /\bventilador.*\bmesa\b/, "Ventilador portátil": /\bventilador(?!.*axial).*\b(portatil|de mano|handheld|recarg|inalambric|bateria)/, "Otro ventilador": /\bventilador/, "Climatizador": /\b(climatizador|enfriador de aire|enfriador climatizador)/, "Calefactor": /\b(calefactor|estufa|caloventor|calentador)/ },
  sommiers: { "Sommier": /\bsommiers?\b/, "Colchón": /\bcolchon/, "Base": /\bbase\b/ },
  audio: { "Parlante": /\b(parlantes?|speakers?|altavo[a-z]+|torre|partybox|boombox|xboom)\b/, "Auricular": /\b(auricular(es)?|audifonos?|headsets?|headphones?|earbuds|buds|airpods)\b/, "Barra de sonido": /\b(barra|soundbar)\b/, "Minicomponente": /\b(mini ?componentes?|micro ?sistema|equipo)\b/, "Home theater": /\bhome theat/ },
  muebles: { "Silla": /\bsillas?\b/, "Mesa": /\b(mesas?|mesitas?)\b/, "Juego de comedor": /\bcomedor\b/, "Ropero": /\b(roperos?|placares?|placards?|guardarropas?)\b/, "Sofá": /\b(sofas?|sillon(es)?|living|esquinero)\b/, "Poltrona y puff": /\b(poltronas?|puff?s?|butacas?)\b/, "Escritorio": /\bescritorios?\b/, "Rack y panel de TV": /\b(racks?|panel(es)?|bancada|home)\b/, "Cama y cabecera": /\b(camas?|cabeceras?|cunas?|cuchetas?)\b/, "Cómoda y tocador": /\b(comodas?|tocador(es)?|cajonera)\b/, "Estante y biblioteca": /\b(estantes?|estanterias?|bibliotecas?)\b/, "Aparador y cristalera": /\b(aparador(es)?|cristaleras?|buffet)\b/, "Armario y zapatero": /\b(armarios?|zapateros?|multiusos?)\b/, "Mueble de cocina": /\b(cocina|alacena|paneleiro)\b/ },
  pequenos: { "Freidora": /\b(freidoras?|air ?fryer)/, "Licuadora": /\blicuadoras?/, "Cafetera": /\bcafeteras?/, "Aspiradora": /\baspiradoras?/, "Batidora": /\bbatidoras?/, "Plancha": /\bplanchas?/, "Sandwichera": /\bsandwicheras?/, "Hervidora": /\b(hervidoras?|hervidor|pava)\b/, "Mixer": /\b(mixers?|minipimer)\b/, "Tostadora": /\b(tostadoras?|tostador)\b/, "Procesadora": /\b(multi)?procesador/, "Vaporizador de ropa": /\bvaporizador/, "Exprimidor y juguera": /\b(exprimidor|juguera|extractor de jugo)/, "Waflera": /\bwaf/, "Panificadora": /\bpanificadora/, "Arrocera y olla": /\b(arrocera|olla)/, "Robot de cocina": /\brobot\b/, "Amasadora": /\bamasadora/, "Molinillo": /\b(molinillo|moledor)/, "Parrilla y grill": /\b(parrilla|grill)/, "Hidrolavadora": /\bhidrolavadora/ },
};
// El tipo que aparece antes en el nombre: "Panel ... para TV", "Microondas con grill".
// En estas, el tipo lo dicen los títulos de las tiendas (el nombre no siempre): gana el primero de la lista que aparezca en alguno.
const LADO = /\bside\b|\bs\.?b\.?s\b|french|multi ?door|cross ?door|\b[34] ?(puertas|p)\b/;
const TIPOS_TITULO = {
  heladeras: [["Bebedero", /^bebedero/], ["Vinera", /\b(vineras?|cavas?|enfriador de vinos?|para vinos?)\b/], ["Exhibidora", /vitrina|exhibidor|visi ?cooler|expositor/], ["Frigobar", /frigobar|mini ?bar/], ["Side by side y 3 o 4 puertas", LADO], ["Heladera", /heladera|refrigerador|\bhladerda\b/]],
  congeladores: [["Exhibidora", /vitrina|exhibidor|visi ?cooler|expositor|helados|\bisla\b/], ["Horizontal", /\bhoriz|cofre|\b[12] ?(t|tapas?)\b/], ["Vertical", /\bvert(ical)?\b/]],
  lavarropas: [["Lavavajillas", /lavavajillas/], ["Lavasecarropas", /lava ?-?(y ?)?-?seca|lavasec|lava ?\/ ?seca|tipo torre/], ["Secarropas y centrifugadora", /^(secarropa|secadora|centrifugadora)/], ["Semiautomático", /\bsemi|doble tanque|dos tanques|2 ?tanques|tanquin|super ?tank|poptank/], ["Carga frontal", /frontal|\bc ?\/ ?f\b|front load/], ["Carga superior", /superior|\b(c ?\/? ?|carga )sup\b|\bc ?\/ ?s\b/]],
  motos: [["Motocarga", /motocarga|triciclo|transporter/], ["Cuatriciclo", /cua[dt]?[rt]?i?ciclon?|\batv\b|\butv\b/], ["Eléctrica", /electric/], ["Scooter", /scooter/], ["Trail", /trail|enduro|\bcross\b/], ["Moto", /\bmoto(cicleta)?\b/]],
};
function tipoDe(p) {
  const l = TIPOS_TITULO[p.categoria], t = TIPOS[p.categoria], titulos = (p.titulos || []).map(llano);
  if (l) return (l.find(([, re]) => titulos.some((n) => re.test(n))) || [""])[0];
  const enEste = (n) => {
    let mejor = "", donde = Infinity;
    for (const k in t || {}) { const m = t[k].exec(n); if (m && m.index < donde) { mejor = k; donde = m.index; } }
    return mejor;
  };
  const de = enEste(llano(p.nombre));
  return de === "Otro ventilador" ? titulos.map(enEste).find((k) => /^Ventilador/.test(k)) || de : de;
}
// A estos no se les pide la medida de los demás (una vinera se cuenta en botellas; una torre no tiene diámetro): no son un dato que falte.
const NO_SE_MIDE = new Set(["Vinera", "Ventilador de torre", "Ventilador portátil"]);
const sinMedida = (p) => !ficha(p).medida && !NO_SE_MIDE.has(ficha(p).tipo);

// ---- tamaño ----
const MEDIDAS = {
  pulg: [/(\d{2,3})(?:[.,]\d)?\s*(?:"|”|″|''|pulg)/, 5, 120], gb: [/(\d{1,4})\s*gb\b(?!.*\d\s*gb\b)/, 8, 2048], l: [/(?:^|[^\d.,]|[^\d][.,])(0[.,]\d{1,3}|\d{1,4}(?:[.,]\d{1,2})?)\s*(?:l|lt|lts|ltrs?|litros?)\b/, 0.1, 1500],
  kg: [/(\d{1,2}(?:[.,]\d)?)(?:\s*\/\s*\d{1,2}(?:[.,]\d)?)?\s*(?:kgs?|kilos?)\b/, 1, 40], btu: [/(\d{1,2}[.]?\d{3})\s*btu/, 5000, 90000], cc: [/(\d{2,4})\s*cc\b/, 49, 2000],
  plaza: [/\b(\d{2,3})\s*x\s*(\d{3})\b/, 60, 220], hor: [/(\d)\s*(?:hornallas?|bocas?|quemadores)\b/, 1, 8], cm: [/(\d{2,3})\s*cm\b/, 30, 150], cub: [/(\d{1,2})\s*cubiertos\b/, 4, 18],
};
const UNIDADES = { televisores: ["pulg"], celulares: ["gb"], heladeras: ["l"], congeladores: ["l"], lavarropas: ["kg"], aires: ["btu", "pulg", "l"], motos: ["cc"], sommiers: ["plaza"], cocinas: ["hor", "cm", "cub", "l"], pequenos: ["l"] };
const MIXTAS = new Set(["cocinas", "pequenos", "aires"]); // BTU y pulgadas, o litros de una licuadora y de una freidora no se comparan: primero el tipo
const ROTULO = { pulg: "Pulgadas", gb: "Memoria", l: "Litros", kg: "Kilos", btu: "BTU", cc: "Cilindrada", plaza: "Medida", hor: "Hornallas", cm: "Ancho", cub: "Cubiertos" };
// Donde hay demasiados valores distintos van por tramos: el número es el tope de cada uno.
const TRAMOS = { heladeras: [150, 250, 350, 450, 550], congeladores: [150, 250, 350, 450], aires: [10, 40, 80], lavarropas: [7, 10, 13, 16], cocinas: [25, 45, 60], pequenos: [1, 2, 4, 6, 9], motos: [110, 125, 150, 200, 300] };
const coma = (n) => String(n).replace(".", ",");
// Sin "(?<!": los iPhone con iOS anterior a 16.4 no lo entienden y se quedarían sin filtros.
// Como lo escriben algunas tiendas: "14KG12PROG", "12.0000 BTU", "4 Hr.", "100x190x15". Solo para los títulos de las tiendas,
// y solo si ninguna lo dice bien. Devuelven el número (o [ancho, largo]), o nada.
const num = (re, n) => { const m = re.exec(n); return m ? +m[1].replace(",", ".") : null; };
const SUELTO = /(?:^|[^\w/.,-])(\d{2,3})(?![\w/"”-]|[.,]\d|\s*(?:v|hz|w|watts?|cm|p|pt|ptas?|puertas?|aspas?|vel\w*|botellas|en|x)\b)/g;
const suelto = (n, min, max) => [...n.matchAll(SUELTO)].map((m) => +m[1]).find((v) => v >= min && v <= max);
// El ventilador se mide por su diámetro. Las tiendas lo dan en pulgadas o en centímetros (40 cm es 16"), y Mondial lo pone en
// el nombre en centímetros ("Super Power 40"). De una torre, el número es la altura: no sirve.
const SIN_DIAMETRO = /torre|\bmano\b|sin aspas|altura|\bmm\b/;
function paleta(n) {
  if (SIN_DIAMETRO.test(n)) return null;
  const cm = num(/(?:^|[^\d.,])(\d{2,3}) ?cms?\b/, n) || (/mondial|black|white|mesa|columna/.test(n) ? num(/(?:super power|turbo) (30|40|50)\b/, n) : null);
  if (cm) return Math.round(cm / 5.08) * 2;
  const chico = num(/(?:^|[^\d.,])([5-9]) ?["”″]/, n);
  if (chico) return chico;
  for (const m of n.matchAll(/(?:^|[\s(]|(\w*[a-z]{3})\.?)(1[2468]|2[0246]|3[026]|42|48|5[26]|60)p?(?=$|[\s\\'¨"”″»-])(?! ?(?:w|v|hz|watts?|aspas?|cm|vel\w*)\b)/g)) {
    const v = +m[2], techo = /techo/.test(n);
    if (!/fan$/.test(m[1] || "") && (techo ? v >= 30 : v <= 36)) return v;
  }
  return null;
}
const A_MANO = {
  l: (n, p) => num(/(\d{2,4})\s*(?:ltss|its|litr)\b/, n) || (p.categoria === "heladeras" || p.categoria === "congeladores" ? suelto(n, 90, 700) : null), // "Midea Mod. 300", "Tokyo 280"
  kg: (n) => num(/(?:^|[^\w.,-])(\d{1,2}(?:[.,]\d)?)(?:\s*\/\s*\d{1,2})?\s*(?:kilogramos|kgs?|kl|gk|k)(?![a-z])/, n),
  gb: (n) => { const v = [...n.matchAll(/(\d{2,4})\s*(?:gb?|gigabytes|rom)(?![a-z])|\b(\d)\s*tb?\b|(\d{3})\/\d{1,2}\s*gb?\b/g)].map((m) => +(m[1] || m[3] || m[2] * 1024)); return [32, 64, 128, 256, 512, 1024, 2048].filter((x) => v.includes(x)).pop(); },
  btu: (n) => num(/(?:^|[^\w.,-])(\d{1,2})(?:[.,]?0{3,4})?\s*(?:btu?s?|k)\b/, n) * 1000,
  pulg: (n, p) => (p.categoria === "aires" && /ventilador/.test(n) ? paleta(n) : null),
  hor: (n, p) => (/^(Cocina|Anafe)$/.test(tipoDe(p)) ? num(/(?:^|[^a-z\d/-]|[^a-z\d][/-])0?([1-8])\s*(?:hs?|hrs?|q|bc|zonas)\b/, n) : null),
  plaza: (n) => {
    const m = /(?:^|[^\d.,])(\d{2,3}|\d[.,]\d{2})\s*x\s*(\d{2,3}|\d[.,]\d{2})(?!\d)/.exec(n);
    const [a, b] = m ? [m[1], m[2]].map((x) => (/[.,]/.test(x) ? Math.round(+x.replace(",", ".") * 100) : +x)).sort((x, y) => x - y) : [];
    return a >= 60 && b >= 180 && b <= 220 ? [a, b] : null;
  },
};
// (La memoria va siempre por acá: en un título la RAM también dice GB.)
// Lo que más se repite; "" si hay empate entre valores distintos: las tiendas no se ponen de acuerdo.
function masDicho(l, clave = String) {
  const n = new Map();
  for (const x of l) n.set(clave(x), { x, n: ((n.get(clave(x)) || {}).n || 0) + 1 });
  const [a, b] = [...n.values()].sort((p, q) => q.n - p.n);
  return a && !(b && b.n === a.n) ? a.x : "";
}
function leer(n, u) {
  const [re, min, max] = MEDIDAS[u], m = re.exec(n);
  if (!m) return null;
  const v = u === "btu" ? +m[1].replace(".", "") : +m[1].replace(",", ".");
  return v >= min && v <= max ? (u === "plaza" ? [v, +m[2]] : v) : null;
}
// Los códigos de modelo de un producto: "GN1603140XBN", "H-340FSW" como H340FSW. Nunca "12000BTU" ni "220V".
const MODELOS = new WeakMap();
function modelos(p) {
  let c = MODELOS.get(p);
  if (!c) {
    const w = [p.nombre, ...(p.titulos || [])].flatMap((t) => t.toUpperCase().replace(/\bMD-(?=[A-Z])/g, " ").replace(/([A-Z0-9])-(?=[A-Z0-9])/g, "$1").split(/[^A-Z0-9]+/));
    MODELOS.set(p, c = new Set(w.filter((x) => x.length >= 3 && /\d/.test(x) && /[A-Z]/.test(x) && !/^\d+([A-Z]+|X\d+.*)$/.test(x))));
  }
  return c;
}
// Litros que ningún título dice y sí la ficha de la tienda (leídas el 1/1/2027; la fuente de cada uno, en la carpeta del
// proyecto). Netos cuando la ficha los separa. El número del modelo engaña: la Fama H-300 es de 212 litros.
const DE_LA_FICHA = {
  heladeras: { "Fama H300": 212, "Fama H340FSW": 243, "Fama H440FSI": 368, "Fama H450": 350, "Fama H90": 84, "Electrolux ERS44F6Y5AI": 440, "Electrolux IW45S": 409, "Electrolux IW43S": 389, "Goodweather GW450": 450,
    "Beko RDSA280K40WN": 280, "Beko RDSA310K40WN": 306, "Beko GN163243XBN": 576, "Beko GNO46622XPN": 466, "Samsung 407LC": 407, "Samsung BYSIDERS58T5561B1": 585, "Whirlpool WRM57BK": 500, "Tokyo HD273": 340 },
  congeladores: { "Haustec HACONGV262SCI": 262, "Beko B3RFNE314XB": 286, "Midas MDFV220": 204, "Consumer CRM250": 250 },
};
// Ventiladores, aires y climatizadores cuyo título no dice la medida: la dice la ficha de la tienda, del importador o del fabricante
// (leídas el 1/1/2027). Van por título, porque muchos no tienen modelo.
const DE_LA_FICHA_TITULO = {
  "pulg 16": ["ventilador fama de mesa rt-40b", "ventilador arno fan xtrem 7 edave3780b9 150w 7 aspas 3 velocidades 220v", "ventilador arno pie mod fan xtrem 7 3vel 220v 50hz 150w- ngo", "ventilador de pie arno mod fan xtreme 7 150 w 220v - negro", "ventilador arno turbo force 2 en 1 modo. ve332 /ve3200b2 a528", "ventilador turbo force 2 en 1.40 cm. arno", "ventilador de pie cadence turbo comodidad vtr869 126 w - negro", "ventilador de pie cadence turbo comodidad vtr870 126 w 220v - negro", "ventilador de pie 28 watts energysilence 1030 smartextreme cecotec", "ventilador de pie 50 watts energysilence 520 power black cecotec", "ventilador de pie ftx 3 vel brisa 60w 220v negro/metal fs40n", "ventilador de pie ftx brisa 60 w 3 velocidades 220 v - negro", "midas ventilador de pie 15aspas c/c", "ventilador de pie midas negro-fs150brm", "ventilador de pie mallory 3v c/ control remoto-md-tstb94400992", "ventilador mallory de pie eolo pr-gf", "ventilador de mesa oster ovtr481-220v", "ventilador oster power fresh 2 en 1", "vestax ventilador de pie naranja/rojo", "ventilador britania b40 super turbo"],
  "pulg 14": ["ventilador industrial de piso y pared caterpillar hv-14s", "ventilador industrial de pie caterpillar hvpd-14ac blk"],
  "pulg 13": ["ventilador de pie a bateria 22 watts energysilence 2600 sun cecotec"],
  "pulg 26": ["ventilador consumer humidificador ind. de pie", "ventilador industrial con humidificador consumer (6176)", "ventilador humidificador de pie ind mist fan consumer", "ventilador de pared consumer c/humidificador", "mega star ventilador de pie c/humidif.", "tokyo ventilador industrial de pie negro"],
  "pulg 12": ["ventilador de mesa ftx 3 velocidades aura 45w 220v neg/met tf15", "ventilador de mesa ftx aura 45 w 3 velocidades 220 v - negro", "ventilador de mesa ftx 3 vel aura 45w 220v negro", "james ventilador de mesa vmj12a"],
  "pulg 20": ["ventilador de piso ftx 3 velocidades rafaga 90w 220v negro/plast kyt50", "ventilador de piso ftx rafaga 90 w 3 velocidades 220 v", "goodweather ventilador de pie 3v ng", "ventilador de pie 60 w peabody", "tokyo ventilador de pie bravisimo 3v ng", "ventilador de pie tokyo bravisimo", "ventilador tokyo de pie fs50 bravisimo 3 vel", "ventilador de pie mondial negro-md-vtx50c-8p", "ventilador de pie speed negro-md-svp5apn", "ventilador de pie midea 20?? 3 vel"],
  "pulg 56": ["tokyo ventilador de techo m/p 5v", "tokyo ventilador de techo m/p 7vel", "ventilador de techo tokyo 5v motor pesado (4697) 80w", "ventilador de techo tokyo m.pesado 7v", "ventilador de techo wahson mp 7vel", "ventilador de techo wahson", "wahson ventilador de techo m/p"],
  "pulg 18": ["ventilador de piso ufesa toronto ff0450", "ventilador de pie vestax aleta metalica", "ventilador de pie – fan1816a", "ventilador mega fan18164", "ventilador industrial de pie caterpillar hvpd-18ac blk"],
  "pulg 52": ["ventilador de techo vcp vc42312 c/plafon"],
  "pulg 54": ["ventilador de techo speed aletas 5 velocidades motor pesado blanco"],
  "pulg 22": ["ventilador de pie mondial negro turbo pro-55"],
  "btu 18000": ["aire acondicionado inverter heiko hki-1822060 220v"],
  "l 5": ["climatizador britania bcl05", "britania climatizador de aire"],
  "l 40": ["climatizador de aire speed scp8500 sin compresor 8500m3/h"],
  "l 4": ["climatizador fresh air 4 en 1"],
  "l 0.5": ["climatizador de sobremesa 500 watts energysilence 500 deskch cecotec"],
  "pulg 30": ["ventilador c/ humificador svh40l3v30"],
  "pulg 24": ["ventilador loren sid tufao 60pie wind.2092 plastic."],
};
const POR_TITULO = new Map(Object.entries(DE_LA_FICHA_TITULO).flatMap(([k, l]) => l.map((t) => [t, k.split(" ")])));
function deLaFicha(p) {
  if (p.categoria === "aires") {
    const v = (p.titulos || []).map((t) => POR_TITULO.get(llano(t).trim())).find(Boolean);
    return v ? armar(p, v[0], +v[1], true) : null;
  }
  const t = DE_LA_FICHA[p.categoria];
  if (!t) return null;
  const marca = marcaDe(p), k = [...modelos(p), ...(/\b407LC\b/.test(p.nombre) ? ["407LC"] : [])].map((c) => `${marca} ${c}`).find((x) => t[x]);
  return k ? armar(p, "l", t[k], true) : null;
}
// Lo que no dice ninguna tienda de esta ficha puede decirlo otra ficha de la lista con el mismo código, marca y categoría.
// Ni celulares (un modelo viene en varias memorias) ni pequeños. Si las otras fichas no coinciden, no se completa.
const SIN_COMPLETAR = new Set(["celulares", "pequenos"]);
function completar(l) {
  const faltan = l.filter((p) => UNIDADES[p.categoria] && !SIN_COMPLETAR.has(p.categoria) && !ficha(p).medida && ficha(p).marca);
  if (!faltan.length) return;
  const clave = (p, c) => `${p.categoria} ${ficha(p).marca} ${c}`, largos = (p) => [...modelos(p)].filter((c) => c.length >= 5);
  const buscados = new Map(faltan.flatMap((p) => largos(p).map((c) => [clave(p, c), []])));
  for (const p of l) if (ficha(p).medida && ficha(p).marca) for (const c of largos(p)) { const x = buscados.get(clave(p, c)); if (x) x.push(ficha(p).medida); }
  for (const p of faltan) {
    const m = largos(p).flatMap((c) => buscados.get(clave(p, c)));
    if (m.length && m.every((x) => x.clave === m[0].clave)) ficha(p).medida = { ...m[0], exacta: m.every((x) => x.exacta === m[0].exacta) ? m[0].exacta : undefined };
  }
}
// Lo que dicen los títulos en una unidad: nada, un tamaño, o "" si se contradicen.
function enTitulos(p, t, u, como, seguro) {
  const [, min, max] = MEDIDAS[u], l = t.map((n) => como(n)).filter((v) => v && (u === "plaza" || (v >= min && v <= max))).map((v) => armar(p, u, v, seguro));
  if (!l.length) return null;
  const exacto = masDicho(l, (m) => m.exacta || m.clave);
  // Empate: si caen en el mismo tramo sirve igual, pero sin decir un número.
  return exacto || (new Set(l.map((m) => m.clave)).size === 1 ? { ...l[0], exacta: undefined } : "");
}
// En litros, kilos y memoria mandan las tiendas: nuestro nombre puede traer el número de una sola, los kilos del secado
// ("22/13 kg") o un pedazo del código ("SJE1.5L" quedó SJE15L). En el resto manda el nombre.
const MANDAN_LAS_TIENDAS = new Set(["l", "kg", "gb"]);
// Un climatizador se mide por los litros de su tanque; un aire, por BTU; un ventilador, por pulgadas.
const unidadesDe = (p) => (p.categoria !== "aires" ? UNIDADES[p.categoria] || [] : tipoDe(p) === "Climatizador" ? ["l"] : ["btu", "pulg"]);
function medidaDe(p) {
  const us = unidadesDe(p), nombre = llano(p.nombre), frio = p.categoria === "heladeras" || p.categoria === "congeladores";
  const t = (p.titulos || []).map(llano).map((n) => (frio ? n.replace(/(\d)\.(\d{3})(?=\s*l)/g, "$1$2") : n)); // "1.300L"
  if (p.categoria === "aires") { // "140 cm de altura con 40 cm de diámetro": nuestro nombre tomaba la altura
    const d = t.map((n) => num(/(\d{2}) ?cm de diametro/, n)).find(Boolean), f = deLaFicha(p);
    if (d || f) return f || armar(p, "pulg", Math.round(d / 5.08) * 2, true);
  }
  const claro = (u) => (u === "gb" ? null : enTitulos(p, t, u, (n) => leer(n, u), true)), flojo = (u) => (A_MANO[u] ? enTitulos(p, t, u, (n) => A_MANO[u](n, p), false) : null);
  for (const u of us) {
    const v = leer(nombre, u), dicen = MANDAN_LAS_TIENDAS.has(u) ? claro(u) || (u === "l" ? null : flojo(u)) : null;
    if (v) return dicen || armar(p, u, v, true);
  }
  const f = deLaFicha(p);
  if (f) return f;
  for (const como of [claro, flojo]) for (const u of us) { const m = como(u); if (m != null) return m || null; }
  return null;
}
// seguro: el número viene con su unidad. Si no, vale para el tramo, pero "300 litros" no se escribe.
function armar(p, u, v, seguro) {
  if (u === "plaza") return { u, clave: v.join("x"), orden: v[0] * 1000 + v[1], texto: v.join(" x ") };
  const cortes = u === "l" || u === "kg" || u === "cc" ? TRAMOS[p.categoria] : null, un = { l: " litros", kg: " kg", cc: " cc" }[u];
  if (cortes) {
    const exacta = seguro ? `${coma(v)}${un}` : undefined, k = cortes.findIndex((c) => v <= c);
    return k === 0 ? { u, exacta, clave: `a${cortes[0]}`, orden: 0, texto: `Hasta ${coma(cortes[0])}${un}` }
      : k < 0 ? { u, exacta, clave: "mas", orden: 99, texto: `Más de ${coma(cortes[cortes.length - 1])}${un}` }
      : { u, exacta, clave: `a${cortes[k]}`, orden: k, texto: `Más de ${coma(cortes[k - 1])} a ${coma(cortes[k])}${un}` };
  }
  const texto = { pulg: `${v}"`, gb: v >= 1024 ? `${v / 1024} TB` : `${v} GB`, btu: `${String(v).replace(/(\d)(\d{3})$/, "$1.$2")} BTU`, hor: `${v} hornalla${v > 1 ? "s" : ""}`, cm: `${v} cm`, cub: `${v} cubiertos` }[u];
  return { u, clave: String(v), orden: v, texto };
}
function marcaDe(p) {
  const b = buscadorMarca(p.categoria);
  return b(p.visible || p.nombre) || masDicho((p.titulos || []).map(b).filter(Boolean));
}

// ---- lo de cada producto, una sola vez ----
const FICHAS = new WeakMap();
export function ficha(p) {
  let f = FICHAS.get(p);
  if (!f) FICHAS.set(p, f = { marca: marcaDe(p), tipo: tipoDe(p), medida: medidaDe(p) });
  return f;
}
// Sin registro, la cuota de lo que está en una sola tienda y todos los contados son null.
export const cuota = (p, reg) => ((reg || !p.unica) && p.cuotaGancho ? p.cuotaGancho.monto : null);
export const contado = (p, reg) => (reg && p.conStock && p.desde ? p.desde : null);
// Lo elegido que vale: un enlace compartido puede traer el contado, y sin registro no se aplica.
export const limpio = (e, reg) => {
  const s = { ...e };
  if (!/^[ck]\d+$/.test(s.precio || "") || (!reg && s.precio[0] === "k")) delete s.precio;
  if (!(s.orden in ORDENES) || (!reg && s.orden === "contado")) delete s.orden;
  return s;
};
// Qué precio va en cada tarjeta: "contado", "cuota" o "" (lo de siempre).
export const muestra = (e) => (e.orden === "contado" ? "contado" : e.orden === "barato" || e.orden === "caro" ? "cuota" : { k: "contado", c: "cuota" }[(e.precio || "")[0]] || "");
export const CANDADO = "candado";

export const ORDENES = { "": "En más tiendas", diferencia: "Mayor diferencia", barato: "Menor cuota", caro: "Mayor cuota", contado: "Menor contado" };
const TOPES = { c: [50000, 100000, 150000, 200000, 300000, 500000, 1000000], k: [250000, 500000, 1000000, 2000000, 3000000, 5000000, 10000000] };
const DE = { c: cuota, k: contado };
const NINGUNO = "sin";
export const CLAVES = ["tipo", "marca", "tam", "precio", "varias", "orden"];

const PASA = {
  tipo: (p, v) => (v === NINGUNO ? !ficha(p).tipo : llano(ficha(p).tipo) === v),
  marca: (p, v) => (v === NINGUNO ? !ficha(p).marca : llano(ficha(p).marca) === v),
  tam: (p, v, u) => { const m = ficha(p).medida, hay = m && m.u === u; return v === NINGUNO ? sinMedida(p) : !!hay && m.clave === v; },
  precio: (p, v, u, reg) => { const x = DE[v[0]](p, reg); return x != null && x <= +v.slice(1); },
  varias: (p) => !p.unica && p.nConStock >= 2,
};
// La unidad del tamaño: la que más se repite en la lista, si la tiene al menos la mitad.
function unidad(l, e) {
  if (!l.length || l.some((p) => p.categoria !== l[0].categoria) || (MIXTAS.has(l[0].categoria) && !e.tipo)) return "";
  const n = {};
  for (const p of l) { const m = ficha(p).medida; if (m) n[m.u] = (n[m.u] || 0) + 1; }
  const u = Object.keys(n).sort((a, b) => n[b] - n[a])[0];
  return u && n[u] * 2 >= l.length ? u : "";
}

// l: los productos de la categoría o de la búsqueda, ya en el orden de siempre. e: lo elegido ({marca: "samsung", ...}).
// Devuelve la lista filtrada y ordenada, y las opciones de cada filtro con cuántos quedarían.
export function aplicar(l, e, reg = false) {
  e = limpio(e, reg);
  completar(l);
  const mono = l.every((p) => p.categoria === l[0].categoria); // una búsqueda puede mezclar: ahí no hay tipo ni tamaño
  const u = unidad(e.tipo && mono ? l.filter((p) => PASA.tipo(p, e.tipo)) : l, e);
  const activos = ["tipo", "marca", "tam", "precio", "varias"].filter((k) => e[k] && (k !== "tam" || u) && (k !== "tipo" || mono));
  const con = (menos) => l.filter((p) => activos.every((k) => k === menos || PASA[k](p, e[k], u, reg)));
  const contar = (campo, dato, sinDato) => {
    const m = new Map();
    let sin = 0;
    for (const p of con(campo)) {
      const d = dato(p);
      if (!d) { if (campo !== "tam" || sinMedida(p)) sin++; continue; }
      const x = m.get(d.clave);
      if (x) x.n++; else m.set(d.clave, { ...d, n: 1 });
    }
    // Lo elegido que quedó en cero se sigue mostrando, con su nombre.
    if (e[campo] && e[campo] !== NINGUNO && !m.has(e[campo])) { const p = l.find((x) => PASA[campo](x, e[campo], u)); if (p) m.set(e[campo], { ...dato(p), n: 0 }); }
    const o = [...m.values()];
    if (sin && o.length) o.push({ clave: NINGUNO, texto: sinDato, n: sin, orden: Infinity });
    return o;
  };
  const porTexto = (t) => (t ? { clave: llano(t), texto: t } : null);
  const opciones = {
    tipo: !mono ? [] : contar("tipo", (p) => porTexto(ficha(p).tipo), TIPOS_TITULO[l[0].categoria] ? "Sin aclarar" : "Otros").sort((a, b) => (a.clave === NINGUNO) - (b.clave === NINGUNO) || b.n - a.n),
    marca: contar("marca", (p) => porTexto(ficha(p).marca), "Otra o sin marca").sort((a, b) => (a.clave === NINGUNO) - (b.clave === NINGUNO) || a.texto.localeCompare(b.texto, "es")),
    tam: u ? contar("tam", (p) => { const m = ficha(p).medida; return m && m.u === u ? m : null; }, "Sin dato claro").sort((a, b) => a.orden - b.orden) : [],
    precio: [],
  };
  const gs = (t) => `Gs. ${String(t).replace(/\B(?=(\d{3})+$)/g, ".")}`, sinPrecio = con("precio");
  for (const tipo of ["c", "k"]) {
    const montos = sinPrecio.map((p) => DE[tipo](p, reg)).filter((x) => x != null), suyo = (e.precio || "")[0] === tipo ? +e.precio.slice(1) : 0;
    let antes = 0;
    for (const t of [...new Set([...TOPES[tipo], ...(suyo ? [suyo] : [])])].sort((a, b) => a - b)) {
      const n = montos.filter((m) => m <= t).length;
      if (n > antes || t === suyo) opciones.precio.push({ clave: tipo + t, texto: gs(t), n });
      antes = n;
    }
  }
  const salida = con(""), lugar = new Map(salida.map((p, i) => [p, i]));
  // Una diferencia de 60% o más suele ser un precio mal leído (igual que mejoresOfertas en datos.js): no va arriba.
  const valor = { diferencia: (p) => (!p.unica && p.nConStock >= 2 && p.ahorro > 0 && !(p.ahorroPct >= 0.6) ? -p.ahorro : null), barato: (p) => cuota(p, reg), caro: (p) => (cuota(p, reg) == null ? null : -cuota(p, reg)), contado: (p) => contado(p, reg) }[e.orden];
  let alFinal = 0;
  if (valor) {
    alFinal = salida.filter((p) => valor(p) == null).length;
    salida.sort((a, b) => { const x = valor(a), y = valor(b); return (x == null) - (y == null) || (x == null ? 0 : x - y) || lugar.get(a) - lugar.get(b); });
  }
  return { lista: salida, opciones, unidad: u, varias: con("varias").filter((p) => PASA.varias(p)).length, activos, alFinal };
}

// ---- la barra ----
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// Listas propias y no las del teléfono: la del iPhone queda abierta después de elegir (Stefan, 1/1/2027).
// Cada una es un botón; la lista se arma al abrirla (abrir) y se cierra sola al tocar una opción.
const LISTAS = {};
function lista(k, rotulo, grupos, v, siempre) {
  const ops = grupos.flatMap((g) => g.ops);
  if (!siempre && ops.filter((o) => o.clave).length < 2 && !v) return "";
  const suya = ops.find((o) => o.clave === (v || "")) || (v ? { clave: v, texto: v } : ops[0]);
  LISTAS[k] = { rotulo, grupos, v: suya.clave };
  return `<div class="f f-${k}${v ? " si" : ""}"><button type="button" class="elegir" data-lista="${k}" aria-haspopup="listbox" aria-expanded="false"><small>${rotulo}</small><span>${esc(suya.texto)}</span></button></div>`;
}
const todas = (texto) => ({ ops: [{ clave: "", texto }] });
export function barra(r, e, reg = false) {
  e = limpio(e, reg);
  for (const k in LISTAS) delete LISTAS[k];
  const o = r.opciones, hay = CLAVES.some((k) => e[k]), candado = (texto) => ({ clave: CANDADO, texto: `🔒 ${texto}` });
  const de = (t) => o.precio.filter((x) => x.clave[0] === t);
  const conMarcas = () => { // muchas marcas: las seis con más productos arriba
    if (o.marca.length <= 12) return [{ ops: o.marca }];
    const top = o.marca.filter((x) => x.clave !== NINGUNO).sort((a, b) => b.n - a.n).slice(0, 6);
    return [{ titulo: "Con más productos", ops: top }, { titulo: "Todas las demás", ops: o.marca.filter((x) => !top.includes(x)) }];
  };
  const precios = [{ titulo: "Cuota por mes, hasta", ops: de("c") }, reg ? { titulo: "Al contado, hasta", ops: de("k") } : { titulo: "Al contado", ops: [candado("Gratis, con tu registro")] }].filter((g) => g.ops.length);
  const ordenes = Object.entries(ORDENES).map(([clave, texto]) => (clave === "contado" && !reg ? candado(texto) : { clave, texto }));
  return lista("tipo", "Tipo", [todas("Todos"), { ops: o.tipo }], e.tipo) + lista("marca", "Marca", [todas("Todas"), ...conMarcas()], e.marca)
    + lista("tam", ROTULO[r.unidad], [todas(/^(pulg|gb|cc|plaza|hor)$/.test(r.unidad) ? "Todas" : "Todos"), { ops: o.tam }], r.unidad && e.tam)
    + lista("precio", { c: "Cuota, hasta", k: "Contado, hasta" }[(e.precio || "")[0]] || "Precio", [todas("Cualquiera"), ...precios], e.precio, precios.length)
    + lista("orden", "Ordenar por", [{ ops: ordenes }], e.orden, true)
    + `<div class="abajo">${r.varias || e.varias ? `<button type="button" data-varias aria-pressed="${!!e.varias}">En 2 o más tiendas con stock (${r.varias})</button>` : ""}${hay ? '<button type="button" class="borrar" data-borrar>Borrar filtros</button>' : ""}</div>`;
}
// Lo que va dentro de una lista abierta.
export function opcionesDe(k) {
  const { rotulo, grupos, v } = LISTAS[k];
  const una = (o) => `<button type="button" role="option" data-v="${esc(o.clave)}" aria-selected="${o.clave === v}"><span>${esc(o.texto)}</span>${o.n != null ? `<i>${o.n}</i>` : ""}</button>`;
  return `<div class="hoja-f"><p>${rotulo}<button type="button" data-cerrar aria-label="Cerrar">✕</button></p><div role="listbox" aria-label="${rotulo}">${grupos.map((g) => `<div role="group"${g.titulo ? ` aria-label="${g.titulo}"><b>${g.titulo}</b>` : ">"}${g.ops.map(una).join("")}</div>`).join("")}</div></div>`;
}

// ---- abrir y cerrar ----
let abierta = null; // { boton, panel, alCerrar }
export const hayAbierta = () => !!abierta;
export function cerrar(foco) {
  if (!abierta) return;
  const { boton, panel, alCerrar } = abierta;
  abierta = null;
  panel.remove(); boton.setAttribute("aria-expanded", "false"); document.documentElement.classList.remove("eligiendo");
  if (foco) boton.focus({ preventScroll: true });
  if (alCerrar) alCerrar();
}
// elegido(k, v) se llama ya con la lista cerrada; alCerrar, si se cerró sin elegir.
export function abrir(boton, elegido, alCerrar) {
  const mismo = abierta && abierta.boton === boton;
  cerrar();
  if (mismo) return;
  const k = boton.dataset.lista, panel = document.createElement("div");
  panel.className = "telon"; panel.innerHTML = opcionesDe(k);
  boton.after(panel); boton.setAttribute("aria-expanded", "true"); document.documentElement.classList.add("eligiendo");
  abierta = { boton, panel, alCerrar };
  panel.addEventListener("click", (e) => {
    e.stopPropagation();
    const o = e.target.closest("[data-v]");
    if (o) { abierta.alCerrar = null; cerrar(true); elegido(k, o.dataset.v); } else if (e.target === panel || e.target.closest("[data-cerrar]")) cerrar(true);
  });
  panel.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.stopPropagation(); return cerrar(true); }
    const ops = [...panel.querySelectorAll("[data-v]")], i = ops.indexOf(document.activeElement);
    const a = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: ops.length - 1 }[e.key];
    if (a != null) { e.preventDefault(); (ops[a] || ops[i] || ops[0]).focus(); }
  });
  const suya = panel.querySelector("[aria-selected=true]") || panel.querySelector("[data-v]");
  if (suya) { const l = panel.querySelector("[role=listbox]"); l.scrollTop = suya.offsetTop - l.offsetTop - l.clientHeight / 2; suya.focus({ preventScroll: true }); }
}
if (typeof document !== "undefined") document.addEventListener("click", (e) => { if (abierta && !abierta.panel.parentElement.contains(e.target)) cerrar(); });
