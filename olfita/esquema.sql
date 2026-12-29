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
  ultimo INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS mensajes (id TEXT PRIMARY KEY, fecha INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS uso (
  mes TEXT PRIMARY KEY,
  respuestas INTEGER NOT NULL DEFAULT 0,
  charlas INTEGER NOT NULL DEFAULT 0,
  registros INTEGER NOT NULL DEFAULT 0
);
