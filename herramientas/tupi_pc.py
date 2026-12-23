"""Lee los precios de Tupi y de Mega Electrónicos desde la PC del proyecto y los sube a la rama `datos`
(tupi/precios.csv y megaelectronicos/precios.csv). Las dos a la vez: tarda lo que la más larga (Mega, unos 45 min).

Las dos le muestran el desafío de Cloudflare a GitHub, pero no a una PC de casa. Este programa lo corre una tarea de
Windows ("Chetek - precios Tupi", ver herramientas/instalar_tarea_tupi.ps1) martes y viernes a la mañana
(05:00). Si la PC estaba apagada, Windows lo corre apenas se prende. Si sale bien, la tarea pide rehacer la página con
estos precios. La recolección de las 00:01 usa la lectura anterior: la del viernes sirve para el martes.

Lee igual que el recolector de GitHub: mismo robot (ChetekBot), respeta robots.txt y va despacio (~3 s por página).
No se disfraza ni intenta pasar ningún desafío: si bloquean, no se sube nada
(para Tupi queda el botón del navegador).

Uso:  .venv\\Scripts\\python herramientas\\tupi_pc.py            (lee y sube)
      .venv\\Scripts\\python herramientas\\tupi_pc.py --sin-subir (solo lee y guarda data/tupi-precios.csv)
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from threading import Lock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from chetek.collectors import megaelectronicos, tupi  # noqa: E402
from chetek.http import Cliente  # noqa: E402
from chetek.tiendas import TIENDAS  # noqa: E402

CATEGORIAS = ["celulares", "televisores", "heladeras", "congeladores", "cocinas", "pequenos", "lavarropas", "aires", "motos", "sommiers", "muebles", "audio"]
LOG = RAIZ / "data" / "tupi-pc.log"
SUBIENDO = Lock()  # de a una: las dos usan el mismo git


def log(msg: str) -> None:
    linea = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(linea, flush=True)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(linea + "\n")


def git(*a: str, env: dict | None = None) -> str:
    return subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True, text=True, encoding="utf-8",
                          timeout=300, check=True, env=env).stdout.strip()


def subir(texto: str, n: int, destino: str = tupi.ARCHIVO_DATOS, nombre: str = "Tupi") -> None:
    """Agrega un commit a la rama `datos` con solo `destino` cambiado, sin tocar la carpeta de trabajo."""
    with tempfile.TemporaryDirectory() as tmp:
        archivo = Path(tmp) / "precios.csv"
        archivo.write_bytes(texto.encode("utf-8"))
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        for intento in range(1, 4):
            git("fetch", "--quiet", "origin", "datos")
            padre = git("rev-parse", "FETCH_HEAD")
            git("read-tree", padre, env=env)
            blob = git("hash-object", "-w", str(archivo))
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{destino}", env=env)
            arbol = git("write-tree", env=env)
            if arbol == git("rev-parse", f"{padre}^{{tree}}"):
                log(f"{nombre}: los precios son iguales a los que ya estaban subidos; no hace falta subir nada")
                return
            commit = git("commit-tree", arbol, "-p", padre, "-m", f"{nombre} desde la PC: {n} productos ({date.today()})")
            try:
                git("push", "--quiet", "origin", f"{commit}:refs/heads/datos")
                log(f"{nombre}: subido a la rama datos ({commit[:7]})")
                return
            except subprocess.CalledProcessError as e:
                log(f"no se pudo subir (intento {intento}): {e.stderr.strip()[:200]}")
                time.sleep(20)
        raise RuntimeError("no se pudo subir a la rama datos después de 3 intentos")


def leer_y_subir(tienda: str, lector, base: str, archivo: str, pausa: float, sin_subir: bool) -> bool:
    nombre = TIENDAS[tienda]["nombre"]
    log(f"leyendo {nombre}...")
    inicio = time.time()
    try:
        ofertas = list(lector.recolectar_sitio(Cliente(pausa=pausa), tienda, base, CATEGORIAS))
    except Exception as e:  # bloqueo o corte: una lectura a medias no se sube
        log(f"ERROR al leer {nombre}: {type(e).__name__}: {e}")
        return False
    log(f"{nombre}: {len(ofertas)} productos en {(time.time() - inicio) / 60:.0f} min")
    if not ofertas:
        log(f"ERROR: {nombre} no entregó productos (¿bloqueo?). No se sube nada.")
        return False

    texto = lector.a_texto(ofertas, date.today())
    local = RAIZ / "data" / f"{tienda}-precios.csv"
    local.write_bytes(texto.encode("utf-8"))
    if sin_subir:
        log(f"guardado en data/{local.name} (sin subir)")
        return True
    try:
        with SUBIENDO:
            subir(texto, len(ofertas), archivo, nombre)
    except Exception as e:
        log(f"ERROR al subir {nombre}: {type(e).__name__}: {e}")
        return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sin-subir", action="store_true", help="solo leer y guardar data/<tienda>-precios.csv")
    ap.add_argument("--pausa", type=float, default=3.0)
    args = ap.parse_args()

    # Las dos a la vez: son sitios distintos, así que cada uno recibe los pedidos igual de espaciados y tarda lo que la más larga
    with ThreadPoolExecutor() as hilos:
        listas = {t: hilos.submit(leer_y_subir, t, lector, TIENDAS[t]["base"], lector.ARCHIVO_DATOS, args.pausa, args.sin_subir)
                  for t, lector in (("tupi", tupi), ("megaelectronicos", megaelectronicos))}
    # Manda Tupi: si falla Mega Electrónicos queda anotado, y la página se rehace igual con su última lectura
    if not listas["tupi"].result():
        log("Tupi no quedó: se puede usar el botón del navegador.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
