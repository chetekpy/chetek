// Productos que atiende ventas de Electroban por WhatsApp. El enlace de la tienda abre ese chat con el producto ya escrito.
// Lo usan la página (app.js) y Olfita (olfita/src). El número va en config.js y en la configuración de Olfita: vacío, está apagado.
// Un producto que no está en la lista sigue con el enlace de siempre.
// Clave: el número que lleva la dirección en la tienda (electroban.com.py/producto/20693/...). Valor: [nombre completo, código].
export const PRODUCTOS = {
};

export const deVentas = (url, productos = PRODUCTOS) => {
  const id = /^https?:\/\/(?:www\.)?electroban\.com\.py\/producto\/(\d+)(?:\/|$)/.exec(url || "")?.[1];
  return id && Object.hasOwn(productos, id) ? { id, nombre: productos[id][0], codigo: productos[id][1] } : null;
};
// Va solo lo que la persona manda desde su WhatsApp: ningún dato suyo sale de Chetek.
// Ventas reconoce "vengo de Chetek", el nombre completo y el código: no cambiar la frase sin avisarles.
export const chat = (numero, { nombre, codigo }, cuotas) =>
  `https://wa.me/${numero}?text=${encodeURIComponent(`Hola, vengo de Chetek. Me interesa ${nombre} (${codigo})${cuotas ? ` en ${cuotas} cuotas` : ""}`)}`;
