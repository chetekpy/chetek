"""Cliente HTTP respetuoso: identificado, con pausa entre pedidos y robots.txt.

- Se identifica siempre como ChetekBot (no se disfraza ni rota IPs).
- Pausa entre pedidos a la misma tienda (por defecto 3 s, con una variación de ±30 %),
  o el Crawl-delay del robots.txt si es mayor.
- Si la tienda pide frenar (429/503) espera lo que indique Retry-After; si insiste, se detiene.
- Tope de pedidos por tienda en cada corrida.
"""
from __future__ import annotations

import json
import random
import time
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlsplit

USER_AGENT = "Mozilla/5.0 (compatible; ChetekBot/0.1; comparador de precios Paraguay)"


class BloqueadoError(RuntimeError):
    """El sitio respondió con un desafío anti-bot o 403. No se intenta evadirlo."""


class TopePedidosError(RuntimeError):
    """Se alcanzó el máximo de pedidos a una tienda en esta corrida."""


class Cliente:
    def __init__(self, pausa: float = 3.0, timeout: float = 30, reintentos: int = 2,
                 max_pedidos: int | None = 2500, variacion: float = 0.3):
        self.pausa = pausa
        self.variacion = variacion
        self.timeout = timeout
        self.reintentos = reintentos
        self.max_pedidos = max_pedidos
        self.pedidos: dict[str, int] = {}
        self._ultimo: dict[str, float] = {}
        self._crawl_delay: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}

    def _permitido(self, url: str) -> bool:
        p = urlsplit(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                txt = self._get_raw(base + "/robots.txt", respetar=False).decode("utf-8", "replace")
                rp.parse(txt.splitlines())
            except Exception:
                rp.parse([])  # sin robots.txt: todo permitido
            self._robots[base] = rp
            demora = rp.crawl_delay(USER_AGENT) or rp.crawl_delay("*")
            if demora:
                self._crawl_delay[p.netloc] = float(demora)
        return self._robots[base].can_fetch(USER_AGENT, url)

    def _pausa(self, host: str) -> float:
        base = max(self.pausa, self._crawl_delay.get(host, 0))
        return base * random.uniform(1 - self.variacion, 1 + self.variacion)

    def _esperar(self, host: str) -> None:
        if self.max_pedidos is not None and self.pedidos.get(host, 0) >= self.max_pedidos:
            raise TopePedidosError(f"tope de {self.max_pedidos} pedidos a {host} en esta corrida")
        self.pedidos[host] = self.pedidos.get(host, 0) + 1
        espera = self._ultimo.get(host, 0) + self._pausa(host) - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        self._ultimo[host] = time.monotonic()

    def _get_raw(self, url: str, data: bytes | None = None, headers: dict | None = None,
                 respetar: bool = True) -> bytes:
        if respetar and data is None and not self._permitido(url):
            raise PermissionError(f"robots.txt no permite {url}")
        h = {"User-Agent": USER_AGENT, "Accept-Language": "es-PY,es;q=0.9"}
        h.update(headers or {})
        ultimo_error: Exception | None = None
        for intento in range(self.reintentos + 1):
            self._esperar(urlsplit(url).netloc)
            req = urllib.request.Request(url, data=data, headers=h)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code == 403 or e.headers.get("cf-mitigated"):
                    raise BloqueadoError(f"{url} respondió {e.code} (protección anti-bot)") from e
                if e.code in (404, 410):
                    raise
                if e.code in (429, 503):
                    # la tienda pide ir más despacio: esperar lo que indique y bajar el ritmo
                    if intento == self.reintentos:
                        raise BloqueadoError(f"{url} sigue respondiendo {e.code}; se detiene la recolección") from e
                    try:
                        retry = float(e.headers.get("Retry-After") or 0)
                    except ValueError:
                        retry = 0
                    self.pausa = min(self.pausa * 2, 30)
                    time.sleep(min(max(retry, 30 * (intento + 1)), 300))
                    continue
                ultimo_error = e
            except (urllib.error.URLError, TimeoutError) as e:
                ultimo_error = e
            time.sleep(2 * (intento + 1))
        raise ultimo_error  # type: ignore[misc]

    def get(self, url: str) -> str:
        return self._get_raw(url).decode("utf-8", "replace")

    def get_json(self, url: str, headers: dict | None = None):
        return json.loads(self._get_raw(url, headers={"Accept": "application/json", **(headers or {})}))

    def post_json(self, url: str, payload: dict):
        body = json.dumps(payload).encode()
        return json.loads(self._get_raw(url, data=body, headers={"Content-Type": "application/json"}))
