"""Cliente HTTP respetuoso: identificado, con pausa entre pedidos y robots.txt."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlsplit

USER_AGENT = "Mozilla/5.0 (compatible; ChetekBot/0.1; comparador de precios Paraguay)"


class BloqueadoError(RuntimeError):
    """El sitio respondió con un desafío anti-bot o 403. No se intenta evadirlo."""


class Cliente:
    def __init__(self, pausa: float = 1.5, timeout: float = 30, reintentos: int = 2):
        self.pausa = pausa
        self.timeout = timeout
        self.reintentos = reintentos
        self._ultimo: dict[str, float] = {}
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
        return self._robots[base].can_fetch(USER_AGENT, url)

    def _esperar(self, host: str) -> None:
        espera = self._ultimo.get(host, 0) + self.pausa - time.monotonic()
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
                ultimo_error = e
            except (urllib.error.URLError, TimeoutError) as e:
                ultimo_error = e
            time.sleep(2 * (intento + 1))
        raise ultimo_error  # type: ignore[misc]

    def get(self, url: str) -> str:
        return self._get_raw(url).decode("utf-8", "replace")

    def get_json(self, url: str):
        return json.loads(self._get_raw(url, headers={"Accept": "application/json"}))

    def post_json(self, url: str, payload: dict):
        body = json.dumps(payload).encode()
        return json.loads(self._get_raw(url, data=body, headers={"Content-Type": "application/json"}))
