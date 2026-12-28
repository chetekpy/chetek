"""Agente de redes de Chetek.

  python herramientas/redes_auto.py generar CARPETA_DATOS   # arma la pieza del día y la manda a Telegram
  python herramientas/redes_auto.py aprobar CARPETA_DATOS   # lee los botones de Telegram y publica en Facebook e Instagram
  python herramientas/redes_auto.py resumen CARPETA_DATOS   # resumen semanal con metas (sale solo los lunes con "generar")

CARPETA_DATOS es la rama `datos` (la que sirve chetekcompara.com). Las piezas se guardan en redes/<id>/
para que Facebook e Instagram puedan bajar las imágenes desde la página pública.

Variables de entorno: TELEGRAM_TOKEN, META_TOKEN y (opcional) TELEGRAM_CHAT_ID.
Si falta TELEGRAM_CHAT_ID, el primer chat que le escriba /start al bot queda como el de aprobaciones.
"""
import base64
import csv
import datetime as dt
import functools
import http.server
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

GRAPH = "https://graph.facebook.com/v27.0"
PY = dt.timezone(dt.timedelta(hours=-3))
DIAS_GUARDADO = 10
SEG_REEL, FPS_REEL = 15, 30
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from paginas_producto import SITIO, generar_paginas, gs  # noqa: E402
from redes_eleccion import FRANJAS, elegir_carrusel, elegir_del_dia, franjas_del_dia  # noqa: E402

CLAVE_RESUMEN = os.environ.get("CLAVE_RESUMEN", "")  # secreto de GitHub; registro/apps-script.gs guarda solo su huella


# ---------- HTTP ----------
def _pedir(url, datos=None, archivos=None, metodo=None, timeout=120, cabeceras=None):
    if archivos:
        borde = uuid.uuid4().hex
        cuerpo = b""
        for k, v in (datos or {}).items():
            cuerpo += f'--{borde}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, (nombre, contenido, tipo) in archivos.items():
            cuerpo += (f'--{borde}\r\nContent-Disposition: form-data; name="{k}"; filename="{nombre}"\r\n'
                       f"Content-Type: {tipo}\r\n\r\n").encode() + contenido + b"\r\n"
        cuerpo += f"--{borde}--\r\n".encode()
        req = urllib.request.Request(url, data=cuerpo, method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={borde}"})
    elif datos is not None:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(datos).encode(), method=metodo or "POST")
    else:
        req = urllib.request.Request(url, method=metodo or "GET")
    for k, v in (cabeceras or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code}: {e.read().decode(errors='replace')[:500]}") from None


# ---------- Telegram ----------
def tg(metodo, datos=None, archivos=None):
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/"
    try:
        r = _pedir(url + metodo, datos, archivos)
    except RuntimeError as e:
        if metodo != "getUpdates" or "webhook is active" not in str(e):
            raise
        # Otro programa (el n8n viejo) le puso un webhook al bot y se queda con los botones: se quita.
        print("El bot tenía un webhook de otro programa; se quita para poder leer las aprobaciones.")
        _pedir(url + "deleteWebhook", {"drop_pending_updates": "false"})
        r = _pedir(url + metodo, datos, archivos)
    if not r.get("ok"):
        raise RuntimeError(f"Telegram {metodo}: {r}")
    return r["result"]


def leer_estado(base):
    f = base / "redes" / "estado.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def guardar_estado(base, estado):
    (base / "redes").mkdir(exist_ok=True)
    (base / "redes" / "estado.json").write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")


def chat_aprobaciones(base, updates):
    """Chat del responsable: el secreto TELEGRAM_CHAT_ID o, si no está, el primero que le mandó /start al bot."""
    if os.environ.get("TELEGRAM_CHAT_ID"):
        return int(os.environ["TELEGRAM_CHAT_ID"])
    estado = leer_estado(base)
    if estado.get("chat_id"):
        return estado["chat_id"]
    for u in updates:
        m = u.get("message") or {}
        if (m.get("text") or "").startswith("/start") and m.get("chat", {}).get("type") == "private":
            estado["chat_id"] = m["chat"]["id"]
            guardar_estado(base, estado)
            tg("sendMessage", {"chat_id": estado["chat_id"],
                               "text": "✅ Listo, este chat queda para aprobar las publicaciones de Chetek."})
            return estado["chat_id"]
    return None


# ---------- Generar ----------
def _servidor(carpeta):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(carpeta))
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


# ---------- Textos (diseño del 03/12/2026): "Comprá inteligente", "Encontralo más barato", nunca "ahorrás hasta" ----------
EMOJI = {"heladeras": "🧊", "congeladores": "🧊", "cocinas": "🍳", "pequenos": "☕", "lavarropas": "🫧", "televisores": "📺", "celulares": "📱", "motos": "🏍️", "aires": "❄️",
         "sommiers": "🛏️", "muebles": "🛋️", "audio": "🔊"}
HASHTAG = {"heladeras": "#heladeras", "congeladores": "#congeladores", "cocinas": "#cocina", "pequenos": "#electrodomesticos", "lavarropas": "#lavarropas", "televisores": "#smarttv", "celulares": "#celulares",
           "motos": "#motos", "sommiers": "#sommier", "muebles": "#muebles",
           "aires": "#aireacondicionado", "audio": "#audio"}
BIO = "👆 Link en la bio"
GANCHOS_TXT = [
    "Comprá inteligente",
    "Encontralo más barato",
    "Tu próxima compra, al mejor precio",
    "Antes de comprar, compará",
]
CIERRES_TXT = [
    "📌 Guardalo para cuando vayas a comprar.",
    "🔁 Compartilo con quien lo esté buscando.",
    "💬 ¿Qué estás por comprar? Contanos en los comentarios.",
    "💬 Etiquetá a alguien que lo esté buscando.",
]


def _desde(p):
    """El gancho del texto: la cuota más baja (04/12: en Paraguay importa la cuota); si no hay cuotas, el contado."""
    q = p.get("cuota")
    if q:
        return f"{q['n']} cuotas de {gs(q['monto'])}"
    return p.get("desdeTxt") or gs(p["desde"])


def _aviso(fecha_linda):
    return f"Precios de cada tienda al {fecha_linda}; pueden cambiar, confirmá antes de comprar."


# 10/12: Meta bloqueó Instagram por antispam y todas las fotos llevaban casi el mismo texto. Una plantilla por día, con
# otro comienzo, otro orden y otro cierre. Sale una foto de producto por día: ninguna se repite en una semana.
PLANTILLAS_IG = [
    "{e} Precio de {nombre}: desde {desde}.\n\nEstá en {n} tiendas de Paraguay y no en todas sale lo mismo. "
    "¿En cuál está más barato? Miralo gratis en el link de la bio.\n\n{aviso}\n\n#Paraguay {tag}",
    "¿Tenés en la mira {nombre}? {e}\n\nAntes de decidir, mirá esto: hay desde {desde}. Comparamos los precios de {n} "
    "tiendas.\n\nEntrá desde nuestro perfil a chetekcompara.com.\n\n{aviso}\n\n{tag} #Chetek",
    "Desde {desde} 👀\n\nEs el precio más bajo que vimos para {nombre}. Olfita ya sabe en qué tienda está, y te lo "
    "cuenta gratis: link en la bio.\n\n{aviso}\n\n#precios {tag}",
    "{n} tiendas, un mismo producto: {nombre} {e}\n\nEl precio más bajo arranca en {desde}. Guardá esta publicación y compará "
    "antes de salir a comprar, en chetekcompara.com.\n\n{aviso}\n\n#PreciosParaguay {tag}",
    "Lupi puso la lupa en {nombre} 🔎\n\nRevisó los precios de {n} tiendas y encontró desde {desde}. La tienda, en el link del "
    "perfil.\n\n¿Qué producto querés que busque?\n\n{aviso}\n\n{tag} #Paraguay",
    "{e} Dato para quien anda buscando precio de {nombre}: hay desde {desde}.\n\nPasáselo a esa persona. La comparación completa "
    "es gratis y está en nuestra bio.\n\n{aviso}\n\n#Asuncion {tag}",
    "¿Cuánto pagarías por {nombre}?\n\nEncontramos desde {desde} {e} Contanos en los comentarios si viste "
    "otro precio.\n\nComparamos los precios de {n} tiendas en chetekcompara.com.\n\n{aviso}\n\n{tag} #Chetek #Paraguay",
]


def texto_ig(p: dict, fecha_linda: str, k: int) -> str:
    return PLANTILLAS_IG[k % len(PLANTILLAS_IG)].format(
        e=EMOJI.get(p["categoria"], "🛒"), nombre=p["nombre"], desde=_desde(p), n=p["tiendas"],
        aviso=_aviso(fecha_linda), tag=HASHTAG.get(p["categoria"], "#ofertas"))


