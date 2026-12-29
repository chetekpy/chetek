# Escribile a Olfita

Bot de WhatsApp de Chetek. Compara precios con los mismos datos y el mismo código que la web (`web/datos.js`). Corre en Cloudflare, plan gratis. **Regla: US$ 0 o no se usa** (sin tarjeta en Meta, sin plan pago, sin IA paga).

## Probar
Copiar `comparacion.csv`, `exclusivas.csv` e `info.json` de la rama `datos` (`reporte/`) a `datos-prueba/`, y desde `olfita/`: `npm test`. No instala nada ni usa internet (Node 24 o más nuevo).

## Archivos
- `armar_indice.mjs`: de los CSV a `indice.sql`, con cada comparación ya escrita.
- `esquema.sql`: tablas de personas, mensajes y uso.
- `src/buscar.js` busca, `src/charla.js` decide qué contestar, `src/ia.js` ayuda a entender el pedido, `src/index.js` recibe y envía.

## La charla
Producto, nombre ("¿A nombre de quién lo anoto?"), una pregunta si el pedido es amplio (litros, pulgadas, kilos, BTU, cuota), aviso de que sale a olfatear, pistas, permiso, tiendas. Sin nombre o apodo no se abre el caso; queda guardado y se retoma con el nombre. El nombre pasa a la planilla recién con el permiso: el "sí" del chat, o la frase que manda el botón de la página, que lleva el enlace a la política; en ese caso se usa el nombre del perfil de WhatsApp.

WhatsApp acepta un solo botón con enlace por mensaje: por eso el resultado son dos. Todo lo que se toca también se puede escribir. Si WhatsApp rechaza los botones, el mensaje sale como texto. Las preguntas y los rangos están en `src/preguntas.js`.

Gasto de las 1.000 respuestas gratis por mes: unas 3 por charla si viene del botón, unas 7 si Olfita tiene que indagar.

## Precios
`precios-olfita.yml` corre después de cada "Recolección semanal" y le manda a Olfita los precios publicados (`subir_precios.mjs`). No usa claves: GitHub firma el pedido y `src/precios.js` comprueba que venga de ese programa, en este repositorio y en `main`. Si llega a medias, quedan los anteriores.

## Estado (29/12/2026)
Funcionando en Cloudflare con el WhatsApp de Chetek, sin anunciar. Claves con `wrangler secret put`; los `FALTA` de `wrangler.toml` se completan en un archivo local que no va a GitHub.
Meta separa la cuenta de WhatsApp (el número) de la "cuenta de mensajes": el usuario del sistema necesita permiso en las dos, y la app se suscribe a la segunda.

## Falta (cada paso, con aprobación)
1. Mirar el tiempo de proceso con mensajes reales (límite gratis: 10 ms).
2. Botón en la web y política de privacidad.
