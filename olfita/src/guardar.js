// Guarda las charlas (tabla charlas) en la misma base privada. Apagado salvo GUARDAR_CHARLAS = "si".
// Si guardar falla, se reintenta una vez y se sigue: nadie se queda sin respuesta por esto.
const DIA = 86400000;
export const DIAS_CHARLAS = 365;

// Un número de tarjeta no se guarda aunque la persona lo escriba.
const sinTarjeta = (t) => t.replace(/\b\d(?:[ -]?\d){12,18}\b/g, "[número]");

// filas: { id, fecha, quien, msg: { tipo, texto, tocado }, producto, resultado }
export async function anotar(env, celular, filas) {
  if (env.GUARDAR_CHARLAS !== "si") return;
  const datos = JSON.stringify(filas.map(({ id, fecha, quien, msg, producto, resultado }) => [
    id, celular, fecha, quien, msg.tocado ? "" : msg.tipo === "text" ? sinTarjeta(String(msg.texto || "")).slice(0, 4096) : `(${msg.tipo})`,
    msg.tocado || null, producto || null, resultado || null]));
  // El id es el de WhatsApp: si Meta repite un aviso, no se anota dos veces.
  const guardar = () => env.DB.prepare(`INSERT OR IGNORE INTO charlas (id, celular, fecha, quien, texto, tocado, producto, resultado)
    SELECT ${[0, 1, 2, 3, 4, 5, 6, 7].map((i) => `json_extract(value, '$[${i}]')`).join(", ")} FROM json_each(?)`).bind(datos).run();
  try { await guardar().catch(guardar); } catch { console.error("No se pudo guardar la charla"); }
}

// "Borrar mis datos" también borra lo guardado, esté prendido o no.
export const borrarCharlas = (env, celular) => {
  const borrar = () => env.DB.prepare("DELETE FROM charlas WHERE celular = ?").bind(celular).run();
  return borrar().catch(borrar).catch(() => console.error("No se pudo borrar la charla"));
};

// Una vez por día: lo de más de 12 meses y lo de quien ya se borró de personas (pidió borrar sus datos, o escribió con una política anterior a la 15 y no aceptó).
export const limpiarCharlas = (env, ahora) => env.DB.prepare("DELETE FROM charlas WHERE fecha < ? OR celular NOT IN (SELECT celular FROM personas)")
  .bind(ahora - DIAS_CHARLAS * DIA).run().catch(() => console.error("No se pudieron limpiar las charlas"));
