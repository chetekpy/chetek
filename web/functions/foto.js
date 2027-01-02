// /foto?u=<dirección de la foto>: entrega la foto de una tienda desde chetekcompara.com. La usa solo la imagen de
// "Compartir mi caso": las tiendas no dejan que otra página dibuje sus fotos. Corre en Cloudflare Pages (plan gratis).
// Si no anda, la imagen sale igual, sin la foto. Solo las tiendas que comparamos, para que nadie la use para otra cosa.
const TIENDAS = new Set(["f.fcdn.app", "www.hogarfeliz.com.py", "www.electrojet.com.py", "shoppingchina.b-cdn.net", "visuar.com.py",
  "cdn.shopify.com", "nissei.com", "d1spgcfsutopuo.cloudfront.net", "www.gonzalezgimenez.com.py", "www.alex.com.py", "www.pits.com.py",
  "www.rubendariocomercial.com.py", "www.olier.com.py", "wilmarcenter.com.py", "www.universo.com.py", "www.chacomer.com.py",
  "bigcenter.com.py", "electromax.com.py", "www.koala.com.py", "resource.megaeletronicos.com",
  "electrostock.com.py", "tecnostore.com.py", "www.matalon.com.py", "www.essenziale.com.py", "ngosaeca.com.py", "api.ngosaeca.com.py", "rga.com.py", "pyunicentroprod.vteximg.com.br", "piramide.com.py",
  "sada.com.py", "www.lemirson.com", "www.acuotitas.com.py", "cdn.mercadodigital.com.py", "zuliasa.com.py", "imagenes.comercialsanrafael.com.py",
  "grandshop.com.py", "personalpy.vteximg.com.br", "tienda2.claro.com.py",
  "media.orbiom.com", "jkeas.com.py", "sauce.com.py", "tioiphonero.com.py", "www.megared.com.py", "www.hometienda.com.py", "ibitec.com.py",
  "rincon.com.py", "fullhogar.com.py", "electromuebles.com.py", "www.innovagame.com.py", "fazzil.com.py", "americashop.com.py", "computex.com.py"]);
// Depósitos de fotos que usan miles de sitios: solo la carpeta de la tienda (Aumento y La Hora de las Compras)
const CARPETAS = { "static.wixstatic.com": "/media/e7a1c8_", "f000.backblazeb2.com": "/file/lhc-bucket/" };
const enSuCarpeta = (u) => Object.hasOwn(CARPETAS, u.hostname) && u.pathname.startsWith(CARPETAS[u.hostname]);
const MAXIMO = 4e6; // bytes

export async function onRequestGet({ request }) {
  const no = (estado) => new Response("", { status: estado });
  let u;
  try { u = new URL(new URL(request.url).searchParams.get("u")); } catch { return no(400); }
  if (u.protocol !== "https:" || u.port || u.username || (!TIENDAS.has(u.hostname) && !enSuCarpeta(u))) return no(403);
  let r;
  try { r = await fetch(u, { headers: { Accept: "image/*" }, redirect: "manual", cf: { cacheEverything: true, cacheTtl: 86400 } }); } catch { return no(502); }
  const tipo = (r.headers.get("content-type") || "").split(";")[0];
  if (!r.ok || !/^image\/(jpeg|png|webp|avif|gif)$/.test(tipo) || +r.headers.get("content-length") > MAXIMO) return no(502);
  return new Response(r.body, { headers: { "Content-Type": tipo, "Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff", "X-Robots-Tag": "noindex" } });
}
