# Chetek: comparador de precios de Paraguay

Esta es la única versión de este archivo (al día al 23/12/2026). Las carpetas `codigo` y `datos` de la computadora son copias y no se actualizan solas: lo vigente está en GitHub.

## ¿Qué es Chetek?

Es un programa que visita las páginas web de varias tiendas de Paraguay, anota los precios de sus productos y los compara. Así se puede ver en qué tienda un mismo producto sale más barato, tanto **al contado** como **en cuotas**.

## ¿Qué hay en esta carpeta?

| Carpeta | Qué contiene |
| --- | --- |
| `codigo` | El programa (el código). Es una copia de github.com/chetekpy/chetek, rama `main`. |
| `datos` | Copia de la rama `datos`: el historial de precios de cada semana (`historial`, un archivo por fecha) y el último reporte (`reporte`). |
| `reporte-comparativo` | El reporte de precios más reciente (30/11/2026). `comparacion.html` se abre con doble clic en el navegador. `comparacion.csv` se abre con Excel. |
| `prensa` | Estrategia para salir en los medios (`estrategia-medios.md`: datos, gacetilla, mensajes) y la planilla con 622 medios de todo el país (`medios-paraguay.xlsx`). |
| `reporte-factibilidad` | El estudio inicial: qué tiendas se pueden leer, cómo funciona el sistema y cuánto cuesta. Está en Word (`.docx`) y en texto (`.md`). El original está en https://claude.ai/artifact/XVCJS5Q4uhska5cLqawiXS |

## Las tiendas

**Chetek recolecta 28 tiendas**:

Inverfin, Alex, Electroban, Olier, Chacomer, Bristol, Tienda Gonzalito, Gonzalez Gimenez, Electrojet, Sueñolar, Koala, Nissei, Tupi, Electromax, Wilmar Center, Rubén Darío Comercial, Go Home, Big Center, Mecal, **Universo** (agregada el 01/12/2026), **Pits** (Lambaré, crédito propio de 2 a 16 cuotas; agregada el 10/12/2026, entra desde la recolección del viernes 11/12), **Visuar**, **Shopping China**, **Central Shop** y **Hogar Feliz** (agregadas el 10/12/2026, entran desde la recolección del viernes 11/12), **Alemania Cell** (agregada el 12/12/2026, entra desde la recolección del martes 15/12) y **Reimpex** (agregada el 15/12/2026, entra desde la recolección del viernes 18/12).

