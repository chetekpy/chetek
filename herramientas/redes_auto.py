"""Agente de redes de Chetek.

  python herramientas/redes_auto.py generar CARPETA_DATOS   # arma la pieza del día y la manda a Telegram
  python herramientas/redes_auto.py aprobar CARPETA_DATOS   # lee los botones de Telegram y publica en Facebook e Instagram

CARPETA_DATOS es la rama `datos` (la que sirve chetek.pages.dev). Las piezas se guardan en redes/<id>/
para que Facebook e Instagram puedan bajar las imágenes desde la página pública.

Variables de entorno: TELEGRAM_TOKEN, META_TOKEN y (opcional) TELEGRAM_CHAT_ID.
Si falta TELEGRAM_CHAT_ID, el primer chat que le escriba /start al bot queda como el de aprobaciones.
"""
import base64
import datetime as dt
import functools
import http.server
import json
import os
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

GRAPH = "https://graph.facebook.com/v21.0"
PY = dt.timezone(dt.timedelta(hours=-3))
ETIQUETAS = "#Paraguay #ofertas #ahorro #cuotas #electrodomesticos #celulares #Asuncion #Chetek"
DIAS_GUARDADO = 10


# ---------- HTTP ----------
def _pedir(url, datos=None, archivos=None, metodo=None, timeout=120):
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
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code}: {e.read().decode(errors='replace')[:500]}") from None


# ---------- Telegram ----------
def tg(metodo, datos=None, archivos=None):
    r = _pedir(f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/{metodo}", datos, archivos)
    if not r.get("ok"):
        raise RuntimeError(f"Telegram {metodo}: {r}")
    return r["result"]


def leer_estado(base):
    f = base / "redes" / "estado.json"
    return json.loads(f.read_text()) if f.exists() else {}


def guardar_estado(base, estado):
    (base / "redes").mkdir(exist_ok=True)
    (base / "redes" / "estado.json").write_text(json.dumps(estado, ensure_ascii=False, indent=1))


def chat_aprobaciones(base, updates):
    """Chat de Stefan: el secreto TELEGRAM_CHAT_ID o, si no está, el primero que le mandó /start al bot."""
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


def piezas_de_la_pagina(base):
    from playwright.sync_api import sync_playwright
    srv = _servidor(base)
    try:
        with sync_playwright() as p:
            nav = p.chromium.launch(channel=os.environ.get("CHETEK_NAVEGADOR", "chrome"))
            pag = nav.new_page()
            pag.goto(f"http://127.0.0.1:{srv.server_address[1]}/redes.html")
            pag.wait_for_function("window.__CHETEK_LISTO === true", timeout=60000)
            datos = pag.evaluate("window.__CHETEK_AUTO()")
            nav.close()
        return datos
    finally:
        srv.shutdown()


def _png(data_url, destino):
    destino.write_bytes(base64.b64decode(data_url.split(",", 1)[1]))


def _jpg(png, jpg):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(png), "-q:v", "2", str(jpg)], check=True)


def _video(pngs, destino, por=3.2):
    lista = destino.parent / "lista.txt"
    lista.write_text("".join(f"file '{p}'\nduration {por}\n" for p in pngs) + f"file '{pngs[-1]}'\n")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(destino)], check=True)
    lista.unlink()


def textos_una(o, sitio, fecha_linda, link_fb):
    cab = (f"🔥 {o['nombre']}: mismo producto, hasta {o['ahorro']} de diferencia entre "
           f"{o['tiendas']} tiendas de Paraguay.\n\n")
    pie = f"\n\nPrecios de las webs de cada tienda al {fecha_linda}; pueden cambiar, confirmá antes de comprar.\n\n{ETIQUETAS}"
    return {
        "instagram": cab + f"¿En cuál está más barato, al contado y en cuotas? 👉 Descubrilo gratis en {sitio} (link en la bio)" + pie,
        "facebook": cab + f"¿En cuál está más barato, al contado y en cuotas? 👉 Descubrilo gratis: {link_fb}" + pie,
    }


def limpiar_viejas(base):
    hoy = dt.datetime.now(PY).date()
    for d in (base / "redes").glob("20*"):
        try:
            if (hoy - dt.date.fromisoformat(d.name[:10])).days > DIAS_GUARDADO:
                shutil.rmtree(d)
        except ValueError:
            pass


