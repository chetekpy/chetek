// Ajustes de la página. Es lo único que hace falta tocar.
window.CHETEK = {
  // Dirección del "Apps Script" de Google que guarda los registros en la planilla.
  // Mientras esté vacía, el formulario no deja registrarse (no se pierde ningún dato).
  REGISTRO_URL: "https://script.google.com/macros/s/AKfycbwGM2ZQmoXKe14hc2O8n1JrIfOXErxaLC_MIo0MsCSN37sLj74nBgMUG4yTQLvZwsx3/exec",
  // "Seguir con Google" en el registro: ID de cliente OAuth (tipo "Aplicación web") de Google Cloud.
  // Mientras esté vacío, el botón no aparece y el registro sigue como siempre (nombre y celular).
  GOOGLE_CLIENT_ID: "232041332201-e4pk7iac2i81650v44f000lvv0vj0g8t.apps.googleusercontent.com",
  // Contacto para consultas y para pedir que se borren los datos (se muestra en la política de privacidad).
  CONTACTO: "chetekpy@gmail.com",
  // Dirección pública de la página (para los textos de redes).
  SITIO_URL: "https://chetekcompara.com",
  // WhatsApp de Olfita: número con 595 y dirección de su programa. Con alguno vacío, el botón no aparece.
  OLFITA_WSP: "595975616160",
  OLFITA_URL: "https://olfita.chetekpy.workers.dev",
  // WhatsApp de ventas de Electroban, con 595. Vacío: el enlace de esa tienda abre su página, como las demás.
  // Los productos que atiende están en electroban.js.
  ELECTROBAN_WSP: "595975500382",
};