- **Central Shop**: crédito propio, hasta 18 cuotas con cédula. No vende motos.
- **Hogar Feliz**: crédito propio, hasta 18 cuotas. No informa stock en el listado.
- **Alemania Cell**: crédito propio ("Comprá en cuotas"), de 1 a 18 cuotas. Celulares, televisores y audio; no vende heladeras, lavarropas ni motos.
- **Reimpex**: solo motos (Leopard, Maruti, QJMotor y Royal Enfield), en 30 o 37 cuotas propias. No informa stock. Las Royal Enfield piden una entrega mínima (de Gs. 5 a 20 millones) además de las cuotas: se guarda solo el contado, para no mostrar una cuota que no se puede comparar. Al 15/12/2026, ninguna otra tienda de Chetek vende estas marcas, así que salen en "Solo en 1 tienda".
- **Visuar**: cuotas sin intereses con tarjeta de banco (como Nissei). Se guarda solo lo que está en stock.
- **Shopping China**: solo precio al contado (las cuotas están en una imagen). Celulares, televisores, aires y audio.
- **ElectroStock**: crédito propio, de 2 a 18 cuotas. Casi todas las categorías, menos motos. No informa stock.
- **TecnoStore**: solo precio al contado (dice "hasta 24 cuotas", sin el monto). Celulares, televisores y audio; los seminuevos no se guardan.
- **Matalon**: crédito propio, de 3 a 16 cuotas. Casi todas las categorías, menos motos.
- **XMarket**: por ahora solo el precio al contado (las cuotas están en la ficha de cada producto y no se leen). Fuerte en celulares y audio.
- **Artaza Hermanos**: solo precio al contado (no muestra el monto de las cuotas).
- **Essenziale**: crédito propio, hasta 18 cuotas. Unos 300 productos de casi todas las categorías.
- **Unicentro**: solo precio al contado (sus cuotas son con su propia tarjeta). Electro, sommiers y muebles.
- **Pirámide**: solo precio al contado (no muestra el monto de las cuotas). Unos 110 productos.
- **Tiendas chicas** (29/12/2026; el tamaño no es motivo para dejar afuera a una tienda): **A Cuotitas** y **Zulia**, crédito propio; **Mercado Digital**, 12 cuotas sin intereses con tarjeta; **Sada**, **Lemirson**, **Comercial San Rafael**, **Pérez Ramírez**, y **GrandShop**, solo contado. **Tecno Boutique** no se suma: responde 403 a los lectores desde GitHub.
- **Personal** y **Claro** (29/12/2026): el precio del equipo solo, sin plan. **Tigo** bloquea a los lectores automáticos: los precios se copian de capturas en `chetek/a_mano/tigo.json`, la página muestra esa fecha y la tienda se retira sola a los 7 días si no se renueva. Solo entran los que publican contado y una sola memoria.
- **Agregadas el 2/1/2027**, con crédito propio: **Misionera**, **Comfort House**, **JK**, **Casa Daniela**, **Sauce**, **Tío Iphonero**, **Megared**, **Home Tienda**, **Ibitec**, **Rincón** y **Full Hogar**. Solo contado: **Electromuebles**, **Innovagame**, **Fazzil**, **Syopar**, **America Shop** (Encarnación), **La Hora de las Compras**, **Computex** (Caacupé) y **Creditop** (da crédito, pero no publica la cuota). **Aumento** no se suma: bloquea al lector desde GitHub.
- **Home Paraguay**: no se suma, porque revende las listas de Nissei y Atacado.
- **Tienda Móvil**: no se suma, porque tiene los mismos productos y precios que Visuar. **Credismart**: no publica precios.
- **Universo**: no vende motos, y su sección de sommiers ya no existe. En la prueba del 01/12/2026 trajo 237 productos (celulares, televisores, heladeras y lavarropas), todos con cuotas propias.
- **Mega Electrónicos** (agregada el 23/12/2026; entra cuando la computadora la lea por primera vez): precio al contado por
  unidad (no el mayorista de "desde 5 un.") y cuotas sin intereses con tarjeta de banco (como Visuar y Nissei; no es crédito de
  la tienda): 24 con Continental, 18 con Basa o Interfisa, 12 con Atlas o GNB. Se lee el monto que publica cada ficha.
  Celulares, televisores, audio, aires, ventiladores y electro chicos: 846 productos, 387 se unen con otras tiendas y 123
  comparaciones son nuevas. Quedan afuera los reacondicionados, las cajas dañadas y lo que anda solo con 110/127 V.
  **Bloquea a GitHub**, así que la lee la computadora a la par de Tupi (unos 45 minutos, contra 26 de Tupi: la
  página se rehace cuando terminan las dos). Si bloquea en la mitad,
  no se sube nada. No se piden la portada ni `/producto/categoria/...` (muestran el desafío de Cloudflare).
- **Casa Arce**: el sitio estaba "en construcción" (29/11/2026), sin precios. Revisar más adelante.

- **Electrofácil quedó descartada**: su página no cargó y no se encontró su tienda online.
- **Chacomer**: solo se lee la **primera página** de cada categoría, porque las reglas de su sitio web (el archivo llamado robots.txt) no permiten recorrer las páginas siguientes, y Chetek respeta esas reglas. Para sumar más productos, el responsable copia enlaces con el botón `chacomer-boton.html` y los pega en la planilla "Chetek - enlaces de Chacomer" (357 enlaces al 03/12/2026).
- **Tupi**: bloquea a GitHub (Cloudflare), pero no a la computadora del proyecto. Una tarea de Windows ("Chetek - precios Tupi") lee Tupi los martes y viernes a la mañana (desde las 05:00; si la computadora estaba apagada, apenas se prende), sube los precios a GitHub y, si salió bien, pide rehacer la página. Tarda unos 30 minutos y no despierta la computadora. A las 00:01 la recolección usa la lectura anterior de Tupi: la del viernes sirve para el martes. Los precios de Tupi valen 4 días, justo lo que hace falta (no bajarlo): si no se actualizan, Tupi queda afuera en vez de mostrar precios viejos.

## Qué productos compara

Celulares, televisores, heladeras, **congeladores** (desde el 18/12/2026), **cocinas y hornos** (desde el 18/12/2026), **pequeños electrodomésticos** (desde el 18/12/2026; incluye aspiradoras y planchas), lavarropas, **climatización** (aires desde el 03/12/2026, ventiladores desde el 18/12/2026; código interno `aires`), motos, sommiers, muebles y **audio** (desde el 10/12/2026).

**Congeladores** (pedido del 16/12/2026): congeladores y freezers de casa, horizontales y verticales. Quedan afuera los
de helados con tapa de vidrio curvo, visicoolers, exhibidoras, conservadoras y los combos con heladera. Se comparan por código de
modelo; una letra distinta al final es otra versión (TCON230DF es común y TCON230DFI es inverter) y no se mezclan.