def textos_pieza(p: dict, formato: str, enlace: str, fecha_linda: str, k: int = 0) -> dict:
    e = EMOJI.get(p["categoria"], "🛒")
    gancho = GANCHOS_TXT[k % len(GANCHOS_TXT)]
    cuerpo = (f"{e} Precio de {p['nombre']} desde {_desde(p)}. ¿En qué tienda?\n\n"
              f"{gancho}: Chetek compara los precios de {p['tiendas']} tiendas de Paraguay por vos y te muestra dónde "
              f"está más barato.")
    cierre = CIERRES_TXT[k % len(CIERRES_TXT)]
    tags = f"#Paraguay {HASHTAG.get(p['categoria'], '')} #Chetek".replace("  ", " ")
    return {
        "facebook": f"{e} Precio de {p['nombre']} desde {_desde(p)} 👉 {enlace}\n\n{cuerpo.split(chr(10), 2)[2]}\n\n{cierre}\n\n"
                    f"{_aviso(fecha_linda)}\n\nMiralo gratis 👇\n{enlace}",
        "instagram": texto_ig(p, fecha_linda, k),
        "tiktok": f"{cuerpo}\n\n👆 Link en el perfil: miralo gratis en chetekcompara.com\n\n{_aviso(fecha_linda)}\n\n"
                  f"{tags} #fyp",
    }


def enlace_varios(productos: list[dict], ref: str, sitio: str = "chetekcompara.com") -> str:
    """Página con los productos de una publicación (23/12: quien toca llega a lo que vio, no a la portada)."""
    return f"https://{sitio}/visto?p={','.join(p['slug'] for p in productos)}&ref={ref}"


def textos_carrusel(productos: list[dict], fecha_linda: str) -> dict:
    enlace = enlace_varios(productos, "facebook")
    lista = "\n".join(f"{EMOJI.get(p['categoria'], '🛒')} {p['nombre']}: desde {_desde(p)}" for p in productos)
    cuerpo = (f"Los precios de esta semana ✅ Comprá inteligente: Chetek compara los precios de las principales "
              f"tiendas de Paraguay por vos.\n\n{lista}\n\n¿En qué tienda está cada precio? Miralo gratis.")
    return {
        "instagram": f"{BIO}: miralo gratis en chetekcompara.com\n\n{cuerpo}\n\n📌 Guardalo para cuando vayas a comprar."
                     f"\n\n{_aviso(fecha_linda)}\n\n#Paraguay #ofertas #Chetek\n\n{BIO}",
        "facebook": f"Los precios de esta semana 👉 {enlace}\n\n{cuerpo}\n\n{_aviso(fecha_linda)}\n\n{enlace}",
    }


def _productos_de(piezas: list[dict]) -> list[dict]:
    return [p for x in piezas for p in (x.get("productos") or [x["producto"]] if x.get("producto") or x.get("productos") else [])]


def planificar_con_foto(productos, estado, hoy, sitio, fecha_linda, tiene_foto, intentos: int = 15):
    """08/12: como planificar, pero sin productos que se quedarían sin foto (la de la tienda más barata no se usa
    para no delatarla, y algunas tiendas no dejan bajar sus fotos desde GitHub). Se sacan y se vuelve a elegir."""
    sin_foto: set[str] = set()
    for _ in range(intentos):
        piezas, nuevo = planificar([p for p in productos if p["nombre"] not in sin_foto], estado, hoy, sitio, fecha_linda)
        faltan = {p["nombre"] for p in _productos_de(piezas) if not tiene_foto(p)}
        if not faltan:
            break
        print("Sin foto, se saltean:", ", ".join(sorted(faltan)))
        sin_foto |= faltan
    return piezas, nuevo


def planificar(productos: list[dict], estado: dict, hoy: dt.date, sitio: str, fecha_linda: str):
    """Las piezas del día (sin dibujar) y el estado con los productos usados anotados."""
    estado = {**estado, "usados": dict(estado.get("usados", {}))}
    elegidos = elegir_del_dia(productos, estado["usados"], hoy)
    piezas = []
    for k, x in enumerate(franjas_del_dia(elegidos, hoy, elegir_carrusel(productos))):
        pid = f"{hoy.isoformat()}-{x['franja']}-{x['formato']}"
        pieza = {**x, "id": pid, "estado": "pendiente"}
        if x["formato"] == "carrusel":
            pieza["enlace"] = enlace_varios(x["productos"], "instagram", sitio)
            pieza["textos"] = textos_carrusel(x["productos"], fecha_linda)
        else:
            p = x["producto"]
            pieza["enlace"] = f"https://{sitio}/p/{p['slug']}/?ref=facebook&v={pid}"
            pieza["textos"] = textos_pieza(p, x["formato"], pieza["enlace"], fecha_linda,
                                           hoy.toordinal() + k)
            estado["usados"][p["nombre"]] = hoy.isoformat()
        piezas.append(pieza)
    # Se olvidan los usados de hace más de un mes (el archivo no crece para siempre).
    estado["usados"] = {n: f for n, f in estado["usados"].items()
                        if (hoy - dt.date.fromisoformat(f[:10])).days <= 31}
    return piezas, estado


def limpiar_viejas(base):
    hoy = dt.datetime.now(PY).date()
    for d in [*(base / "redes").glob("20*"), *(base / "m").glob("20*")]:
        try:
            if (hoy - dt.date.fromisoformat(d.name[:10])).days > DIAS_GUARDADO:
                shutil.rmtree(d)
        except ValueError:
            pass


def generar(base):
    if os.environ.get("CHETEK_SIN_TELEGRAM"):  # prueba local: arma todo sin mandar nada
        return _generar(base, None)
    updates = tg("getUpdates", {"timeout": 0})
    chat = chat_aprobaciones(base, updates)
    if chat and dt.datetime.now(PY).weekday() == 0:
        try:
            resumen(base, chat)
        except Exception as e:  # el resumen nunca frena la pieza del día
            print(f"No se pudo armar el resumen semanal: {e}")
    if not chat:
        hook = tg("getWebhookInfo").get("url")
        print(f"Mensajes recibidos por el bot: {len(updates)}. Webhook: {hook or 'ninguno'}.")
        sys.exit("Todavía no hay chat de aprobaciones: mandale /start al bot de Telegram y volvé a correrlo."
                 + (" El bot tiene un webhook (otro programa lee sus mensajes): hay que quitarlo." if hook else ""))
    _generar(base, chat)


def se_puede_rearmar(archivo_dia, programada=False):
    """Un día ya armado se vuelve a armar solo a mano (Run workflow) y solo si nada se aprobó ni se publicó.
    La corrida programada nunca lo rehace: GitHub a veces la larga horas tarde, cuando el responsable ya aprobó (03/12)."""
    if not archivo_dia.exists():
        return True
    if programada:
        return False
    dia = json.loads(archivo_dia.read_text(encoding="utf-8"))
    return all(p["estado"] in ("pendiente", "rechazada", "vencida") for p in dia["piezas"])


def _generar(base, chat):
    hoy = dt.datetime.now(PY).date()
    generar_paginas(base)  # páginas de producto al día (por si la recolección no las generó)
    with Pagina(base) as pag:
        info = pag.js("() => __CHETEK_INFO")
        armar_marca(base, pag, info)
        productos = pag.js("() => __CHETEK_PRODUCTOS()")
        estado = leer_estado(base)
        piezas, estado = planificar_con_foto(productos, estado, hoy, info["sitio"], info["fechaLinda"],
                                             lambda p: pag.js("u => __CHETEK_PRIMERA_FOTO(u)", p["imagenes"]))
        if not piezas:
            sys.exit("No hay productos para publicar hoy (¿el reporte está vacío?).")
        dia = base / "redes" / hoy.isoformat()
        if not se_puede_rearmar(dia / "dia.json", programada=os.environ.get("GITHUB_EVENT_NAME") == "schedule"):
            print("Las piezas de hoy ya están armadas (y aprobadas o publicadas, o es la corrida programada): "
                  "no se vuelven a armar ni a mandar a Telegram.")
            return
        if dia.exists():
            shutil.rmtree(dia)  # se vuelve a armar el día (corrida manual repetida, nada publicado todavía)
        for pieza in piezas:
            dibujar_pieza(base, pag, pieza, dia, f"https://{info['sitio']}/redes/{hoy.isoformat()}")
    for pieza in piezas:  # en dia.json alcanza con lo necesario para publicar
        if "producto" in pieza:
            pieza["producto"] = {k: pieza["producto"][k] for k in ("nombre", "slug", "categoria")}
        pieza.pop("productos", None)
    (dia / "dia.json").write_text(json.dumps({"fecha": hoy.isoformat(), "piezas": piezas}, ensure_ascii=False, indent=1), encoding="utf-8")
    limpiar_viejas(base)
    guardar_estado(base, estado)
    if chat:
        mandar_a_telegram(chat, dia, piezas)
    print(f"{len(piezas)} piezas del {hoy.isoformat()} listas.")