def generar(base):
    updates = tg("getUpdates", {"timeout": 0})
    chat = chat_aprobaciones(base, updates)
    if not chat:
        hook = tg("getWebhookInfo").get("url")
        print(f"Mensajes recibidos por el bot: {len(updates)}. Webhook: {hook or 'ninguno'}.")
        sys.exit("Todavía no hay chat de aprobaciones: mandale /start al bot de Telegram y volvé a correrlo."
                 + (" El bot tiene un webhook (otro programa lee sus mensajes): hay que quitarlo." if hook else ""))
    a = piezas_de_la_pagina(base)
    estado = leer_estado(base)
    nueva_semana = estado.get("fecha_reporte") != a["fecha"]
    if nueva_semana:
        estado.update(fecha_reporte=a["fecha"], siguiente=0)
    hoy = dt.datetime.now(PY).date().isoformat()
    pid = hoy
    while (base / "redes" / pid).exists():
        pid = f"{hoy}-{uuid.uuid4().hex[:4]}"
    carpeta = base / "redes" / pid
    carpeta.mkdir(parents=True)
    url = f"https://{a['sitio']}/redes/{pid}"
    tmp = Path(tempfile.mkdtemp())

    if nueva_semana:
        # Carrusel (Instagram admite hasta 10: portada, 8 ofertas y cierre) + video vertical.
        elegidas = [0, *range(1, 9), len(a["carrusel"]) - 1]
        imagenes = []
        for n, i in enumerate(elegidas, 1):
            _png(a["carrusel"][i], tmp / f"{n}.png")
            _jpg(tmp / f"{n}.png", carpeta / f"{n:02d}.jpg")
            imagenes.append(f"{url}/{n:02d}.jpg")
        verts = []
        for i, d in enumerate(a["vertical"]):
            _png(d, tmp / f"v{i:02d}.png")
            verts.append(tmp / f"v{i:02d}.png")
        _video(verts, carpeta / "video.mp4")
        pieza = {"id": pid, "tipo": "carrusel", "imagenes": imagenes, "video": f"{url}/video.mp4",
                 "textos": a["textos"]}
        titulo = f"🗓 Pieza de la semana ({a['fechaLinda']}): carrusel + video"
    else:
        k = estado.get("siguiente", 0) % len(a["ofertas"])
        estado["siguiente"] = k + 1
        _png(a["carrusel"][k + 1], tmp / "1.png")
        _jpg(tmp / "1.png", carpeta / "01.jpg")
        pieza = {"id": pid, "tipo": "una", "imagenes": [f"{url}/01.jpg"], "video": None,
                 "textos": (a["textosUna"][k] if a.get("textosUna") else
                            textos_una(a["ofertas"][k], a["sitio"], a["fechaLinda"], f"https://{a['sitio']}/?ref=facebook"))}
        titulo = f"🔥 Oferta del día ({k + 1} de {len(a['ofertas'])}): {a['ofertas'][k]['nombre']}"

    pieza["estado"] = "pendiente"
    (carpeta / "pieza.json").write_text(json.dumps(pieza, ensure_ascii=False, indent=1))
    limpiar_viejas(base)
    guardar_estado(base, estado)

    # Vista previa en Telegram
    fotos = sorted(carpeta.glob("*.jpg"))
    if len(fotos) == 1:
        tg("sendPhoto", {"chat_id": chat}, {"photo": ("01.jpg", fotos[0].read_bytes(), "image/jpeg")})
    else:
        media = [{"type": "photo", "media": f"attach://f{i}"} for i in range(len(fotos))]
        tg("sendMediaGroup", {"chat_id": chat, "media": json.dumps(media)},
           {f"f{i}": (f.name, f.read_bytes(), "image/jpeg") for i, f in enumerate(fotos)})
    if pieza["video"]:
        tg("sendVideo", {"chat_id": chat, "caption": "🎬 Para TikTok y YouTube Shorts (se suben a mano). Texto:\n\n"
                         + a["textos"]["tiktok"]},
           {"video": ("chetek.mp4", (carpeta / "video.mp4").read_bytes(), "video/mp4")})
    tg("sendMessage", {
        "chat_id": chat,
        "text": f"{titulo}\n\nTexto de Instagram:\n\n{pieza['textos']['instagram']}\n\n"
                "¿La publico en Facebook e Instagram? Si la aprobás, sale en el próximo horario fuerte "
                "(12:00 o 19:30, cuando más gente mira las redes en Paraguay).",
        "reply_markup": json.dumps({"inline_keyboard": [[
            {"text": "✅ Aprobar", "callback_data": f"ok:{pid}"},
            {"text": "❌ Rechazar", "callback_data": f"no:{pid}"}]]}),
    })
    print(f"Pieza {pid} ({pieza['tipo']}) enviada a Telegram.")


# ---------- Publicar ----------
def graph(ruta, datos=None, metodo=None):
    return _pedir(f"{GRAPH}/{ruta}", datos, metodo=metodo)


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


