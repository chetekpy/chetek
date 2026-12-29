"""Si una tienda no se pudo leer, usa su última lectura buena para que no desaparezca de la web.

El 18/12/2026 GitHub no logró conectarse a Wilmar Center y la tienda quedó afuera de todas las categorías.
Se toma como fallida una lectura vacía o con menos del 30 % de los productos de la anterior. La lectura anterior sale
de los artefactos de GitHub (7 días) y queda en otra carpeta: entra en la comparación, pero no en el historial del día.

Uso (en GitHub):  python herramientas/completar_tiendas.py data previas
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chetek import db  # noqa: E402
from chetek.collectors import a_mano  # noqa: E402
from chetek.tiendas import TIENDAS  # noqa: E402

MINIMO = 0.3
DIAS = 7
REPO = os.environ.get("GITHUB_REPOSITORY", "chetekpy/chetek")


def contar(ruta: Path) -> int:
    if not ruta.exists():
        return 0
    con = db.conectar(str(ruta))
    try:
        return con.execute("SELECT COUNT(*) FROM ofertas").fetchone()[0]
    finally:
        con.close()


def artefactos(tienda: str) -> list[dict]:
    """Lecturas guardadas de la tienda, de la más nueva a la más vieja: [{id, created_at}]."""
    r = subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts?name=db-{tienda}&per_page=8"],
                       capture_output=True, check=True, timeout=60)
    desde = (datetime.now(timezone.utc) - timedelta(days=DIAS)).isoformat()
    hay = [a for a in json.loads(r.stdout)["artifacts"] if not a["expired"] and a["created_at"] >= desde]
    # GitHub los ordena por número, que no siempre sigue la hora: con Claro quedó primero la lectura vieja (29/12/2026)
    return sorted(hay, key=lambda a: a["created_at"], reverse=True)


def bajar(artefacto: dict, tienda: str, carpeta: Path) -> Path:
    r = subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts/{artefacto['id']}/zip"],
                       capture_output=True, check=True, timeout=120)
    z = carpeta / f"{artefacto['id']}.zip"
    z.write_bytes(r.stdout)
    destino = carpeta / f"{artefacto['id']}.db"
    with zipfile.ZipFile(z) as f:
        destino.write_bytes(f.read(f"{tienda}.db"))
    return destino


def completar(data: Path, previas: Path, tiendas, artefactos=artefactos, bajar=bajar) -> dict[str, str]:
    """Deja en `previas` la última lectura buena de cada tienda fallida. Devuelve {tienda: fecha de esa lectura}."""
    usadas = {}
    for t in tiendas:
        if a_mano.fecha(t):  # si está vencida tiene que desaparecer, no volver con la copia vieja
            continue
        actual = contar(data / f"{t}.db")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            try:
                for a in artefactos(t):
                    ruta = bajar(a, t, Path(tmp))
                    n = contar(ruta)
                    if n <= actual:  # la misma lectura de hoy u otra igual de mala
                        continue
                    if actual >= n * MINIMO:
                        break
                    previas.mkdir(parents=True, exist_ok=True)
                    (previas / f"{t}.db").write_bytes(ruta.read_bytes())
                    (data / f"{t}.db").unlink(missing_ok=True)
                    usadas[t] = a["created_at"][:10]
                    print(f"{t}: hoy {actual} productos; se usa la lectura del {usadas[t]} ({n})")
                    break
                else:
                    if not actual:
                        print(f"{t}: sin productos hoy ni en los últimos {DIAS} días")
            except Exception as e:  # sin esto la web sale igual, solo que sin la tienda
                print(f"{t}: no se pudo buscar la lectura anterior: {e}")
    if usadas:  # la web lo avisa al pie
        (previas / "atrasadas.json").write_text(json.dumps(usadas), encoding="utf-8")
    return usadas


if __name__ == "__main__":
    completar(Path(sys.argv[1]), Path(sys.argv[2]), TIENDAS)