class Pagina:
    """redes.html abierta en Chrome sin bloqueo de origen, para poder dibujar las fotos de las tiendas."""

    def __init__(self, base):
        self.base = base

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.srv = _servidor(self.base)
        self.pw = sync_playwright().start()
        self.nav = self.pw.chromium.launch(channel=os.environ.get("CHETEK_NAVEGADOR", "chrome"),
                                          args=["--disable-web-security"])
        self.pag = self.nav.new_page()
        self.pag.goto(f"http://127.0.0.1:{self.srv.server_address[1]}/redes.html")
        self.pag.wait_for_function("window.__CHETEK_LISTO === true", timeout=120000)
        return self

    def __exit__(self, *a):
        self.nav.close()
        self.pw.stop()
        self.srv.shutdown()

    def js(self, expr, arg=None):
        return self.pag.evaluate(expr, arg)


def _guardar(data_url, destino):
    destino.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))


def _og(base, slug, pid, jpg):
    """La imagen de la pieza pasa a ser la de la página del producto (la que muestra Facebook en el enlace)."""
    carpeta = base / "p" / slug
    if not carpeta.exists():
        return
    (carpeta / f"og-{pid}.jpg").write_bytes(jpg)
    (carpeta / "og.jpg").write_bytes(jpg)
    pagina = carpeta / "index.html"
    if pagina.exists():
        html = pagina.read_text(encoding="utf-8")
        html = re.sub(r'(<meta property="og:image" content="[^"]*/p/[^/"]+/)og[^"/]*\.jpg"', rf'\1og-{pid}.jpg"', html)
        pagina.write_text(html, encoding="utf-8")


