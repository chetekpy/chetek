"""Base de datos del prototipo (SQLite). El esquema se traslada tal cual a PostgreSQL."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from .models import Oferta, PlanCuotas

ESQUEMA = """
CREATE TABLE IF NOT EXISTS ofertas (
    tienda TEXT NOT NULL,
    sku_tienda TEXT NOT NULL,
    titulo TEXT NOT NULL,
    url TEXT NOT NULL,
    marca TEXT,
    categoria_tienda TEXT,
    ean TEXT,
    imagen TEXT,
    en_stock INTEGER,
    precio_contado INTEGER NOT NULL,
    precio_lista INTEGER,
    planes_json TEXT NOT NULL DEFAULT '[]',
    nota_cuotas TEXT,
    visto_por_ultima_vez TEXT NOT NULL,
    aviso TEXT,
    PRIMARY KEY (tienda, sku_tienda)
);
CREATE TABLE IF NOT EXISTS historial_precios (
    tienda TEXT NOT NULL,
    sku_tienda TEXT NOT NULL,
    fecha TEXT NOT NULL,
    precio_contado INTEGER NOT NULL,
    planes_json TEXT NOT NULL,
    PRIMARY KEY (tienda, sku_tienda, fecha)
);
"""


def conectar(ruta: str = "data/chetek.db") -> sqlite3.Connection:
    con = sqlite3.connect(ruta)
    con.executescript(ESQUEMA)
    if "aviso" not in {c[1] for c in con.execute("PRAGMA table_info(ofertas)")}:  # lecturas guardadas antes del 23/12/2026
        con.execute("ALTER TABLE ofertas ADD COLUMN aviso TEXT")
    return con


def guardar(con: sqlite3.Connection, ofertas: list[Oferta]) -> None:
    ahora = datetime.now(timezone.utc)
    hoy = ahora.date().isoformat()
    for o in ofertas:
        planes = json.dumps([[p.n_cuotas, p.monto_cuota, p.tipo] for p in o.planes])
        con.execute(
            """INSERT INTO ofertas VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(tienda, sku_tienda) DO UPDATE SET
                 titulo=excluded.titulo, url=excluded.url, marca=excluded.marca,
                 categoria_tienda=excluded.categoria_tienda, ean=excluded.ean, imagen=excluded.imagen,
                 en_stock=excluded.en_stock, precio_contado=excluded.precio_contado,
                 precio_lista=excluded.precio_lista, planes_json=excluded.planes_json,
                 nota_cuotas=excluded.nota_cuotas, visto_por_ultima_vez=excluded.visto_por_ultima_vez, aviso=excluded.aviso""",
            (o.tienda, o.sku_tienda, o.titulo, o.url, o.marca, o.categoria_tienda, o.ean, o.imagen,
             None if o.en_stock is None else int(o.en_stock), o.precio_contado, o.precio_lista,
             planes, o.nota_cuotas, ahora.isoformat(), o.aviso),
        )
        con.execute("INSERT OR REPLACE INTO historial_precios VALUES (?,?,?,?,?)",
                    (o.tienda, o.sku_tienda, hoy, o.precio_contado, planes))
    con.commit()


def cargar(con: sqlite3.Connection, tiendas: list[str] | None = None) -> list[Oferta]:
    q = "SELECT tienda, sku_tienda, titulo, url, precio_contado, precio_lista, marca, categoria_tienda, ean, en_stock, imagen, planes_json, nota_cuotas, aviso FROM ofertas"
    args: list = []
    if tiendas:
        q += f" WHERE tienda IN ({','.join('?' * len(tiendas))})"
        args = tiendas
    out = []
    for r in con.execute(q, args):
        planes = [PlanCuotas(n, m, t) for n, m, t in json.loads(r[11])]
        out.append(Oferta(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8],
                          None if r[9] is None else bool(r[9]), r[10], planes, r[12], r[13]))
    return out
