// Botón "Copiar enlaces Chacomer" (marcador del navegador). Copia los enlaces de los productos que ya se ven en la
// página de chacomer.com.py que el responsable tiene abierta (categoría, búsqueda, página 2, etc.), uno por renglón, para
// pegarlos en la columna A de la planilla "Chetek - enlaces de Chacomer". En una ficha de producto copia esa ficha.
// No pide páginas por su cuenta ni toca nada del sitio. El recolector después solo visita las fichas (.html),
// que el robots.txt de Chacomer sí permite.
(function () {
  if (!/(^|\.)chacomer\.com\.py$/.test(location.hostname)) {
    alert("Chetek: este botón funciona en la página de Chacomer (chacomer.com.py). Abrí Chacomer y volvé a tocarlo.");
    return;
  }
  var limpio = function (h) { return (h || "").split("#")[0].split("?")[0].replace(/^http:/, "https:"); };
  var esFicha = function (u) { return /^https:\/\/(www\.)?chacomer\.com\.py\/[a-z0-9-]+\.html$/.test(u); };
  var enlaces = [], vistos = {}, salteados = 0;
  var sumar = function (u) { u = limpio(u); if (esFicha(u) && !vistos[u]) { vistos[u] = 1; enlaces.push(u); } };
  // Un enlace por producto (el del nombre). Algunos productos tienen enlaces /catalog/product/view/...,
  // que el robots.txt de Chacomer no deja visitar: se saltean y se avisa cuántos.
  document.querySelectorAll(".product-item").forEach(function (p) {
    var a = p.querySelector("a.product-item-link") || p.querySelector("a.product-item-photo");
    if (!a) return;
    if (esFicha(limpio(a.href))) sumar(a.href); else salteados++;
  });
  // En una ficha de producto (no hay lista): copiar la ficha misma.
  if (!enlaces.length && document.querySelector(".catalog-product-view, [data-product-sku]")) sumar(location.href);
  var n = enlaces.length;
  if (!n) { alert("Chetek: no encontré productos en esta página. Esperá a que cargue y probá de nuevo."); return; }
  var texto = enlaces.join("\n");
  var listo = function () {
    alert("Chetek: copié " + n + (n === 1 ? " enlace" : " enlaces") + " de Chacomer." +
          (salteados ? "\n(" + salteados + " no se pueden usar: Chacomer no deja leer ese tipo de enlace.)" : "") + "\n\n" +
          "Ahora andá a la planilla \"Chetek - enlaces de Chacomer\", hacé clic en la primera celda vacía " +
          "de la columna A y pegá (Ctrl+V).\n\nSi hay más páginas, pasá a la siguiente y tocá el botón otra vez. " +
          "Si un enlace queda repetido en la planilla no pasa nada.");
  };
  var respaldo = function () {
    var t = document.createElement("textarea"); t.value = texto; document.body.appendChild(t); t.select();
    var ok = document.execCommand("copy"); t.remove();
    ok ? listo() : alert("Chetek: no pude copiar. Probá de nuevo.");
  };
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(texto).then(listo, respaldo);
  else respaldo();
})();
