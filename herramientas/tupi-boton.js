// Botón "Guardar precios Tupi" (marcador del navegador). Lee SOLO los productos que ya se ven en la página
// de categoría de tupi.com.py que el responsable tiene abierta, y los copia para pegarlos en la planilla de Google.
// No pide páginas por su cuenta ni toca nada del sitio.
(function () {
  var CATS = { 443: "celulares", 461: "televisores", 209: "heladeras", 206: "congeladores", 36: "cocinas", 183: "cocinas", 184: "cocinas", 202: "cocinas", 194: "cocinas", 39: "pequenos", 182: "aires", 186: "pequenos", 190: "pequenos", 191: "lavarropas", 192: "lavarropas",
               193: "lavarropas", 434: "motos", 393: "sommiers", 9: "muebles", 464: "muebles", 178: "aires",
               439: "audio", 440: "audio", 441: "audio", 459: "audio" };
  // Sirve en cualquier página de Tupi con productos (categorías, búsquedas, filtros). Si la categoría es una de las
  // de Chetek se anota; si no, queda vacía y el recolector la deduce del nombre del producto (y descarta lo que no sirve).
  if (!/tupi\.com\.py/.test(location.hostname)) {
    alert("Chetek: este botón funciona en la página de Tupi (tupi.com.py). Abrí Tupi y volvé a tocarlo.");
    return;
  }
  var m = location.href.match(/\/categoria\/(\d+)\//);
  var cat = (m && CATS[m[1]]) || "";
  var num = function (t) { return (t || "").replace(/\D/g, ""); };
  var limpio = function (t) { return (t || "").replace(/\s+/g, " ").replace(/\s*ver detalles\s*$/i, "").trim(); };
  var d = new Date();
  var hoy = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
  var filas = [["fecha", "codigo", "titulo", "enlace", "contado", "antes", "cuotas", "stock", "categoria"]];
  var vistos = {};
  document.querySelectorAll(".product_unit").forEach(function (u) {
    var cod = u.getAttribute("data-articulo");
    var a = u.querySelector("a[rel=tag]");
    var boton = u.querySelector(".add_to_cart_button_contado");
    if (!cod || !a || !boton || vistos[cod]) return;
    vistos[cod] = 1;
    var tach = boton.querySelector(".precio_tachado");
    var antes = tach ? num(tach.textContent) : "";
    var copia = boton.cloneNode(true);
    copia.querySelectorAll(".precio_tachado").forEach(function (x) { x.remove(); });
    var cuotas = [];
    u.querySelectorAll(".select_ul li .option p").forEach(function (p) {
      var c = p.textContent.match(/(\d+)\s*x\s*Gs\.?\s*([\d.]+)/);
      if (c) cuotas.push(c[1] + "x" + num(c[2]));
    });
    var stock = /En Stock/i.test(u.textContent) ? "si" : "";
    filas.push([hoy, cod, limpio(a.textContent), a.href.trim(), num(copia.textContent), antes, cuotas.join(" "), stock, cat]);
  });
  var n = filas.length - 1;
  if (!n) { alert("Chetek: no encontré productos en esta página. Esperá a que cargue y probá de nuevo."); return; }
  var texto = filas.map(function (f) { return f.map(function (c) { return String(c).replace(/[\t\n]/g, " "); }).join("\t"); }).join("\n");
  var listo = function () {
    alert("Chetek: copié " + n + " productos" + (cat ? " de " + cat.toUpperCase() : "") + ".\n\nAhora andá a la planilla \"Chetek - precios Tupi\", " +
          "hacé clic en la primera celda vacía de la columna A y pegá (Ctrl+V).\n\n" +
          "Si la categoría tiene más productos, bajá hasta el final de la página para que carguen todos y tocá el botón otra vez.");
  };
  var respaldo = function () {
    var t = document.createElement("textarea");
    t.value = texto; document.body.appendChild(t); t.select();
    var ok = document.execCommand("copy"); t.remove();
    ok ? listo() : alert("Chetek: no pude copiar. Probá de nuevo.");
  };
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(texto).then(listo, respaldo);
  else respaldo();
})();