def _pagina_marca(base, pieza, imagen):
    """Página mínima en m/<id>/ con la imagen de la pieza para Facebook, que lleva a la portada de la web."""
    import html as h
    m, pid = pieza["marca"], pieza["id"]
    destino = f"/?ref=facebook&v={pid}"
    carpeta = base / "m" / pid
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>{h.escape(m["titulo"])} | Chetek</title>
<meta property="og:type" content="website">
<meta property="og:site_name" content="Chetek">
<meta property="og:title" content="{h.escape(m["titulo"])}">
<meta property="og:description" content="{h.escape(m["sub"])}">
<meta property="og:image" content="{imagen}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:url" content="{pieza["enlace"]}">
<script>location.replace("{destino}");</script>
</head><body><a href="{destino}">Entrar a Chetek</a></body></html>
""", encoding="utf-8")


def _reel(cuadros, destino):
    musica = sorted((AQUI / "musica").glob("*.mp3"))
    audio = (["-stream_loop", "-1", "-i", str(random.choice(musica))] if musica
             else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"])
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS_REEL), "-i", str(cuadros / "%04d.jpg"),
                    *audio, "-t", str(SEG_REEL), "-af", "volume=0.35,afade=t=out:st=13.5:d=1.5",
                    "-vf", "format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-shortest", str(destino)], check=True)


def dibujar_pieza(base, pag, pieza, dia, url_dia):
    sub = f"{pieza['franja']}-{pieza['formato']}"
    carpeta = dia / sub
    carpeta.mkdir(parents=True)
    url = f"{url_dia}/{sub}"
    pieza["carpeta"] = f"{dia.name}/{sub}"
    pieza["video"] = None
    if pieza["formato"] == "carrusel":
        pieza["imagenes"] = []
        partes = [("portada", "", None)]
        for p in pieza["productos"]:
            partes.append(("tarjeta", p["nombre"], pag.js("u => __CHETEK_PRIMERA_FOTO(u)", p["imagenes"])))
        partes.append(("cierre", "", None))
        for n, (formato, nombre, foto) in enumerate(partes, 1):
            _guardar(pag.js("([n, f, u]) => __CHETEK_PIEZA(n, f, u)", [nombre, formato, foto]), carpeta / f"{n:02d}.jpg")
            pieza["imagenes"].append(f"{url}/{n:02d}.jpg")
        return
    if pieza["formato"] == "marca":
        m = pieza["marca"]
        m["sub"] = m["sub"].format(n=pag.js("() => __CHETEK_INFO.tiendas"))
        _guardar(pag.js("([t, s]) => __CHETEK_MARCA(t, s)", [m["titulo"], m["sub"]]), carpeta / "enlace.jpg")
        _pagina_marca(base, pieza, f"{url}/enlace.jpg")
        pieza["imagenes"] = [f"{url}/enlace.jpg"]
        return
    p = pieza["producto"]
    foto = pag.js("u => __CHETEK_PRIMERA_FOTO(u)", p["imagenes"])
    _guardar(pag.js("([n, u]) => __CHETEK_PIEZA(n, 'enlace', u)", [p["nombre"], foto]), carpeta / "enlace.jpg")
    _og(base, p["slug"], pieza["id"], (carpeta / "enlace.jpg").read_bytes())
    pieza["imagenes"] = [f"{url}/enlace.jpg"]
    if pieza["formato"] == "enlace":  # 04/12: la misma pieza, en vertical, para Instagram
        _guardar(pag.js("([n, u]) => __CHETEK_PIEZA(n, 'ig', u)", [p["nombre"], foto]), carpeta / "ig.jpg")
        pieza["imagen_ig"] = f"{url}/ig.jpg"
        # 05/12: una historia por producto (4 por día, una por cada pieza de producto)
        _guardar(pag.js("([n, u]) => __CHETEK_PIEZA(n, 'historia', u)", [p["nombre"], foto]),
                 carpeta / "historia.jpg")
        pieza["imagen_historia"] = f"{url}/historia.jpg"
    if pieza["formato"] == "reel":
        cuadros = Path(tempfile.mkdtemp())
        for i in range(SEG_REEL * FPS_REEL):
            _guardar(pag.js("([n, u, t]) => __CHETEK_REEL(n, u, t)", [p["nombre"], foto, i / FPS_REEL]),
                     cuadros / f"{i:04d}.jpg")
        _reel(cuadros, carpeta / "reel.mp4")
        shutil.rmtree(cuadros, ignore_errors=True)
        pieza["video"] = f"{url}/reel.mp4"


# Frase grande + frase chica. Se van rotando: que se entienda de una qué hace Chetek y den ganas de tocar.
FRASES_MARCA = [
    ("¿Dónde está la cuota más baja?", "Comparamos {n} tiendas por vos, gratis"),  # la elegida (04/12)
]
HORA_TXT = {f: f"🕐 {f}:00" for f in FRANJAS}
DONDE_TXT = {"enlace": "Facebook (enlace), Instagram (foto) e historias a la mañana", "marca": "Facebook (foto con enlace a la web)", "reel": "Reel en Instagram y Facebook",
             "carrusel": "Carrusel en Instagram y fotos en Facebook"}


def mandar_a_telegram(chat, dia, piezas):
    tg("sendMessage", {"chat_id": chat, "text": f"☀️ Piezas de hoy ({len(piezas)}). Se publican solas en su horario, "
                                                "sin aprobar nada. Si alguna no querés, avisale a Claude."})
    avisados = set()
    for pz in sorted(piezas, key=lambda x: (x["franja"], x["formato"])):
        carpeta = dia / f"{pz['franja']}-{pz['formato']}"
        nombre = (pz["producto"]["nombre"] if "producto" in pz else
                  f"Marca: {pz['marca']['titulo']}" if "marca" in pz else "Los precios de esta semana")
        horas = HORA_TXT[pz["franja"]]
        if pz["formato"] == "enlace":  # cada producto sale 2 veces: una sola foto con sus dos horarios
            if nombre in avisados:
                continue
            avisados.add(nombre)
            horas = " y ".join(HORA_TXT[x["franja"]] for x in piezas
                               if x["formato"] == "enlace" and x["producto"]["nombre"] == nombre)
        cab = f"{horas} · {DONDE_TXT[pz['formato']]}\n{nombre}\n\n"
        red = "facebook" if pz["formato"] in ("enlace", "marca") else "instagram"
        texto = (cab + pz["textos"][red])[:1024]
        if pz["formato"] == "carrusel":
            fotos = sorted(carpeta.glob("*.jpg"))
            media = [{"type": "photo", "media": f"attach://f{i}"} for i in range(len(fotos))]
            tg("sendMediaGroup", {"chat_id": chat, "media": json.dumps(media)},
               {f"f{i}": (f.name, f.read_bytes(), "image/jpeg") for i, f in enumerate(fotos)})
            tg("sendMessage", {"chat_id": chat, "text": texto})
        elif pz["formato"] == "reel":
            tg("sendVideo", {"chat_id": chat, "caption": texto},
               {"video": ("reel.mp4", (carpeta / "reel.mp4").read_bytes(), "video/mp4")})
            tg("sendMessage", {"chat_id": chat, "text": "🎬 Para TikTok y YouTube Shorts (se suben a mano), con este "
                                                        "texto:\n\n" + pz["textos"]["tiktok"]})
        else:
            tg("sendPhoto", {"chat_id": chat, "caption": texto},
               {"photo": ("enlace.jpg", (carpeta / "enlace.jpg").read_bytes(), "image/jpeg")})
    reel = next((p for p in piezas if p["formato"] == "reel"), None)
    if reel:
        enlace = reel["enlace"].replace("ref=facebook", "ref=grupos")
        tg("sendMessage", {"chat_id": chat, "text":
            "📤 Para compartir a mano (gratis y es lo que más registros trae): pegalo con el video en 3 a 5 grupos "
            "grandes de compra y venta de Paraguay y en tu estado de WhatsApp.\n\n"
            f"¿Alguien busca {reel['producto']['nombre']}? 🙌 Lo encontré desde "
            f"{reel['textos']['facebook'].split(' desde ', 1)[1].split(' 👉', 1)[0]} en Chetek, que compara "
            f"gratis los precios de las principales tiendas de Paraguay 👉 {enlace}"})


# ---------- Publicar ----------
def graph(ruta, datos=None, metodo=None, archivos=None):
    return _pedir(f"{GRAPH}/{ruta}", datos, archivos, metodo=metodo)


def _esperar_publicada(urls, max_seg=600):
    """Instagram baja la imagen del link: hay que esperar a que Cloudflare Pages la publique (si no, recibe la página
    de inicio y responde "Bad request")."""
    fin = time.time() + max_seg
    for u in urls:
        while True:
            try:
                with urllib.request.urlopen(urllib.request.Request(u, method="HEAD", headers={"User-Agent": "Mozilla/5.0 (compatible; ChetekBot/1.0)"}), timeout=30) as r:
                    if r.headers.get("Content-Type", "").startswith(("image/", "video/")):
                        break
            except Exception:
                pass
            if time.time() > fin:
                raise RuntimeError(f"la imagen todavía no está publicada en la web ({u})")
            time.sleep(20)


def cuentas_meta():
    tok = os.environ["META_TOKEN"]
    r = graph("me/accounts?" + urllib.parse.urlencode(
        {"fields": "id,name,access_token,instagram_business_account", "access_token": tok}))
    paginas = r.get("data", [])
    pag = next((p for p in paginas if "chetek" in p["name"].lower()), paginas[0] if paginas else None)
    if not pag:
        raise RuntimeError("El token de Meta no ve ninguna página.")
    return pag["id"], pag["access_token"], (pag.get("instagram_business_account") or {}).get("id"), tok


def _esperar_ig(cid, tok, max_seg=300):
    t0 = time.time()
    while time.time() - t0 < max_seg:
        r = graph(f"{cid}?fields=status_code&access_token={tok}")
        if r.get("status_code") == "FINISHED":
            return
        if r.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram no pudo procesar el archivo {cid}")
        time.sleep(5)
    raise RuntimeError("Instagram tardó demasiado en procesar el archivo")


def _publicar_contenedor(ig, cid, tok, intentos=6):
    """media_publish con reintentos: Meta a veces responde 9007 ("Media ID is not available") aunque el contenedor
    ya diga FINISHED, sobre todo en carruseles. Se espera y se reintenta."""
    for i in range(intentos):
        try:
            return graph(f"{ig}/media_publish", {"creation_id": cid, "access_token": tok})
        except Exception as e:
            if i == intentos - 1 or not any(c in str(e) for c in ("9007", "2207027", "is_transient\":true")):
                raise
            time.sleep(20 * (i + 1))


def socios_de_turno(base):
    """Páginas socias (herramientas/socios.json) invitadas como colaboradoras. Instagram admite 3 por publicación:
    con una lista larga se van turnando en orden (cada publicación y cada Reel invitan a las 3 siguientes),
    así todas las socias del país reciben la misma cantidad de publicaciones."""
    try:
        todos = [u.strip().lstrip("@") for u in json.loads((AQUI / "socios.json").read_text()).get("instagram", []) if u.strip()]
    except (OSError, ValueError):
        return []
    if len(todos) <= 3:
        return todos
    estado = leer_estado(base)
    k = estado.get("socio_siguiente", 0) % len(todos)
    estado["socio_siguiente"] = k + 3
    guardar_estado(base, estado)
    return (todos[k:] + todos[:k])[:3]


def _crear_ig(ig, datos, socios):
    """Crea el contenedor de Instagram invitando a los socios; si Instagram rechaza la invitación, lo crea sin ellos."""
    if socios:
        try:
            return graph(f"{ig}/media", {**datos, "collaborators": json.dumps(socios)})["id"], ""
        except Exception as e:
            aviso = f"Instagram no aceptó invitar a {', '.join(socios)} ({str(e)[:150]}); se publicó sin colaboradores"
            return graph(f"{ig}/media", datos)["id"], aviso
    return graph(f"{ig}/media", datos)["id"], ""


def _publicar_ig(ig, tok, pieza, base):
    """Reel o carrusel en Instagram, invitando a las páginas socias de turno."""
    socios = socios_de_turno(base)
    t = pieza["textos"]["instagram"]
    if pieza["formato"] == "reel":
        _esperar_publicada([pieza["video"]])
        cid, aviso = _crear_ig(ig, {"media_type": "REELS", "video_url": pieza["video"], "caption": t,
                                    "share_to_feed": "true", "thumb_offset": "1500",  # portada: foto y pregunta, no el verde
                                    "access_token": tok}, socios)
        _esperar_ig(cid, tok, 600)
        nombre = "Reel de Instagram"
    elif pieza["formato"] in ("enlace", "marca"):  # foto suelta, sin invitar socios (serían 10 invitaciones por día)
        socios = []
        _esperar_publicada([pieza["imagen_ig"]])
        cid, aviso = _crear_ig(ig, {"image_url": pieza["imagen_ig"], "caption": t, "access_token": tok}, socios)
        _esperar_ig(cid, tok)
        nombre = "Instagram (foto)"
    else:
        _esperar_publicada(pieza["imagenes"])
        hijos = [graph(f"{ig}/media", {"image_url": u, "is_carousel_item": "true", "access_token": tok})["id"]
                 for u in pieza["imagenes"]]
        for h in hijos:
            _esperar_ig(h, tok)
        cid, aviso = _crear_ig(ig, {"media_type": "CAROUSEL", "children": ",".join(hijos), "caption": t,
                                    "access_token": tok}, socios)
        _esperar_ig(cid, tok)
        nombre = "Carrusel de Instagram"
    _publicar_contenedor(ig, cid, tok)
    return nombre + (f" (con invitación a {', '.join(socios)})" if socios and not aviso else ""), aviso


def _reel_facebook(pagina, tok_pag, pieza):
    """Reel de Facebook en 3 pasos: abrir la subida, que Facebook baje el video de la web, publicarlo."""
    _esperar_publicada([pieza["video"]])
    vid = graph(f"{pagina}/video_reels", {"upload_phase": "start", "access_token": tok_pag})["video_id"]
    _pedir(f"https://rupload.facebook.com/video-upload/{GRAPH.rsplit('/', 1)[1]}/{vid}", {},
           cabeceras={"Authorization": f"OAuth {tok_pag}", "file_url": pieza["video"]})
    graph(f"{pagina}/video_reels", {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                                     "description": pieza["textos"]["facebook"], "access_token": tok_pag})


# 09 y 10/12: Meta bloqueó las fotos de Instagram por antispam (código 4, subcódigo 2207051). Reintentar lo empeora:
# se frena todo Instagram por un tiempo (Facebook sigue) y sale una sola foto de producto por día.
IG_BLOQUEO = "2207051"
IG_PAUSA_H = 48
IG_FRANJA_FOTO = "10"  # lejos del "Psst" de las 19 h


def ig_en_pausa(base):
    hasta = leer_estado(base).get("ig_pausa_hasta") if base else None
    return bool(hasta) and dt.datetime.now(PY) < dt.datetime.fromisoformat(hasta)


def _error_ig(base, donde, e):
    """Texto del problema; si es el bloqueo antispam, además deja Instagram en pausa."""
    if IG_BLOQUEO not in str(e) or not base:
        return f"{donde}: {e}"
    hasta = dt.datetime.now(PY) + dt.timedelta(hours=IG_PAUSA_H)
    guardar_estado(base, {**leer_estado(base), "ig_pausa_hasta": hasta.isoformat(timespec="minutes")})
    return (f"{donde}: Meta bloqueó la publicación por antispam. Instagram queda en pausa hasta el "
            f"{hasta:%d/%m a las %H:%M}; Facebook sigue normal.")


def publicar_pieza(pieza, base, cuentas=None):
    """Publica una pieza según su formato. Devuelve (dónde salió, problemas)."""
    pagina, tok_pag, ig, tok = cuentas or cuentas_meta()
    hechos, errores = [], []
    formato = pieza["formato"]
    if formato == "marca" and pieza.get("imagen_fb"):  # 13/12: foto con el enlace en el texto (más alcance que un enlace)
        try:
            graph(f"{pagina}/photos", {"url": pieza["imagen_fb"], "caption": pieza["textos"]["facebook"],
                                       "access_token": tok_pag})
            hechos.append("Facebook (foto)")
        except Exception as e:
            errores.append(f"Facebook: {e}")
    elif formato in ("enlace", "marca"):
        try:
            # Que Facebook vuelva a leer la página del producto (imagen y título nuevos) antes de publicar.
            graph("", {"id": pieza["enlace"], "scrape": "true", "access_token": tok_pag})
            graph(f"{pagina}/feed", {"message": pieza["textos"]["facebook"], "link": pieza["enlace"],
                                     "access_token": tok_pag})
            hechos.append("Facebook (enlace)")
        except Exception as e:
            errores.append(f"Facebook: {e}")
    if formato == "carrusel":  # 08/12: también en Facebook, como publicación de varias fotos
        try:
            _esperar_publicada(pieza["imagenes"])
            fotos = [graph(f"{pagina}/photos", {"url": u, "published": "false", "access_token": tok_pag})["id"]
                     for u in pieza["imagenes"]]
            graph(f"{pagina}/feed", {"message": pieza["textos"]["facebook"], "access_token": tok_pag,
                                     **{f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(fotos)}})
            hechos.append("Facebook (fotos)")
        except Exception as e:
            errores.append(f"Facebook: {e}")
    if formato == "reel":
        try:
            _reel_facebook(pagina, tok_pag, pieza)
            hechos.append("Reel de Facebook")
        except Exception as e:
            errores.append(f"Reel de Facebook: {e}")
    if pieza.get("solo_facebook"):  # relanzar en Facebook algo que ya salió en Instagram
        return hechos, errores
    foto_ig = pieza.get("imagen_ig") and pieza.get("franja", IG_FRANJA_FOTO) == IG_FRANJA_FOTO
    if not ig_en_pausa(base) and (formato in ("reel", "carrusel") or (formato in ("enlace", "marca") and foto_ig)):
        if not ig:
            errores.append("Instagram: la página no tiene cuenta de Instagram conectada")
        else:
            try:
                hecho, aviso = _publicar_ig(ig, tok, pieza, base)
                hechos.append(hecho)
                if aviso:
                    errores.append(aviso)
            except Exception as e:
                errores.append(_error_ig(base, "Instagram", e))
    if pieza.get("imagen_historia"):
        _publicar_historias(pagina, tok_pag, ig, tok, pieza["imagen_historia"], hechos, errores, base)
    return hechos, errores


def _publicar_historias(pagina, tok_pag, ig, tok, imagen, hechos, errores, base=None):
    """Historia en Facebook (foto sin publicar + photo_stories) y en Instagram (STORIES). Sin sticker de enlace:
    la API no lo permite; la imagen dice "Link en el perfil"."""
    try:
        _esperar_publicada([imagen])
        foto = graph(f"{pagina}/photos", {"url": imagen, "published": "false", "access_token": tok_pag})["id"]
        graph(f"{pagina}/photo_stories", {"photo_id": foto, "access_token": tok_pag})
        hechos.append("Historia de Facebook")
    except Exception as e:
        errores.append(f"Historia de Facebook: {e}")
    if not ig or ig_en_pausa(base):
        return
    try:
        cid = graph(f"{ig}/media", {"image_url": imagen, "media_type": "STORIES", "access_token": tok})["id"]
        _esperar_ig(cid, tok)
        _publicar_contenedor(ig, cid, tok)
        hechos.append("Historia de Instagram")
    except Exception as e:
        errores.append(_error_ig(base, "Historia de Instagram", e))


# ---------- Aprobar y publicar por franja horaria ----------
FRANJA_HORA = {f: int(f) for f in FRANJAS}
MARGEN_MIN = 45  # GitHub arranca tarde: una corrida desde 45 min antes ya cuenta para su franja


def franja_actual(ahora):
    m = ahora.hour * 60 + ahora.minute
    vencidas = [f for f, h in FRANJA_HORA.items() if m >= h * 60 - MARGEN_MIN]
    return vencidas[-1] if vencidas else None


def _archivo_dia(base, fecha):
    return base / "redes" / fecha / "dia.json"


def marcar(base, dato):
    """Aplica un botón de Telegram: ok:<id>, no:<id> o todas:<fecha>. Lo ya publicado no se toca."""
    accion, _, cual = dato.partition(":")
    f = _archivo_dia(base, cual[:10])
    if not f.exists():
        return
    dia = json.loads(f.read_text(encoding="utf-8"))
    for p in dia["piezas"]:
        if accion == "todas" and p["estado"] == "pendiente":
            p["estado"] = "aprobada"
        elif p["id"] == cual and p["estado"] in ("pendiente", "aprobada"):
            p["estado"] = {"ok": "aprobada", "no": "rechazada"}.get(accion, p["estado"])
    f.write_text(json.dumps(dia, ensure_ascii=False, indent=1), encoding="utf-8")


def registrar_toques(base, updates, chat, webhook=None):
    """Deja en redes/<fecha>/registro.txt qué recibió cada corrida (03/12: unos toques del responsable nunca llegaron y no
    quedó rastro). Si hay webhook, otro programa se está llevando los toques."""
    if webhook is None:
        try:
            webhook = tg("getWebhookInfo").get("url") or ""
        except Exception as e:
            webhook = f"no se pudo ver ({e})"
    ahora = dt.datetime.now(PY)
    toques = [(u["callback_query"].get("data"), u["callback_query"].get("message", {}).get("chat", {}).get("id"))
              for u in updates if u.get("callback_query")]
    linea = (f"{ahora.isoformat(timespec='minutes')} aprobar: {len(updates)} mensajes, {len(toques)} toques "
             f"{[d for d, _ in toques]}" + (f", de otro chat: {sum(c != chat for _, c in toques)}" if chat else ", sin chat")
             + f", webhook: {webhook or 'ninguno'}")
    print(linea)
    f = base / "redes" / ahora.date().isoformat() / "registro.txt"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as g:
        g.write(linea + "\n")


def aprobar(base):
    updates = tg("getUpdates", {"timeout": 0, "allowed_updates": json.dumps(["message", "callback_query"])})
    chat = chat_aprobaciones(base, updates)
    registrar_toques(base, updates, chat)
    for u in updates:
        cb = u.get("callback_query")
        if not cb or not chat or cb.get("message", {}).get("chat", {}).get("id") != chat:
            continue
        try:
            tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text": "Recibido"})
        except Exception:
            pass  # el botón ya venció; igual se procesa
        try:
            tg("editMessageReplyMarkup", {"chat_id": chat, "message_id": cb["message"]["message_id"],
                                          "reply_markup": json.dumps({"inline_keyboard": []})})
        except Exception:
            pass
        marcar(base, cb.get("data") or "")
    if updates:
        tg("getUpdates", {"offset": updates[-1]["update_id"] + 1, "timeout": 0})
    if chat:
        publicar_franjas(base, chat, dt.datetime.now(PY))
        publicar_marca(base, chat, dt.datetime.now(PY))


# ---------- Pieza de marca: 2 por día, a las 7 y 19 (10/12; antes era cada 3 horas) ----------
MARCA_ID = "cuota"
# La del "Psst" es una imagen fija (marca_secreto*.jpg). 10/12: con Olfita; dirección nueva (m/olfita/) para que Facebook no muestre la imagen vieja guardada.
MARCA_SECRETO = ("olfita", "Psst… solo para cazadores de ofertas", "Precios de {n} tiendas, comparados")
MARCAS = [MARCA_SECRETO[0]]  # 07/12: se pidió que salga solo la del secreto
SECRETO_IG_HORA = 19  # la del secreto de las 19 h sale también como foto en Instagram
SECRETO_IG_DIA = 6  # solo los domingos (10/12): es siempre la misma imagen y todos los días parecía spam
MARCA_HORAS = (7, 19)  # horas de Paraguay en que sale (10/12: solo dos por día)
MARCA_TOLERANCIA_H = 4  # si GitHub arranca tarde, sale igual hasta 4 horas después (7 a 11 y 19 a 23)


def armar_marca(base, pag, info):
    """Dibuja la pieza de marca y su página m/cuota/ (se rehace con cada armado del día: cambia el n.º de tiendas)."""
    titulo, sub = FRASES_MARCA[0]
    pieza = {"id": MARCA_ID, "enlace": f"https://{info['sitio']}/m/{MARCA_ID}/",
             "marca": {"titulo": titulo, "sub": sub.format(n=info["tiendas"])}}
    carpeta = base / "m" / MARCA_ID
    carpeta.mkdir(parents=True, exist_ok=True)
    _guardar(pag.js("([t, s]) => __CHETEK_MARCA(t, s)", [titulo, pieza["marca"]["sub"]]), carpeta / "og.jpg")
    _pagina_marca(base, pieza, f"https://{info['sitio']}/m/{MARCA_ID}/og.jpg")
    sid, stit, ssub = MARCA_SECRETO
    carpeta = base / "m" / sid
    carpeta.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(AQUI / "marca_secreto.jpg", carpeta / "og.jpg")
    shutil.copyfile(AQUI / "marca_secreto_ig.jpg", carpeta / "ig.jpg")
    _pagina_marca(base, {"id": sid, "enlace": f"https://{info['sitio']}/m/{sid}/",
                         "marca": {"titulo": stit, "sub": ssub.format(n=info["tiendas"])}},
                  f"https://{info['sitio']}/m/{sid}/og.jpg")


def turno_marca(hora):
    """El horario de MARCA_HORAS que corresponde a esa hora (con tolerancia), o None si no toca."""
    return next((h for h in MARCA_HORAS if h <= hora <= h + MARCA_TOLERANCIA_H), None)


def marca_de_turno(base, turno):
    """La pieza de marca que toca en ese horario: se van turnando; si la de turno no está armada, la de la cuota."""
    mid = MARCAS[MARCA_HORAS.index(turno) % len(MARCAS)]
    return mid if (base / "m" / mid / "index.html").exists() else MARCA_ID


def publicar_marca(base, chat, ahora, publicar_fn=None):
    """Publica la pieza de marca una vez por cada horario de MARCA_HORAS. Telegram solo avisa si falla."""
    publicar_fn = publicar_fn or publicar_pieza
    turno = turno_marca(ahora.hour)
    if turno is None:
        return
    mid = marca_de_turno(base, turno)
    pagina = base / "m" / mid / "index.html"
    if not pagina.exists():
        return
    f = base / "redes" / "marca.json"
    hora = f"{ahora:%Y-%m-%d}T{turno:02d}"
    if f.exists() and json.loads(f.read_text(encoding="utf-8")).get("ultima") == hora:
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"ultima": hora}), encoding="utf-8")  # antes de publicar: nunca dos en el mismo horario
    titulo = FRASES_MARCA[0][0] if mid == MARCA_ID else MARCA_SECRETO[1]
    enlace = f"{SITIO}/m/{mid}/?h={ahora.strftime('%d%H')}"
    foto = "ig.jpg" if (base / "m" / mid / "ig.jpg").exists() else "og.jpg"  # la vertical ocupa más pantalla
    pieza = {"formato": "marca", "enlace": enlace, "imagen_fb": f"{SITIO}/m/{mid}/{foto}",
             "textos": {"facebook": f"{titulo} 👉 {enlace}"}}
    if mid != MARCA_ID and turno == SECRETO_IG_HORA and ahora.weekday() == SECRETO_IG_DIA:
        pieza["imagen_ig"] = f"{SITIO}/m/{mid}/ig.jpg"
        pieza["textos"]["instagram"] = ("🤫 Psst… solo para cazadores de ofertas.\n\nComparamos los precios de "
                                        "las principales tiendas de Paraguay, gratis.\n\n👉 Entrá a chetekcompara.com "
                                        "(link en la bio)\n\n#Paraguay #ofertas #precios #Asuncion")
    hechos, errores = publicar_fn(pieza, base)
    print(f"Marca {hora}: {hechos or errores}")
    if errores:
        aviso = f"⚠️ Pieza de marca de las {turno:02d}:00: no se pudo publicar."
        tg("sendMessage", {"chat_id": chat, "text": chr(10).join([aviso, *errores])})


def publicar_franjas(base, chat, ahora, publicar_fn=None):
    """Publica, una sola vez, las piezas de las franjas que ya llegaron. Desde el 04/12 no hace falta aprobar:
    sale todo lo que no esté rechazado (para frenar una pieza, Claude la marca "rechazada" en dia.json)."""
    publicar_fn = publicar_fn or publicar_pieza
    f = _archivo_dia(base, ahora.date().isoformat())
    franja = franja_actual(ahora)
    if not f.exists() or not franja:
        return
    dia = json.loads(f.read_text(encoding="utf-8"))
    for p in dia["piezas"]:
        if p["estado"] == "publicando":  # una corrida anterior se cortó a mitad: puede haber salido en alguna red
            p["estado"] = "revisar"
            f.write_text(json.dumps(dia, ensure_ascii=False, indent=1), encoding="utf-8")
            nombre = (p.get("producto") or {}).get("nombre") or (f"Marca: {p['marca']['titulo']}" if "marca" in p else "Carrusel de la semana")
            tg("sendMessage", {"chat_id": chat, "text": f"⚠️ {nombre}\nLa publicación se cortó a mitad de camino. "
                                                        "Revisá Facebook e Instagram: no la vuelvo a publicar para no repetirla."})
    for p in dia["piezas"]:
        if p["estado"] not in ("pendiente", "aprobada") or p["franja"] > franja:
            continue
        p["estado"] = "publicando"
        f.write_text(json.dumps(dia, ensure_ascii=False, indent=1), encoding="utf-8")
        hechos, errores = publicar_fn(p, base)
        p.update(estado="publicada" if hechos else "error", solo_facebook=False, publicado=p.get("publicado", []) + hechos, errores=errores,
                 cuando=ahora.isoformat(timespec="minutes"))
        f.write_text(json.dumps(dia, ensure_ascii=False, indent=1), encoding="utf-8")  # nunca dos veces
        nombre = (p.get("producto") or {}).get("nombre") or (f"Marca: {p['marca']['titulo']}" if "marca" in p else "Carrusel de la semana")
        msg = (f"✅ {nombre}\nPublicado en: {', '.join(hechos)}." if hechos else f"⚠️ {nombre}\nNo se pudo publicar.")
        if errores:
            msg += "\n\nProblemas:\n" + "\n".join(errores)
        tg("sendMessage", {"chat_id": chat, "text": msg})


# ---------- Resumen semanal con metas ----------
TAREAS = [  # una tarea gratis por semana para el responsable, que es lo que más hace crecer sin publicidad
    "Mandá el mensaje de socios a 50 páginas de Instagram de Paraguay que todavía no le escribiste, unas 7 por día (de todas las ciudades "
    "y rubros: ofertas, compra y venta, hogar, humor, noticias). Las que acepten, pasámelas y las invito solo.",
    "Pegá el texto 📤 de las piezas en 5 grupos grandes de compra y venta de Facebook distintos a los de la semana pasada.",
    "Subí el video de la semana a TikTok y a tu estado de WhatsApp, y pedí a 10 contactos que lo compartan.",
    "Respondé todos los comentarios y mensajes de la semana: el algoritmo muestra más lo que tiene conversación.",
]


# ---------- Métricas diarias (alcance e interacciones) ----------
METRICAS_DIAS = 60      # días de la cuenta que se guardan
METRICAS_PIEZAS = 30    # días de publicaciones que se siguen (cada día se vuelven a leer)


def _unix(dia):
    return int(dt.datetime.combine(dia, dt.time(0), PY).timestamp())


def _ultimo_valor(resp):
    """Último valor de cada métrica de una respuesta de insights: {nombre: número}."""
    out = {}
    for m in (resp or {}).get("data", []):
        vals = m.get("values") or []
        if vals:
            out[m["name"]] = vals[-1].get("value", 0)
    return out


def recolectar_metricas(base, ahora=None, cuentas=None, pedir=None):
    """Guarda en redes/metricas.json (rama datos) lo que Meta da de ayer en la cuenta y de cada publicación de
    las últimas semanas: alcance, clics, reacciones y comentarios. Si Meta no da un dato (por ejemplo, falta un
    permiso), queda anotado en "errores" en vez de frenar el agente."""
    g = pedir or graph
    ahora = ahora or dt.datetime.now(PY)
    hoy = ahora.date()
    ayer = hoy - dt.timedelta(days=1)
    pagina, tok_pag, ig, tok = cuentas or cuentas_meta()
    errores = []

    def intentar(nombre, fn):
        try:
            return fn()
        except Exception as e:
            errores.append(f"{nombre}: {str(e)[:200]}")
            return None

    ventana = f"since={_unix(ayer)}&until={_unix(hoy)}"
    fb = intentar("Facebook: seguidores", lambda: g(f"{pagina}?fields=followers_count,fan_count&access_token={tok_pag}")) or {}
    dia = {"facebook": {"seguidores": fb.get("followers_count") or fb.get("fan_count")}}
    ins = intentar("Facebook: alcance de la página", lambda: g(
        f"{pagina}/insights?metric=page_total_media_view_unique,page_post_engagements&period=day&{ventana}&access_token={tok_pag}"))
    if ins is not None:
        v = _ultimo_valor(ins)
        dia["facebook"].update(alcance=v.get("page_total_media_view_unique"), interacciones=v.get("page_post_engagements"))
    if ig:
        ci = intentar("Instagram: cuenta", lambda: g(f"{ig}?fields=followers_count&access_token={tok}")) or {}
        dia["instagram"] = {"seguidores": ci.get("followers_count")}
        ins = intentar("Instagram: alcance de la cuenta", lambda: g(
            f"{ig}/insights?metric=reach&period=day&{ventana}&access_token={tok}"))
        if ins is not None:
            dia["instagram"]["alcance"] = _ultimo_valor(ins).get("reach")

    # Publicaciones de Facebook de las últimas semanas (las páginas de producto y las de marca también son posts)
    piezas = {}
    desde = _unix(hoy - dt.timedelta(days=METRICAS_PIEZAS))
    posts = intentar("Facebook: publicaciones", lambda: g(
        f"{pagina}/posts?fields=id,created_time,message,shares,reactions.summary(true).limit(0),"
        f"comments.summary(true).limit(0)&limit=50&since={desde}&access_token={tok_pag}")) or {}
    for p in posts.get("data", []):
        pid = p["id"]
        fila = {"red": "facebook", "fecha": p.get("created_time", "")[:10],
                "texto": (p.get("message") or "").splitlines()[0][:80] if p.get("message") else "",
                "reacciones": (p.get("reactions") or {}).get("summary", {}).get("total_count", 0),
                "comentarios": (p.get("comments") or {}).get("summary", {}).get("total_count", 0),
                "compartidos": (p.get("shares") or {}).get("count", 0)}
        ins = intentar(f"Facebook: alcance de {pid}", lambda: g(
            f"{pid}/insights?metric=post_total_media_view_unique,post_clicks&access_token={tok_pag}"))
        if ins is not None:
            v = _ultimo_valor(ins)
            fila.update(alcance=v.get("post_total_media_view_unique"), clics=v.get("post_clicks"))
        piezas[f"facebook:{pid}"] = fila

    # Publicaciones de Instagram de las últimas semanas
    if ig:
        medios = intentar("Instagram: publicaciones", lambda: g(
            f"{ig}/media?fields=id,timestamp,caption,like_count,comments_count&limit=50&access_token={tok}")) or {}
        for m in medios.get("data", []):
            if (m.get("timestamp") or "")[:10] < (hoy - dt.timedelta(days=METRICAS_PIEZAS)).isoformat():
                continue
            fila = {"red": "instagram", "fecha": m["timestamp"][:10],
                    "texto": (m.get("caption") or "").splitlines()[0][:80] if m.get("caption") else "",
                    "reacciones": m.get("like_count", 0), "comentarios": m.get("comments_count", 0)}
            ins = intentar(f"Instagram: alcance de {m['id']}", lambda: g(
                f"{m['id']}/insights?metric=reach,saved,shares&access_token={tok}"))
            if ins is not None:
                v = _ultimo_valor(ins)
                fila.update(alcance=v.get("reach"), guardados=v.get("saved", 0), compartidos=v.get("shares", 0))
            piezas[f"instagram:{m['id']}"] = fila

    # Se guarda junto con lo anterior: se conservan los días y publicaciones que siguen dentro de la ventana
    f = base / "redes" / "metricas.json"
    datos = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"dias": {}, "piezas": {}}
    datos["dias"][ayer.isoformat()] = dia
    datos["piezas"].update(piezas)
    datos["dias"] = dict(sorted(datos["dias"].items())[-METRICAS_DIAS:])
    limite = (hoy - dt.timedelta(days=METRICAS_PIEZAS)).isoformat()
    datos["piezas"] = {k: v for k, v in datos["piezas"].items() if v.get("fecha", "") >= limite}
    datos["actualizada"] = ahora.isoformat(timespec="minutes")
    datos["errores"] = errores
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return datos


def lineas_alcance(base, hoy, dias=7):
    """Líneas del resumen semanal con el alcance de la semana y la publicación que más llegó. Vacío si no hay datos."""
    f = base / "redes" / "metricas.json"
    if not f.exists():
        return ["📈 Alcance: todavía no hay datos de Meta. Se empiezan a guardar desde la próxima corrida."]
    datos = json.loads(f.read_text(encoding="utf-8"))
    desde = (hoy - dt.timedelta(days=dias)).isoformat()
    semana = {k: v for k, v in datos.get("dias", {}).items() if desde <= k < hoy.isoformat()}
    lineas = []
    if semana:
        fb = sum((d.get("facebook") or {}).get("alcance") or 0 for d in semana.values())
        ig = sum((d.get("instagram") or {}).get("alcance") or 0 for d in semana.values())
        lineas.append(f"\n📈 Alcance de la semana: Facebook {fb} personas, Instagram {ig} (suma de cada día).")
    top = sorted((p for p in datos.get("piezas", {}).values() if p.get("fecha", "") >= desde and p.get("alcance")),
                 key=lambda p: -p["alcance"])[:3]
    if top:
        lineas.append("🏆 Lo que más llegó: " + " · ".join(
            f"{p['red'].capitalize()} \"{p.get('texto') or '(sin texto)'}\" {p['alcance']} personas" for p in top))
    if datos.get("errores"):
        lineas.append("⚠️ Meta no dio algunos datos: " + "; ".join(datos["errores"][:3])
                      + ". Si es un permiso, hay que pedirlo en la app de Meta.")
    return lineas


def contar_registros(regs, desde, hasta, categorias):
    """Registros de la semana por "Llegó desde" (ref) y por categoría del producto que miraba al registrarse."""
    origen, categoria = {}, {}
    for r in regs:
        if not desde <= r["fecha"] < hasta:
            continue
        o = (r.get("origen") or "directo").lower()
        origen[o] = origen.get(o, 0) + 1
        c = categorias.get(r.get("producto") or "", "sin producto")
        categoria[c] = categoria.get(c, 0) + 1
    return origen, categoria


def _categorias(base):
    """Nombre de producto → categoría, del reporte más reciente."""
    try:
        with open(base / "reporte" / "comparacion.csv", encoding="utf-8") as f:
            return {r["producto"]: r["categoria"] for r in csv.DictReader(f)}
    except OSError:
        return {}


def _registros():
    """Fechas y origen de cada registro, desde la planilla (Apps Script). None si todavía no está disponible."""
    cfg = (AQUI.parent / "web" / "config.js").read_text()
    url = cfg.split('REGISTRO_URL:', 1)[1].split('"')[1]
    r = _pedir(url + "?" + urllib.parse.urlencode({"clave": CLAVE_RESUMEN}), timeout=60)
    return r.get("registros") if r.get("estado") == "ok" else None


def _seguidores():
    pagina, tok_pag, ig, tok = cuentas_meta()
    fb = graph(f"{pagina}?fields=followers_count,fan_count&access_token={tok_pag}")
    n = {"facebook": fb.get("followers_count") or fb.get("fan_count") or 0}
    if ig:
        n["instagram"] = graph(f"{ig}?fields=followers_count&access_token={tok}").get("followers_count", 0)
    return n, ig, tok


def _mejor_pieza(ig, tok, desde):
    r = graph(f"{ig}/media?" + urllib.parse.urlencode(
        {"fields": "id,caption,like_count,comments_count,timestamp,permalink", "limit": 30, "access_token": tok}))
    mejor = None
    for m in r.get("data", []):
        if m.get("timestamp", "")[:10] < desde:
            continue
        m["alcance"] = None
        try:  # el alcance necesita el permiso instagram_manage_insights; si no está, se usan "me gusta" y comentarios
            ins = graph(f"{m['id']}/insights?metric=reach,saved,shares&access_token={tok}")
            v = {x["name"]: x["values"][0]["value"] for x in ins.get("data", [])}
            m["alcance"], m["guardados"], m["compartidos"] = v.get("reach"), v.get("saved", 0), v.get("shares", 0)
        except Exception:
            pass
        m["puntaje"] = (m["alcance"] or 0) + 10 * (m.get("guardados", 0) + m.get("compartidos", 0)) \
            + m.get("like_count", 0) + 3 * m.get("comments_count", 0)
        if not mejor or m["puntaje"] > mejor["puntaje"]:
            mejor = m
    return mejor


def _semaforo(hecho, meta, avance):
    """🟢 va en camino, 🟡 un poco atrás, 🔴 muy atrás, comparando con lo esperado a esta altura del mes."""
    esperado = meta * avance
    return "🟢" if hecho >= esperado * 0.9 else ("🟡" if hecho >= esperado * 0.6 else "🔴")


def resumen(base, chat=None):
    if chat is None:
        chat = chat_aprobaciones(base, tg("getUpdates", {"timeout": 0}))
    hoy = dt.datetime.now(PY).date()
    desde, antes = (hoy - dt.timedelta(days=7)).isoformat(), (hoy - dt.timedelta(days=14)).isoformat()
    mes = hoy.strftime("%Y-%m")
    import calendar
    dias_mes = calendar.monthrange(hoy.year, hoy.month)[1]
    avance = (hoy.day - 1) / dias_mes or 1 / dias_mes
    objetivos = json.loads((AQUI / "objetivos.json").read_text())
    meta = objetivos["meses"].get(mes, {})
    estado = leer_estado(base)
    lineas = [f"📊 Resumen semanal de Chetek ({(hoy - dt.timedelta(days=7)).strftime('%d/%m')} al {(hoy - dt.timedelta(days=1)).strftime('%d/%m')})"]

    # 1. Registros (la meta principal)
    try:
        regs = _registros()
    except Exception:
        regs = None
    if regs is None:
        lineas.append("\n👤 Registros: todavía no los puedo leer. Falta pegar el código nuevo en el Apps Script "
                      "de la planilla \"Chetek registros\" y publicar una versión nueva.")
    else:
        sem = [r for r in regs if desde <= r["fecha"] < hoy.isoformat()]
        prev = sum(antes <= r["fecha"] < desde for r in regs)
        del_mes = sum(r["fecha"].startswith(mes) for r in regs)
        origen, por_cat = contar_registros(regs, desde, hoy.isoformat(), _categorias(base))
        tend = "⬆️" if len(sem) > prev else ("⬇️" if len(sem) < prev else "➡️")
        lineas.append(f"\n👤 Registros nuevos: {len(sem)} esta semana {tend} (la anterior: {prev}). Total: {len(regs)}.")
        if meta.get("registros"):
            lineas.append(f"{_semaforo(del_mes, meta['registros'], avance)} Meta del mes: {del_mes} de {meta['registros']}.")
        if origen:
            lineas.append("De dónde llegaron: " + ", ".join(f"{k} {v}" for k, v in sorted(origen.items(), key=lambda x: -x[1])))
        if any(c != "sin producto" for c in por_cat):
            lineas.append("Qué miraban al registrarse: " + ", ".join(
                f"{k} {v}" for k, v in sorted(por_cat.items(), key=lambda x: -x[1])))

    # 2. Seguidores y mejor pieza
    try:
        seg, ig, tok = _seguidores()
        total = sum(seg.values())
        hist = estado.setdefault("seguidores", {})
        previo = hist.get(max(hist)) if hist else None
        hist[hoy.isoformat()] = seg
        for k in sorted(hist)[:-12]:
            del hist[k]
        crec = f" (+{total - sum(previo.values())} en la semana)" if previo else ""
        lineas.append(f"\n👥 Seguidores: {total}{crec}. Facebook {seg.get('facebook', 0)}, Instagram {seg.get('instagram', 0)}.")
        if meta.get("seguidores"):
            falta = meta["seguidores"] - total
            lineas.append(f"🎯 Meta a fin de mes: {meta['seguidores']}" + (f" (faltan {falta})." if falta > 0 else ". ¡Cumplida! 🎉"))
        if ig:
            m = _mejor_pieza(ig, tok, desde)
            if m:
                detalle = f"vista por {m['alcance']} personas" if m.get("alcance") else \
                    f"{m.get('like_count', 0)} me gusta y {m.get('comments_count', 0)} comentarios"
                lineas.append(f"\n🏆 La que mejor funcionó: \"{(m.get('caption') or '').splitlines()[0][:80]}\" "
                              f"({detalle}). {m.get('permalink', '')}")
    except Exception as e:
        lineas.append(f"\n👥 Seguidores: no los pude leer esta vez ({str(e)[:120]}).")

    # 2b. Alcance de Facebook e Instagram (lo junta recolectar_metricas cada día)
    try:
        lineas += lineas_alcance(base, hoy)
    except Exception as e:
        lineas.append(f"\n📈 Alcance: no lo pude leer ({str(e)[:120]}).")

    # 3. Constancia
    piezas = []
    for f in (base / "redes").glob("20*/dia.json"):
        if desde <= f.parent.name[:10] < hoy.isoformat():
            piezas += [p["estado"] for p in json.loads(f.read_text(encoding="utf-8"))["piezas"]]
    if piezas:
        ok = piezas.count("publicada")
        lineas.append(f"\n📅 Piezas: {ok} de {len(piezas)} publicadas"
                      + (f", {piezas.count('pendiente')} sin aprobar" if "pendiente" in piezas else "") + ". "
                      + ("🟢" if ok / len(piezas) >= objetivos.get("piezas_a_tiempo", 0.9) else "🟡 Aprobá todas las del día para no perder alcance."))

    # 4. Socios
    try:
        socios = json.loads((AQUI / "socios.json").read_text()).get("instagram", [])
    except (OSError, ValueError):
        socios = []
    lineas.append(f"\n🤝 Páginas socias: {len(socios)} de {objetivos.get('socios_activos', 3)}."
                  + ("" if len(socios) >= objetivos.get("socios_activos", 3) else " Cada socia que acepta pone a Chetek frente a sus seguidores."))

    semana = int(hoy.strftime("%W"))
    lineas.append(f"\n✅ Tarea de esta semana (gratis): {TAREAS[semana % len(TAREAS)]}")
    tg("sendMessage", {"chat_id": chat, "text": "\n".join(lineas), "disable_web_page_preview": "true"})
    guardar_estado(base, estado)
    print("Resumen semanal enviado.")


def diagnostico(carpeta, error):
    """Deja el motivo del fallo en redes/diagnostico.txt de la rama datos (los registros de Actions son privados)."""
    import traceback
    lineas = [dt.datetime.now(PY).isoformat(timespec="minutes"), traceback.format_exc()]
    for metodo in ("getMe", "getWebhookInfo"):
        try:
            r = tg(metodo)
            lineas.append(f"{metodo}: " + json.dumps({k: r.get(k) for k in ("username", "url", "pending_update_count",
                                                                                 "last_error_message")}))
        except Exception as e:
            lineas.append(f"{metodo}: {e}")
    lineas.append("TELEGRAM_CHAT_ID cargado: " + ("sí" if os.environ.get("TELEGRAM_CHAT_ID") else "no"))
    lineas.append("META_TOKEN cargado: " + ("sí" if os.environ.get("META_TOKEN") else "no"))
    (carpeta / "redes").mkdir(exist_ok=True)
    (carpeta / "redes" / "diagnostico.txt").write_text("\n".join(lineas))


if __name__ == "__main__":
    accion, carpeta = sys.argv[1], Path(sys.argv[2]).resolve()
    try:
        if accion == "generar":  # antes de armar las piezas; si falla, no frena el resto
            try:
                recolectar_metricas(carpeta)
            except Exception as e:
                print(f"Métricas de Meta no guardadas: {e}")
        {"generar": generar, "aprobar": aprobar, "resumen": resumen}[accion](carpeta)
    except BaseException as e:
        diagnostico(carpeta, e)
        raise
