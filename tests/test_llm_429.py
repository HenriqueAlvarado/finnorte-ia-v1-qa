"""Cliente LLM: qué hace ante un 429 (límite de cuota). Sin red: requests.post y time.sleep están simulados."""
from __future__ import annotations

import pytest

from finnorte import llm
from finnorte.config import Config


class _Resp:
    def __init__(self, status: int, cuerpo: dict | None = None, cabeceras: dict | None = None):
        self.status_code = status
        self._cuerpo = cuerpo if cuerpo is not None else {}
        self.headers = cabeceras or {}
        self.text = str(self._cuerpo)

    def json(self):
        return self._cuerpo


def _429(retry_delay: str | None = "7s", cuota: str = "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"):
    detalles = [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{"quotaId": cuota}]}]
    if retry_delay:
        detalles.append({"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": retry_delay})
    return _Resp(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "details": detalles}})


@pytest.fixture
def simulado(monkeypatch):
    """Devuelve (respuestas_por_dar, esperas_registradas, llamadas)."""
    cola: list[_Resp] = []
    esperas: list[float] = []
    llamadas: list[int] = []

    def post(url, timeout=None, **kw):
        llamadas.append(timeout)          # el timeout de cada intento queda registrado
        r = cola.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(llm.requests, "post", post)
    monkeypatch.setattr(llm.time, "sleep", lambda s: esperas.append(s))
    return cola, esperas, llamadas


def test_429_por_minuto_espera_lo_que_pide_el_servidor(simulado):
    cola, esperas, llamadas = simulado
    cola += [_429("7s"), _Resp(200, {"ok": True})]
    datos, intentos = llm._post("http://x", Config())
    assert datos == {"ok": True} and intentos == 2 and len(llamadas) == 2
    assert 7 <= esperas[0] <= 8          # 7 s pedidos + margen; antes eran ~1 s a ciegas


def test_429_la_espera_tiene_tope(simulado):
    cola, esperas, _ = simulado
    cola += [_429("600s"), _Resp(200, {"ok": True})]
    llm._post("http://x", Config(espera_max_s=20))
    assert esperas[0] == 20


def test_429_cuota_diaria_falla_sin_reintentar(simulado):
    cola, esperas, llamadas = simulado
    cola += [_429("30s", cuota="GenerateRequestsPerDayPerProjectPerModel-FreeTier")]
    with pytest.raises(llm.LLMError, match="cuota diaria"):
        llm._post("http://x", Config())
    assert len(llamadas) == 1 and esperas == []


def test_429_sin_detalles_usa_la_espera_exponencial(simulado):
    cola, esperas, _ = simulado
    cola += [_Resp(429, {}), _Resp(200, {"ok": True})]
    llm._post("http://x", Config())
    assert 2 <= esperas[0] < 3


def test_429_con_cabecera_retry_after(simulado):
    cola, esperas, _ = simulado
    cola += [_Resp(429, {}, {"Retry-After": "5"}), _Resp(200, {"ok": True})]
    llm._post("http://x", Config())
    assert 5 <= esperas[0] <= 6


def test_503_sigue_con_espera_exponencial(simulado):
    cola, esperas, _ = simulado
    cola += [_Resp(503, {}), _Resp(503, {}), _Resp(200, {"ok": True})]
    _, intentos = llm._post("http://x", Config())
    assert intentos == 3 and 2 <= esperas[0] < 3 and 4 <= esperas[1] < 5


def test_timeout_corto_al_principio_y_creciente_en_los_reintentos(simulado):
    cola, esperas, llamadas = simulado
    cola += [llm.requests.ReadTimeout("colgada"), llm.requests.ReadTimeout("colgada"), _Resp(200, {"ok": True})]
    _, intentos = llm._post("http://x", Config(timeout_s=20))
    assert intentos == 3 and llamadas == [20, 30, 40]
    assert Config().timeout_s <= 30        # el default ya no deja una llamada colgada 60 s


def test_embeddings_gemini_reintenta_ante_503(simulado, monkeypatch):
    from finnorte import embeddings
    cola, esperas, llamadas = simulado
    cola += [_Resp(503, {}), _Resp(200, {"embeddings": [{"values": [0.1, 0.2]}]})]
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    v = embeddings._gemini(["hola"])
    assert v.shape == (1, 2) and len(llamadas) == 2


def test_503_persistente_se_reintenta_cuatro_veces_con_espera_creciente(simulado):
    cola, esperas, llamadas = simulado
    cola += [_Resp(503, {})] * 4 + [_Resp(200, {"ok": True})]
    _, intentos = llm._post("http://x", Config())
    assert intentos == 5 and len(esperas) == 4
    assert [int(e) for e in esperas] == [2, 4, 8, 16]
