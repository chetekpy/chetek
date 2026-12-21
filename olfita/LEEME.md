# Escribile a Olfita

Bot de WhatsApp de Chetek. Compara precios con los mismos datos y el mismo código que la web (`web/datos.js`). Corre en Cloudflare, plan gratis. **Regla: US$ 0 o no se usa** (sin tarjeta en Meta, sin plan pago, sin IA paga).

## Probar
Copiar `comparacion.csv`, `exclusivas.csv` e `info.json` de la rama `datos` (`reporte/`) a `datos-prueba/`, y desde `olfita/`: `npm test`. No instala nada ni usa internet (Node 24 o más nuevo).

## Archivos
- `armar_indice.mjs`: de los CSV a `indice.sql`, con cada comparación ya escrita.
- `esquema.sql`: tablas de personas, mensajes y uso.
- `src/buscar.js` busca, `src/charla.js` decide qué contestar, `src/ia.js` ayuda a entender el pedido, `src/index.js` recibe y envía.

## Falta para ponerlo en marcha (cada paso, con aprobación)
1. Crear la base y el programa en Cloudflare; completar los `FALTA` de `wrangler.toml`.
2. Cuenta de WhatsApp de Chetek en Meta, con el chip nuevo. Claves con `wrangler secret put`.
3. Recargar los precios después de cada recolección (paso nuevo en `recoleccion-semanal.yml`, con una clave de Cloudflare en los secretos de GitHub).
4. Volver a mirar el tiempo de proceso con WhatsApp real: el 21/12, en `olfita-prueba`, 2 ms normal y 6 a 9 ms el primer mensaje después de un rato sin uso (límite gratis: 10).
5. Botón en la web y política de privacidad, versión 8.
