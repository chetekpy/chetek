-- Base de "Escribile a Olfita" (Cloudflare D1). La tabla productos la rehace armar_indice.mjs en cada recolección.
CREATE TABLE IF NOT EXISTS personas (
  celular TEXT PRIMARY KEY,
  nombre TEXT,                 -- el que dijo en el chat o, si no, el de su WhatsApp
  registrada INTEGER,          -- fecha (ms) en que dijo que sí; vacío = sin permiso: no mandarle ofertas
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
-- Las charlas (src/guardar.js). Se borran a los 12 meses o con "borrar mis datos". El contacto de personas queda hasta que pida borrarlo.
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
-- La última carga de precios (src/precios.js): para no repetir la misma ni pasarse de las escrituras gratis del día.
CREATE TABLE IF NOT EXISTS cargas (id INTEGER PRIMARY KEY, dia TEXT NOT NULL, veces INTEGER NOT NULL, huella TEXT);
-- Registro único de la página (src/registro.js). altas: formularios completados que todavía pueden confirmarse; se borran al día siguiente.
CREATE TABLE IF NOT EXISTS altas (
  codigo TEXT PRIMARY KEY,
  secreto TEXT NOT NULL,       -- huella de lo que guarda la página que espera
  nombre TEXT NOT NULL, correo TEXT NOT NULL, celular TEXT NOT NULL,
  producto TEXT, ruta TEXT NOT NULL, origen TEXT, politica TEXT,
  equipo INTEGER NOT NULL DEFAULT 0,  -- teléfono del equipo: no se cuenta
  creada INTEGER NOT NULL,
  estado TEXT,                 -- vacío, listo, otro (escribió desde otro número), correo (ya es de otro), numero (falta que lo comparta)
  de TEXT,                     -- identificador de WhatsApp de quien esconde su número
  enlace TEXT, usado INTEGER NOT NULL DEFAULT 0, volvio INTEGER
);
CREATE INDEX IF NOT EXISTS altas_secreto ON altas (secreto);
CREATE INDEX IF NOT EXISTS altas_enlace ON altas (enlace);
-- Quien confirmó por WhatsApp. El número es real; el correo es el que escribió y sirve para entrar desde otro equipo.
CREATE TABLE IF NOT EXISTS registros (celular TEXT PRIMARY KEY, correo TEXT NOT NULL UNIQUE, nombre TEXT NOT NULL, fecha INTEGER NOT NULL, politica TEXT);
-- Equipos conectados: solo la huella, nunca la llave.
CREATE TABLE IF NOT EXISTS sesiones (huella TEXT PRIMARY KEY, celular TEXT NOT NULL, creada INTEGER NOT NULL);
