import io
import urllib.error

import pytest

from chetek import http


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def _cliente(monkeypatch, respuestas, **kw):
    llamadas = []

    def urlopen(req, timeout):
        llamadas.append(req.full_url)
        r = respuestas(req.full_url)
        if isinstance(r, Exception):
            raise r
        return _Resp(r)

    monkeypatch.setattr(http.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    return http.Cliente(**kw), llamadas


def test_respeta_crawl_delay(monkeypatch):
    c, _ = _cliente(monkeypatch, lambda u: b"User-agent: *\nCrawl-delay: 10\n" if u.endswith("robots.txt") else b"ok")
    c.get("https://t.com.py/a")
    assert c._pausa("t.com.py") >= 10 * 0.7


def test_tope_de_pedidos(monkeypatch):
    c, _ = _cliente(monkeypatch, lambda u: b"ok", max_pedidos=3)
    with pytest.raises(http.TopePedidosError):
        for i in range(5):
            c.get(f"https://t.com.py/{i}")


def test_429_frena_y_despues_se_detiene(monkeypatch):
    def resp(u):
        if u.endswith("robots.txt"):
            return b""
        return urllib.error.HTTPError(u, 429, "Too Many", {"Retry-After": "5"}, None)
    c, llamadas = _cliente(monkeypatch, resp, pausa=3)
    with pytest.raises(http.BloqueadoError):
        c.get("https://t.com.py/x")
    assert c.pausa > 3 and len([u for u in llamadas if u.endswith("/x")]) == 3
