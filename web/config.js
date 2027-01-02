// Ajustes de la página. Es lo único que hace falta tocar.
window.CHETEK = {
  // Dirección del "Apps Script" de Google que guarda los registros y los contadores en la planilla.
  REGISTRO_URL: "https://script.google.com/macros/s/AKfycbwGM2ZQmoXKe14hc2O8n1JrIfOXErxaLC_MIo0MsCSN37sLj74nBgMUG4yTQLvZwsx3/exec",
  // "Seguir con Google" en el registro: ID de cliente OAuth (tipo "Aplicación web") de Google Cloud.
  // Mientras esté vacío, el botón no aparece. Completa nombre y correo; el número lo escribe la persona.
  GOOGLE_CLIENT_ID: "232041332201-e4pk7iac2i81650v44f000lvv0vj0g8t.apps.googleusercontent.com",
  // Contacto para consultas y para pedir que se borren los datos (se muestra en la política de privacidad).
  CONTACTO: "chetekpy@gmail.com",
  // Dirección pública de la página (para los textos de redes).
  SITIO_URL: "https://chetekcompara.com",
  // WhatsApp de Olfita, para confirmar el registro: número con 595 y dirección de su programa. Con alguno vacío, nadie puede registrarse.
  OLFITA_WSP: "595975616160",
  OLFITA_URL: "https://olfita.chetekpy.workers.dev",
  // Quienes dejaron sus datos antes del registro con WhatsApp (sin confirmar): "confirmar" se los pide una vez; "valen" los deja entrar.
  REGISTROS_VIEJOS: "confirmar",
  // WhatsApp de ventas de Electroban, con 595. Vacío: el enlace de esa tienda abre su página, como las demás.
  // Los productos que atiende están en electroban.js.
  ELECTROBAN_WSP: "595975500382",
};