**Cocinas y hornos** (pedido del 18/12/2026): cocinas, anafes, hornos, microondas, campanas y lavavajillas de casa. Quedan
afuera los muebles de cocina, utensilios, repuestos, combos y equipos industriales. Se comparan por código de modelo; si una tienda
no lo publica, por línea ("Moderatto", "Listo Plus") más hornallas, litros o ancho. Ante la duda no se unen. El color no separa.
Las reglas están en `chetek/cocinas.py`. "Solo en 1 tienda": desde Gs. 100.000.

**Pequeños electrodomésticos** (pedido del 18/12/2026): licuadoras, mixers, batidoras, procesadoras, freidoras de aire,
cafeteras, hervidoras, tostadoras, sandwicheras, ollas eléctricas, exprimidores y similares. Quedan afuera
utensilios manuales, repuestos y equipos gastronómicos. Se comparan por código de modelo o, si falta, por línea más litros, tazas o
watts (`chetek/pequenos.py`). "Solo en 1 tienda": desde Gs. 60.000.

**Aspiradoras y planchas** van en esa misma categoría; los **ventiladores**, en Climatización (a pedido). Se comparan
igual que los pequeños; en los ventiladores la medida son las pulgadas (40 cm = 16"). Quedan afuera estufas, caloventiladores,
planchitas de pelo, planchas grill, tablas de planchar, repuestos y combos (`chetek/hogar.py`).

**Audio** (pedido del 08/12/2026: un parlante de regalo no se podía comparar): parlantes, minicomponentes, barras de
sonido, home theater y auriculares **de marca** (JBL, Sony, Samsung, AirPods...; los genéricos no). Cada producto lleva el
tipo en el nombre ("Parlante JBL Flip 6") y se compara por marca, tipo y código de modelo. Un "+ auricular de regalo" en
el título de un celular no lo vuelve audio. "Solo en 1 tienda": desde Gs. 100.000 (auriculares, desde Gs. 150.000).
Micrófonos y audio de auto quedan afuera. Diseño: `docs/superpowers/specs/2026-12-08-categoria-audio-design.md`.

Los aires se comparan por marca, BTU, tipo (split, portátil, piso techo, cassette...) e inverter u on/off. Si el título no lo
dice, se lee del código ("GW-12INVS" es inverter; "GW-36PTGM2", piso techo). LG Artcool y Samsung WindFree van aparte: son
líneas más caras (23/12/2026).

## Cómo compara los precios

Para cada producto guarda:

- El **precio al contado**.
- Los **planes en cuotas** (por ejemplo, 12 cuotas de Gs. 160.000).
- El **total que se paga en cuotas** y el **recargo**: cuánto más caro sale en cuotas comparado con el contado.

**Mismo producto, escrito distinto.** Cada tienda pone el nombre a su manera. Para la marca Tokyo, Chetek usa el
catálogo oficial de `tokyo.com.py` (de NGO, el importador) como referencia: lleva cada título al modelo oficial por
código o por línea + tamaño (por ejemplo, todos los "Cecilia Inverter 8 kg" quedan juntos). Ese catálogo se actualiza
a mano con `herramientas/referencia_tokyo.py` cuando Tokyo saca modelos nuevos (PR #50, 03/12/2026).

**Celulares** (PR #138, 18/12/2026): la memoria se entiende como la escriba cada tienda ("4/128GB", "128/4GB", "4/128"). El
código de Samsung ("A07 SM-A075M/DS") se ignora si el nombre del modelo también está en el título; los terminados en 6 (A176)
son la versión 5G y no se mezclan con la común. "S26+" es el S26 Plus.

**Varias ofertas en una misma tienda** (por ejemplo, un color cada una): se muestra la más barata con stock; a igual contado, la de
cuota más baja. Una agotada solo aparece si la tienda no tiene otra.

**Sin stock** (23/12/2026): una tienda sin stock se muestra al final, con su aviso, pero no gana ni cuenta en la diferencia de
precio. Si la tienda no informa el stock (campo vacío), se toma como disponible. Al lado de la cuota más baja va el total a pagar.

**Títulos no reconocidos.** `reporte/no-reconocidos.csv` (rama `datos`) lista las ofertas a las que les falta un
dato para compararlas (marca, almacenamiento, medida o BTU), con la tienda y el título. El 08/12 eran 2.821, casi
todas muebles sin marca.

Al 23/12/2026 hay 29.056 ofertas de 27 tiendas y 2.532 productos que se venden en 2 o más tiendas.

## Cuándo se recolectan los precios

- Dos veces por semana, **los martes y viernes a las 00:01** (hora de Paraguay; desde el 12/12/2026, del 09/12 al 12/12 solo viernes), para que termine antes de que se armen las piezas de redes (07:45).
- La recolección va **más despacio**, con pausas entre página y página, para no molestar a las tiendas.
- Todo corre solo en GitHub. No hace falta tener la computadora prendida.
- El historial de precios y los reportes se guardan en la rama `datos` del repositorio en GitHub.
- Si solo hay que corregir cómo se compara o se muestra algo, **no hace falta recolectar de nuevo**: en GitHub,
  Actions → "Recolección semanal" → "Run workflow" con la casilla **rehacer**. Usa los precios ya recolectados
  (GitHub los guarda 7 días) y tarda un par de minutos.
- **Si una tienda no responde**, entra con su última lectura buena (hasta 7 días) y el pie de la web dice de qué fecha es
  (`herramientas/completar_tiendas.py`). Cuenta como fallida una lectura vacía o con menos del 30 % de los productos de la
  anterior. Esos precios viejos no van al historial del día.
- **Si una tienda pierde de golpe** una categoría (35 % o más) o una marca (la mitad o más), la web se publica igual, pero la
  corrida termina en rojo en el paso "avisar" y GitHub manda un correo con la lista (`herramientas/avisar_bajas.py`). Puede
  ser una baja real de la tienda o una falla nuestra: hay que mirar. Al rehacer la página se miran solo Tupi y Mega Electrónicos,
  contra su lectura anterior, y no se repite el aviso si se rehace con la misma.
- Redes: cada corrida que revisa las aprobaciones de Telegram anota lo que recibió en `redes/<fecha>/registro.txt`
  (rama `datos`).

## Registro en la web

- Para ver las tiendas, la persona deja nombre y celular y toca el botón. Desde el 12/12/2026 no hay casilla: debajo del
  botón dice "Al tocar el botón aceptás que Chetek guarde tus datos y los productos que mirás, y que Chetek y su grupo te
  ofrezcan sus servicios, según la política de privacidad" (no se usa una casilla ya tildada: no vale como consentimiento).
  Desde el 29/12/2026, 15:20, el botón dice "... y que te ofrezcan servicios, según la política de privacidad": esa parte se
  explica solo en `privacidad.html`. La versión de la política no cambia (v15): la hora del registro dice qué texto vio.
- **Quien llega de un anuncio** (`?ref=ads-...`) ve gratis la tienda de la cuota más baja del producto del anuncio; el
  registro queda para ver todas las tiendas y el contado (12/12/2026: de 93 entradas de anuncios, solo 5 abrieron el formulario).
- Desde el 03/12/2026 (política **v4**) ya no hay casilla aparte para WhatsApp: los avisos por WhatsApp quedan dentro
  de esa aceptación y se explican en `privacidad.html`. Quien se registró con la v3 y no marcó avisos ("Quiere
  alertas: No" en la planilla) **no** recibe WhatsApp.
- Desde el 07/12/2026 (política **v5**, PR #72) la política dice "Chetek y los demás
  servicios del grupo". No cambia el uso de los datos, así que nadie tiene que aceptar de nuevo.
- Desde el 20/12/2026 (política **v7**) dice que otros servicios del grupo pueden tener acuerdos comerciales con tiendas, y que
  los datos se pasan a una tienda solo si la persona pide comprar o consultar un crédito ahí. **Amplía el uso:** a quien figure
  con v6 o anterior en la planilla hay que pedirle permiso antes de pasar sus datos a una tienda. El formulario de Meta sigue
  anotando v6 (`POLITICA_FORM`) hasta que se arme uno nuevo.
- Desde el 23/12/2026 (política **v8**) explica que el permiso se da al tocar el botón del formulario (ya no hay casilla) y que el
  teléfono recuerda en qué productos ya se vio la tienda. No amplía el uso de los datos: nadie tiene que aceptar de nuevo.
- Política **v9** (23/12/2026): "Los precios son de referencia y pueden cambiar". Los textos sobre precios dicen la fecha y "confirmá siempre en la tienda" (`tests/test_paginas.py`).
- **Llegada desde un correo** (17/12/2026): `?registro=1&n=<nombre y apellido>&ref=correo-<tanda>-<código>` abre el
  registro enseguida con el nombre ya escrito; la persona solo pone su celular y toca el botón (la aceptación sigue
  debajo del botón, sin casilla). `n` y `registro` se borran de la dirección. Imagen del correo:
  `web/img/correo-olfita-lupi.jpg`. Las tandas se arman fuera del repositorio (`Chetek\correo-funcionarios`).
  Se mandan desde chetekpy@gmail.com con `registro/correos.gs` (proyecto de Apps Script "Chetek correos" + planilla
  "Chetek correos"): 100 por día desde el primero (pedido del 17/12), de 8 a 20 h; se pausa solo si más del 10 % son direcciones inexistentes (las casillas llenas no cuentan); para seguir hay que correr `reanudar()`. Brevo (cuenta de
  Chetek creada el 17/12) no se usa: pide certificar consentimiento previo y Chetek no tiene dominio propio para autenticarlo
  (`chetek.pages.dev` no servía; desde el 21/12 hay dominio propio, `chetekcompara.com`, todavía sin autenticar para correo). Decisión del 18/12: los correos a los registrados también salen por Gmail + Apps Script.
- En esta computadora está instalado `gh` (GitHub CLI), conectado con la cuenta chetekpy, para abrir pull requests.

## Escribile a Olfita (WhatsApp)

- Bot que contesta el WhatsApp de Chetek con los mismos precios, tiendas y orden que la web. Está en `olfita/` (ver `olfita/LEEME.md`).
- **Al 21/12/2026: construido y probado con mensajes simulados; todavía sin número ni botón en la web.**
- Regla: completamente gratis o no se usa (planes gratis de Cloudflare y de Meta, sin tarjeta cargada).

## Google (Search Console)

- **Dirección oficial desde el 21/12/2026: `https://chetekcompara.com`** (Cloudflare, cuenta chetekpy). `chetek.pages.dev` redirige ahí. Falta darla de alta en Google Search Console.
- `chetek.pages.dev` está en Google Search Console. El sitemap es `p/sitemap.xml` (624 páginas, enviado el
  04/12/2026); `robots.txt` lo nombra.
- El 05/12/2026 Search Console todavía decía "No se ha podido obtener" para el sitemap. El sitemap funciona (200,
  XML válido): es la demora normal de la primera lectura. Si sigue así después del 12/12, borrarlo y volver a enviarlo.
- La portada ya está indexada. El 05/12/2026 se pidió la indexación de cada categoría de `/cuotas/` en "Inspección
  de URLs" (Google permite unas 10 solicitudes por día).
- El 05/12/2026 Google empezó a mostrar el sitio en sus resultados (aviso de Search Console del 07/12).
- **21/12/2026 (decisión): "precio" y "precios" en todo**, porque así se busca. Las categorías pasaron de `/cuotas/` a `/precios/` (`web/_redirects` lleva las viejas), y los títulos, textos y publicaciones dicen "precio". La cuota se sigue mostrando como dato ("12 cuotas de Gs. ...").
- 07/12/2026 (PR #72): la portada tiene título corto ("Chetek: compará cuotas y precios en Paraguay"), un `<h1>` y
  `canonical`; los títulos de categorías y productos son más cortos (se ven desde la siguiente recolección).
  `tests/test_seo.py` falla si una página que Google puede leer pierde el título de hasta 60 caracteres o la
  descripción, o si la portada pierde el `<h1>` o el `canonical`.
- **22/12/2026, mejoras para Google:**
  - Los celulares de Apple se llaman "iPhone 16 128GB" (antes, "Apple 16 128GB"). Las direcciones que ya existían no cambian
    (`/p/apple-16-128gb/`); un iPhone nuevo estrena la suya con "iphone". El buscador encuentra con los dos nombres.
  - Cada categoría enlaza a **todos** sus productos: 80 fichas con la cuota y, abajo, una lista corta con el resto.
    `python herramientas/revisar_enlaces.py CARPETA_DATOS` tiene que dar 0 productos sin enlace.
  - Una dirección que no existe responde 404 con `web/404.html` (buscador y categorías). `/precios/` a secas va a la portada.
  - Datos estructurados: migas de pan, lista de productos en las categorías y, en los productos sin cuota propia, el contado
    "desde" que ya se ve. En los que tienen cuota no se pone el contado, porque pide registro.
- Pendiente: en la portada y en cada producto la comparación se dibuja con JavaScript, así que Google lee poco de esas
  páginas (las de `/precios/` sí son texto fijo). La portada todavía no tiene imagen para compartir (`og:image`).

## Quién más usa el historial

Otro proceso interno lee `historial/*.csv` de la rama `datos`, solo como referencia. Si cambia ese formato, hay que avisar antes al responsable.

## Prensa (medios)

- 04/12: 24 correos a medios (ver `prensa/correo-medios.md`). Ese texto dice "en otra cuesta Gs. 1.805.000 sin descuento"; Olier lo muestra como precio anterior. No se manda corrección: si responden, se corrige respondiendo al mismo hilo.
- 05/12: lote 1 de 18 correos enviados desde chetekpy@gmail.com (`prensa/lote-medios-2026-12-05.md`). Planilla `prensa/medios-paraguay.xlsx` marcada "Contactado" (copia previa: `medios-paraguay-antes-del-05-12.xlsx`).
- 07/12: lote 2 (18 medios) y tandas 1 a 7 de correo personal. 15 rebotes definitivos (ver `prensa/rebotes-medios.md`).
- Pendiente: buscar otro contacto (WhatsApp o Facebook) para los rebotes. 5Días no se contacta por correo (su formulario de prensa hay que usarlo a mano).

## Redes (Facebook e Instagram)

**Desde el 14/12/2026 el agente de redes está apagado.** Las publicaciones se cargan a mano desde el navegador (Business Suite para Facebook e Instagram, TikTok Studio, YouTube Studio), programadas en cada red. Desde el 21/12 son "Olfita, inspectora de precios". Los videos van a las cuatro redes, salvo las historias marcadas solo para YouTube y TikTok; las imágenes no van a YouTube. Siempre con fotos reales de los productos, nunca outlet ni últimas unidades. Antes de publicar se verifican en vivo los precios que muestra la pieza.

Desde el 23/12/2026 las cuatro redes tienen la misma foto, texto y portada (Olfita inspectora). Las piezas usan esa plantilla desde el 26/12 y cierran con "Buscá Olfita en Google".

Lo que sigue describe cómo funcionaba el agente (`redes-agente.yml`), del 05/12/2026 (PR #64) al 14/12/2026:

- **Productos:** 4 por día, una vez cada uno, a las 10, 13, 17 y 20 h. En Facebook es un enlace a la página del producto; en Instagram, historia de los 4 y foto solo del de las 10 h (desde el 10/12/2026).
- **Pieza de marca:** 2 por día en Facebook, a las 7 y 19 h (desde el 10/12/2026), como foto con el enlace en el texto (desde el 13/12; las de producto salen como enlace); la de las 19 sale también en Instagram, solo los domingos (es siempre la misma imagen). Si GitHub arranca tarde, sale hasta 4 horas después.
- **Carrusel:** viernes a las 13 h (Instagram y Facebook).
- Total: 6 publicaciones por día en Facebook y 1 en Instagram (2 los domingos), más el carrusel los viernes. En Instagram el texto de la foto de producto cambia cada día: 7 plantillas (`PLANTILLAS_IG`). El diseño de las imágenes también cambia cada día (desde el 11/12/2026): 5 variantes de fondo, mascota, lado del logo y orden de foto y cuota (`DISENOS` en `web/redes.js`). Si Meta bloquea Instagram por antispam (subcódigo 2207051), Instagram queda en pausa 48 horas (`ig_pausa_hasta` en `redes/estado.json`) y Facebook sigue.
- **Métricas:** cada mañana (al armar las piezas) se guarda en la rama `datos` (`redes/metricas.json`) el alcance del día
  de la página y de la cuenta de Instagram, y el alcance, clics, reacciones y comentarios de cada publicación de las
  últimas 4 semanas. El resumen del lunes muestra el alcance de la semana y lo que más llegó. Si Meta no da un dato
  (por ejemplo, falta un permiso), el resumen lo dice en vez de fallar.
- Para cambiar horarios: `herramientas/redes_eleccion.py` (`FRANJAS`, `FRANJA_CARRUSEL`), `herramientas/redes_auto.py` (`MARCA_HORAS`, `FRANJA_HORA`) y el comentario del cron en `.github/workflows/redes-agente.yml`.

## Anuncios pagados (Meta)

- **Primera prueba:** del 10/12/2026 a las 13:00, pausada el 14/12/2026 (iba a durar hasta el 24/12). USD 3 por día, con un límite de USD 42 más IVA. Mujeres de 25 a 55 años, en Paraguay.
- **Tres anuncios con Olfita y Lupi:** celular y heladera (video con voz y música original) y lavarropas (imagen). Cada uno abre la página de su producto.
- **Cómo se mide:** por el origen del registro en la planilla (`ads-celular`, `ads-heladera`, `ads-lavarropas`). La web no tiene píxel de Meta.
- **Dónde se pierde la gente:** pestaña "Embudo" de la planilla: por día y por origen, cuántos entraron, abrieron el formulario y lo enviaron (sin datos personales; no cuenta a quien ya está registrado). "Entraron" suma solo si la persona toca, desliza o escribe, o tiene la página a la vista 5 segundos; no cuenta robots conocidos. Los números anteriores a este cambio (10/12/2026) incluyen cargas de un instante y no se comparan con los nuevos.
  Desde enero de 2027 suma cuatro pasos: tocaron la página (sin eso puede ser un robot: abren los enlaces recién publicados), buscaron un producto, vieron los precios del que eligieron y tocaron "Escribile a Olfita".
- **Personas:** pestaña "Personas" de la planilla: por día, origen y si ya estaba registrada, cuántas personas distintas
  entraron y tocaron algo, cuántas por primera vez y cuántas por primera vez en esa semana o mes (sumando esa columna salen las personas de la
  semana o del mes). El navegador guarda solo la fecha de la última visita, sin código. Aproximado: otro navegador cuenta de
  nuevo y Safari puede borrar la fecha a los 7 días.
- **Formulario de /casos:** pestaña "Formulario de casos" de la planilla: por día y por origen, cuántos escribieron producto, nombre y
  celular, cuántos tocaron el botón y qué aviso les salió. No guarda lo que escriben. Cada paso cuenta una vez por pestaña.
- **Toques al enlace de cada tienda:** pestaña "Salidas" de la planilla: por día, tienda y categoría, cuántas veces se tocó su
  enlace y si ahí tenía la cuota o el contado más bajo (una vez por producto y tienda en cada visita; en los productos de una
  sola tienda, las dos van en "No"). Sin producto, origen ni datos de la persona. Son toques: no personas ni ventas. La planilla
  solo acepta tiendas y categorías conocidas; al sumar una tienda, agregarla también en `registro/apps-script.gs`. No cuentan
  las copias de prueba ni los teléfonos del equipo: cada uno se marca una vez abriendo `chetekcompara.com/?equipo=1` (se
  desmarca con `?equipo=0`). **Resumen por mes y tienda:** descargar esa pestaña como CSV y correr
  `python herramientas/resumen_salidas.py Salidas.csv 2027-01`.
- **Registros seguros:** si la planilla no confirma, la página reenvía el registro (hasta 7 días). La columna "ID" evita que se anote dos veces.
- **Al terminar:** 28 registros o más, seguir; de 14 a 27, cambiar las piezas o el formulario; menos de 14, cortar.
- **Después de cada recolección:** revisar las tres cuotas. Si una cambió, pausar ese anuncio y corregirlo.
- En la web, después de registrarse, se destaca la misma cuota que promete el anuncio (la más baja con crédito de la tienda, en stock). Las cuotas con tarjeta de banco van debajo.
- **Segunda campaña, "Chetek registro dic 2026" (desde el 14/12/2026 hasta el 24/12):** formulario instantáneo de Meta (nombre y celular ya cargados del perfil, un toque), USD 3 por día, mujeres de 25 a 55 en Paraguay. Tres anuncios: meme de chat (la misma heladera con Gs. 2.088.000 de diferencia), "¡BAJÓ!" del lavarropas y la lista de celulares de menos de Gs. 100.000 por mes. Los contactos pasan solos a la planilla cada 15 minutos (`traerLeadsMeta()` en `registro/apps-script.gs`, PR #118; desde el 24/12 también cuando un formulario pasa de 100), con origen `ads-form-<anuncio>`. Cada anuncio tiene una versión para cada ubicación: todo en 9:16 con el contenido en la franja central (el feed lo recorta a 4:5 sin perder nada) y, para Estados de WhatsApp, videos de 14-15 s asignados solo ahí con "personalizar contenido → ubicaciones" (los largos se cortaban). Primer día (14/12): 7 registros, ~USD 1,90.
- **Cuarto anuncio, "Form pausa" (desde el 15/12/2026, mismo presupuesto):** Olfita queda al borde del barranco frente a Precio Caro, en pausa de videojuego. Tiene formulario propio y su botón final abre `/?ref=ads-form-pausa&final=olfita`: la web muestra a Olfita ganando y no vuelve a pedir los datos en ese teléfono (PR #123). Los contactos llegan como `ads-form-pausa`. Desde ese día quedan encendidos solo este y la lista de celulares (13 registros a USD 0,16); el meme y el lavarropas están pausados (4 y 5, a USD 0,28).

## Siguiente paso

Hacer la **app para el usuario final**: una aplicación donde cualquier persona busque un producto y vea en qué tienda le conviene comprarlo, al contado o en cuotas.

### Página nueva (23/12/2026)
- Diseño en `web/chetek.css`; portada `web/index.html`, pantalla y registro `web/app.js`. Las páginas por categoría, la política y la de error siguen con `web/estilo.css`.
- `p/<producto>/` usa las partes de la portada marcadas con `<!--nombre-->`: se tocan una sola vez, en `web/index.html`. Las páginas hechas antes se ponen al día solas al abrirlas.
- **"¿Lo viste en redes?"** es `/visto`, para el enlace del perfil (`/visto?ref=instagram`). Sale de `web/visto.json`: al programar una pieza, sumar una línea con fecha, hora y productos (el nombre que va en `p/<producto>/`). Antes de esa hora no se muestra. Aparece sola a esa hora: si la pieza se frena o cambia de producto, corregir también esta lista.
- Publicación de un producto: `/p/<producto>/?ref=<red>`. De varios: `/visto?p=<producto>,<producto>&ref=<red>`.
- "¿Ya te dieron un precio?" se ve solo con registro: probando números se adivina el contado.
- **La revelación y "Compartir mi caso"** están en `web/caso.js`. La revelación sale una sola vez, al registrarse desde un producto (2,4 segundos; se saltea tocando). Mientras está abierta, la página de atrás se esconde y toma su color, para que en iPhone no asome detrás de la hora y de la barra de Safari. La imagen se dibuja en el teléfono, sin tienda ni precio al contado; el enlace lleva `?ref=caso`.
- **Olfita inspectora:** es el títere de las redes pasado a dibujo web con `herramientas/olfita-web/`. La misma en portada, producto, registro, revelación e imagen del caso.
- **Movimientos** (`app.js`, "movimientos"): olfatea al abrir la portada, sale a buscar cuando la persona elige un producto (3,5 segundos la primera vez de la visita, 2 después; se saltea tocando) y se balancea lo más bajo. Al llegar de una publicación o un anuncio no hay espera: solo pasa por encima. Si algún día se consulta el producto en el momento, la consulta va en `esperar(p, consulta)`. Uno por vez, sin repetirse, y ninguno con movimiento reducido. Las etiquetas no llevan datos.
- **Al tocar `config.js`, `datos.js`, `app.js`, `caso.js` o `chetek.css`, correr `python herramientas/version_web.py`.** El navegador guarda esos archivos 4 horas; la marca `?v=` hace que todos carguen la versión nueva. `tests/test_version_web.py` avisa si falta.
- `datos.js` lee las listas de a pedacitos: de un tirón congelaban unos 4 segundos un teléfono económico.
- **Formulario dentro de Facebook e Instagram:** ahí el navegador deja menos alto. Solo en esos dos, el registro se achica (clase `justa`) para que el botón y "Ahora no" se vean sin deslizar.
- **Textos sobre los precios:** la fecha y "confirmá siempre en la tienda", sin decir de dónde salen. Si cambia un texto de las páginas de productos o categorías, correr "Recolección semanal" con **rehacer**.
- **Páginas internas:** los botones para leer Tupi y Chacomer, `/redes`, `/reporte/comparacion`, `/historial/`, `/tupi/` y `/megaelectronicos/` llevan a la portada (`web/_redirects`). Los botones se abren desde la computadora, en `web/tupi-boton.html` y `web/chacomer-boton.html`.
- **Computadora:** desde 1.000 px la página usa hasta 1.240 px de contenido, con los mismos bordes en todas las secciones (final de `chetek.css`). El celular no pasa por esas reglas. La revelación y el registro siguen chicos a propósito.
- **¿Cuotas o contado?** Dos botones arriba de la lista de tiendas cambian qué columna se compara; no tapan nada. El caso habla de lo elegido (`leer()` en `caso.js`). No se guarda en la planilla.
- **Con registro no hay nada tapado** (Stefan, 2/1/2027; antes había que tocar un botón en cada producto). Vale para todos los productos y para las visitas siguientes en el mismo navegador (`chetek_registro_v1`). `seVe()` en `app.js` lo decide.
- **El plazo se respeta** (Stefan, 2/1/2027): un producto tocado en la comparación de 18 cuotas se abre en 18 (`?plazo=18`, `aPlazo()` en `datos.js`), y aparte se dice la cuota más baja en otro plazo. Antes saltaba a la más baja de todas, a veces en 24.
- "Casi lo mismo": hasta 3% y hasta Gs. 50.000, en lo que eligió (`PAREJO` en `caso.js`). En cuotas, solo si todas dan la misma cantidad.
- `web/functions/foto.js` trae la foto de la tienda para esa imagen (Cloudflare, plan gratis). Si se suma una tienda, agregar ahí de dónde salen sus fotos; si falta, la imagen sale sin foto.

### Volver a la página anterior (la del 23/12/2026 a la mañana)
1. En una rama nueva desde `main`: `git revert -m 1 <merge de la página nueva>`.
2. En `web/index.html`, pedir los archivos con una marca nueva, para que nadie use el `app.js` guardado de la página nueva: `config.js?v=vuelta`, `datos.js?v=vuelta`, `app.js?v=vuelta` y `estilo.css?v=vuelta`.
3. PR y unir. `publicar-web.yml` la publica solo: unos 2 o 3 minutos desde que se une.
4. Si ya hubo una recolección con el diseño nuevo (la primera es la del 25/12), rehacer también las páginas de producto en la rama `datos`: `python herramientas/paginas_producto.py <carpeta de datos>`. Si no, siguen con el diseño nuevo hasta la recolección siguiente.

Los registros no se tocan: la planilla y la marca del teléfono son las mismas en las dos versiones.
