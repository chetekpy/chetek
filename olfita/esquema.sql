-- Base de "Escribile a Olfita" (Cloudflare D1). La tabla productos la rehace armar_indice.mjs en cada recolección.
CREATE TABLE IF NOT EXISTS personas (
  celular TEXT PRIMARY KEY,
  nombre TEXT,                 -- solo si lo dijo en el chat y aceptó
  registrada INTEGER,          -- fecha (ms) en que dijo que sí
  baja INTEGER NOT NULL DEFAULT 0,
  estado TEXT,                 -- JSON: en qué quedó la charla y el nombre del caso, sin el texto de los mensajes; se borra a los 30 días
  pendiente TEXT,              -- JSON: avisos que la planilla todavía no confirmó
  dia TEXT,
  respuestas_dia INTEGER NOT NULL DEFAULT 0,
  ultimo INTEGER NOT NULL,
  origen TEXT                  -- de dónde vino la primera vez (src/origen.js). En una base ya creada: ALTER TABLE personas ADD COLUMN origen TEXT
);
CREATE TABLE IF NOT EXISTS mensajes (id TEXT PRIMARY KEY, fecha INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS uso (
  mes TEXT PRIMARY KEY,
  respuestas INTEGER NOT NULL DEFAULT 0,
  charlas INTEGER NOT NULL DEFAULT 0,
  registros INTEGER NOT NULL DEFAULT 0
);
-- Las charlas (src/guardar.js). Se borran a los 12 meses, con "borrar mis datos", y a los 30 sin uso si no se registró.
CREATE TABLE IF NOT EXISTS charlas (
  id TEXT PRIMARY KEY,         -- el de WhatsApp; las respuestas de Olfita llevan :1, :2…
  celular TEXT NOT NULL,
  fecha INTEGER NOT NULL,      -- ms
  quien TEXT NOT NULL,         -- persona u olfita
  texto TEXT NOT NULL,
  tocado TEXT,                 -- el botón o renglón que tocó
  producto TEXT,
  resultado TEXT               -- encontrado, sin resultado, no lo comparamos, tiendas mostradas, registro, baja
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS charlas_celular ON charlas (celular, fecha);