def publicar(pieza):
    pagina, tok_pag, ig, tok = cuentas_meta()
    hechos, errores = [], []
    t = pieza["textos"]
    # Facebook
    try:
        if len(pieza["imagenes"]) == 1:
            graph(f"{pagina}/photos", {"url": pieza["imagenes"][0], "message": t["facebook"], "access_token": tok_pag})
        else:
            ids = [graph(f"{pagina}/photos", {"url": u, "published": "false", "access_token": tok_pag})["id"]
                   for u in pieza["imagenes"]]
            datos = {"message": t["facebook"], "access_token": tok_pag}
            for i, x in enumerate(ids):
                datos[f"attached_media[{i}]"] = json.dumps({"media_fbid": x})
            graph(f"{pagina}/feed", datos)
        hechos.append("Facebook")
    except Exception as e:
        errores.append(f"Facebook: {e}")
    if pieza.get("video"):
        try:
            graph(f"{pagina}/videos", {"file_url": pieza["video"], "description": t["facebook"], "access_token": tok_pag})
            hechos.append("video en Facebook")
        except Exception as e:
            errores.append(f"Video de Facebook: {e}")
    # Instagram
    if not ig:
        errores.append("Instagram: la página no tiene cuenta de Instagram conectada")
        return hechos, errores
    try:
        if len(pieza["imagenes"]) == 1:
            cid = graph(f"{ig}/media", {"image_url": pieza["imagenes"][0], "caption": t["instagram"], "access_token": tok})["id"]
        else:
            hijos = [graph(f"{ig}/media", {"image_url": u, "is_carousel_item": "true", "access_token": tok})["id"]
                     for u in pieza["imagenes"]]
            for h in hijos:
                _esperar_ig(h, tok)
            cid = graph(f"{ig}/media", {"media_type": "CAROUSEL", "children": ",".join(hijos),
                                        "caption": t["instagram"], "access_token": tok})["id"]
        _esperar_ig(cid, tok)
        graph(f"{ig}/media_publish", {"creation_id": cid, "access_token": tok})
        hechos.append("Instagram")
    except Exception as e:
        errores.append(f"Instagram: {e}")
    if pieza.get("video"):
        try:
            cid = graph(f"{ig}/media", {"media_type": "REELS", "video_url": pieza["video"], "caption": t["instagram"],
                                        "share_to_feed": "true", "access_token": tok})["id"]
            _esperar_ig(cid, tok, 600)
            graph(f"{ig}/media_publish", {"creation_id": cid, "access_token": tok})
            hechos.append("Reel de Instagram")
        except Exception as e:
            errores.append(f"Reel de Instagram: {e}")
    return hechos, errores


def aprobar(base):
    updates = tg("getUpdates", {"timeout": 0, "allowed_updates": json.dumps(["message", "callback_query"])})
    chat = chat_aprobaciones(base, updates)
    for u in updates:
        cb = u.get("callback_query")
        if not cb or not chat or cb.get("message", {}).get("chat", {}).get("id") != chat:
            continue
        accion, _, pid = (cb.get("data") or "").partition(":")
        f = base / "redes" / pid / "pieza.json"
        try:
            tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text": "Recibido"})
        except Exception:
            pass  # el botón ya venció; igual se procesa
        try:
            tg("editMessageReplyMarkup", {"chat_id": chat, "message_id": cb["message"]["message_id"],
                                          "reply_markup": json.dumps({"inline_keyboard": []})})
        except Exception:
            pass
        if not f.exists():
            continue
        pieza = json.loads(f.read_text())
        if pieza["estado"] != "pendiente":
            continue
        if accion == "no":
            pieza["estado"] = "rechazada"
            tg("sendMessage", {"chat_id": chat, "text": f"❌ Pieza {pid} descartada."})
        elif accion == "ok":
            hechos, errores = publicar(pieza)
            pieza.update(estado="publicada" if hechos else "error", publicado=hechos, errores=errores,
                         cuando=dt.datetime.now(PY).isoformat(timespec="minutes"))
            msg = f"✅ Publicado en: {', '.join(hechos)}." if hechos else "⚠️ No se pudo publicar."
            if errores:
                msg += "\n\nProblemas:\n" + "\n".join(errores)
            tg("sendMessage", {"chat_id": chat, "text": msg})
        f.write_text(json.dumps(pieza, ensure_ascii=False, indent=1))
    if updates:
        tg("getUpdates", {"offset": updates[-1]["update_id"] + 1, "timeout": 0})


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
        {"generar": generar, "aprobar": aprobar}[accion](carpeta)
    except BaseException as e:
        diagnostico(carpeta, e)
        raise
