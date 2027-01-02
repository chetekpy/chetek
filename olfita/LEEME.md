# Escribile a Olfita

Bot de WhatsApp de Chetek. Compara precios con los mismos datos y el mismo código que la web (`web/datos.js`). Corre en Cloudflare, plan gratis. **Regla: US$ 0 o no se usa** (sin tarjeta en Meta, sin plan pago, sin IA paga).

## Probar
Copiar `comparacion.csv`, `exclusivas.csv` e `info.json` de la rama `datos` (`reporte/`) a `datos-prueba/`, y desde `olfita/`: `npm test`. No instala nada ni usa internet (Node 24 o más nuevo).

## Archivos
- `armar_indice.mjs`: de los CSV a `indice.sql`, con cada comparación ya escrita.
- `esquema.sql`: tablas de personas, mensajes, uso y charlas.
- `src/buscar.js` busca, `src/charla.js` decide qué contestar, `src/ia.js` ayuda a entender el pedido, `src/index.js` recibe y envía.

## La charla
Producto, nombre ("¿A nombre de quién lo anoto?"), una pregunta si el pedido es amplio (litros, pulgadas, kilos, BTU, cuota), aviso de que sale a olfatear, pistas, permiso, tiendas. Sin nombre o apodo no se abre el caso; queda guardado y se retoma con el nombre. El nombre pasa a la planilla recién con el permiso: el "sí" del chat, o la frase que manda el botón de la página, que lleva el enlace a la política; en ese caso se usa el nombre del perfil de WhatsApp.

WhatsApp acepta un solo botón con enlace por mensaje: por eso el resultado son dos. Todo lo que se toca también se puede escribir. Si WhatsApp rechaza los botones, el mensaje sale como texto. Las preguntas y los rangos están en `src/preguntas.js`.

Gasto de las 1.000 respuestas gratis por mes: unas 3 por charla si viene del botón, unas 7 si Olfita tiene que indagar.

## De dónde vino
WhatsApp no dice la red ni el usuario de la red. Cada enlace lleva su mensaje escrito ("Hola Olfita, vengo de Instagram", "... de una historia de Facebook", "... de un grupo de Facebook") y el botón de la página, `?ref=` en el enlace a la política. `src/origen.js` lo lee; queda en `personas.origen` y en la planilla como `olfita-whatsapp-<origen>`.

## Charlas guardadas
`src/guardar.js`, tabla `charlas`: lo que escribe la persona, lo que toca y lo que contesta Olfita. Apagado hasta que la política publicada lo cuente (`GUARDAR_CHARLAS = "si"` lo prende). Se borran a los 12 meses o con "borrar mis datos". El contacto (número y nombre) queda hasta que la persona pida borrarlo; quien no aceptó tiene `registrada` vacío y no se le mandan ofertas. Respaldo: Time Travel de D1, automático, 7 días, dentro de la misma cuenta privada.

## Precios
`precios-olfita.yml` corre después de cada "Recolección semanal" y le manda a Olfita los precios publicados (`subir_precios.mjs`). No usa claves: GitHub firma el pedido y `src/precios.js` comprueba que venga de ese programa, en este repositorio y en `main`. Si llega a medias, quedan los anteriores.

## Estado (29/12/2026)
Funcionando en Cloudflare con el WhatsApp de Chetek, con su botón en la página. Claves con `wrangler secret put`; los `FALTA` de `wrangler.toml` se completan en un archivo local que no va a GitHub.
Meta separa la cuenta de WhatsApp (el número) de la "cuenta de mensajes": el usuario del sistema necesita permiso en las dos, y la app se suscribe a la segunda.

## Falta (cada paso, con aprobación)
1. Mirar el tiempo de proceso con mensajes reales (límite gratis: 10 ms).
2. Política que cuente las charlas guardadas y, recién ahí, prenderlo.

## Electroban

Quien nombra o elige un producto de Electroban va al WhatsApp de ventas de esa tienda, sin caso ni permiso: no se pasa ningún dato.
La lista (código, nombre y qué productos nuestros son) está en `web/electroban.js`, la misma que usa la página. Se prende con
`ELECTROBAN_WSP` acá y en `web/config.js`; vacío, su enlace abre la tienda. Agotados y productos fuera de la lista, el enlace de siempre.

## Registro único de la página (2/1/2027)
`src/registro.js` guarda el registro (nombre y apellido, correo, WhatsApp) y lo da por bueno cuando llega, desde ese mismo número, el mensaje con el código que arma la página. Gasta 1 respuesta por registro; si se acaban las 1.000 del mes, el registro se confirma igual, sin respuesta. En otro equipo alcanza con el correo (`/entrar`), que solo abre la página: nunca devuelve datos de la persona.
Con `SOLO_REGISTRO = "si"`, Olfita no da precios: contesta con el enlace al producto o a la página, y lo mismo no se repite en una hora. BAJA y "borrar mis datos" siguen andando.
Para verlo entero sin internet: `node olfita/pruebas/local.mjs` (WhatsApp y planilla de mentira). Pruebas: `pruebas/registro.test.mjs`.

Para publicarlo, en este orden: 1) versión nueva del script de la planilla, con la huella SHA-256 de la clave en `HUELLA_CLAVE`; 2) tablas nuevas de `esquema.sql` y la clave `CLAVE_REGISTRO` con `wrangler secret put`; 3) fecha en `web/privacidad.html` (dice `FECHA_DE_PUBLICACION`); 4) desplegar con `POLITICA` v17 y `SOLO_REGISTRO = "si"`, y publicar la página en el mismo rato.
