"""Entrega final · plan B por etapa (ARQUITECTURA_Y_COSTO.md §4). Sin red: todo simulado.

Modelo: respaldo (LLM_RESPALDO), enfriamiento del proveedor caído y tipo de falla para un mensaje útil.
Recuperación: búsqueda por palabras (BM25) cuando fallan los embeddings.
Herramienta: una excepción de ejecutar_pytest se devuelve como resultado fallido, no como error 500.
Servicio: el proveedor caído da un 503 diseñado (causa, Retry-After, qué no se hizo), nunca un 500.
"""
from __future__ import annotations

import json

import pytest
import requests

from finnorte import llm, variante
from finnorte.config import RAIZ


def _caido(tipo="credenciales"):
    llamadas = []

    def proveedor(*a, **k):
        llamadas.append(1)
        raise llm.LLMError("HTTP 400: API_KEY_INVALID", tipo=tipo)
    return proveedor, llamadas


@pytest.fixture
def gemini_caido(monkeypatch):
    fn, llamadas = _caido()
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setitem(llm._PROVEEDORES, "gemini", fn)
    return llamadas


# ───────────────────────────── modelo ─────────────────────────────
def test_sin_respaldo_la_falla_dice_su_tipo(gemini_caido):
    with pytest.raises(llm.LLMError) as e:
        llm.generar("hola")
    assert e.value.tipo == "credenciales" and e.value.proveedor == "gemini"


def test_con_respaldo_responde_el_respaldo_y_queda_registrado(gemini_caido, monkeypatch):
    monkeypatch.setenv("LLM_RESPALDO", "fake")
    with llm.registro_proveedores() as usados:
        r = llm.generar("hola")
    assert r.proveedor == "fake"
    assert usados == [{"proveedor": "fake", "modelo": "fake-1", "respaldo": True}]


def test_proveedor_caido_entra_en_enfriamiento_y_no_se_vuelve_a_esperar(gemini_caido, monkeypatch):
    monkeypatch.setenv("LLM_RESPALDO", "fake")
    llm.generar("uno")
    llm.generar("dos")
    assert len(gemini_caido) == 1                       # la segunda solicitud ya no tocó al principal
    assert "gemini" in llm.estado_plan_b()["en_enfriamiento"]


def test_un_503_suelto_no_activa_el_enfriamiento(monkeypatch):
    fn, llamadas = _caido(tipo="proveedor")
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setitem(llm._PROVEEDORES, "gemini", fn)
    for _ in range(2):
        with pytest.raises(llm.LLMError):
            llm.generar("x")
    assert len(llamadas) == 2 and not llm.estado_plan_b()["en_enfriamiento"]


def test_llave_invalida_falla_sin_reintentar(monkeypatch):
    class R:
        status_code, headers, text = 400, {}, '{"error": {"status": "INVALID_ARGUMENT", "details": [{"reason": "API_KEY_INVALID"}]}}'
    llamadas = []
    monkeypatch.setattr(llm.requests, "post", lambda *a, **k: llamadas.append(1) or R())
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    with pytest.raises(llm.LLMError) as e:
        llm._post("https://x", llm.config())
    assert e.value.tipo == "credenciales" and len(llamadas) == 1


def test_sin_red_solo_un_reintento(monkeypatch):
    llamadas, esperas = [], []

    def post(*a, **k):
        llamadas.append(1)
        raise requests.ConnectionError("getaddrinfo failed")
    monkeypatch.setattr(llm.requests, "post", post)
    monkeypatch.setattr(llm.time, "sleep", esperas.append)
    with pytest.raises(llm.LLMError) as e:
        llm._post("https://x", llm.config())
    assert e.value.tipo == "red" and len(llamadas) == 2 and len(esperas) == 1


# ───────────────────────────── recuperación ─────────────────────────────
def _casos():
    return {c["id"]: c for c in map(json.loads, (RAIZ / "evals" / "v1-qa.jsonl").read_text(encoding="utf-8").splitlines())}


@pytest.fixture
def embeddings_caidos(monkeypatch):
    def falla():
        raise llm.LLMError("HTTP 400: API_KEY_INVALID", tipo="credenciales")
    monkeypatch.setattr(variante, "indice", falla)


def test_sin_embeddings_busca_por_palabras(embeddings_caidos):
    res, modo = variante.recuperar(variante.leer_entrada(_casos()["q03"]["entrada"]), k=4)
    assert modo == "palabras" and res and res[0].puntaje >= variante.UMBRAL_PALABRAS


def test_modo_degradado_se_abstiene_fuera_de_dominio_y_lo_avisa(embeddings_caidos):
    out = variante.sistema(_casos()["q09"]["entrada"])
    assert out["abstuvo"] is True
    assert out["degradado"] and "palabras clave" in out["degradado"][0]


def test_modo_degradado_dentro_de_dominio_no_se_abstiene(embeddings_caidos):
    out = variante.sistema(_casos()["q03"]["entrada"])
    assert out["abstuvo"] is False and out["degradado"]


# ───────────────────────────── herramienta ─────────────────────────────
def test_herramienta_que_truena_devuelve_resultado_fallido():
    from finnorte import agente_servicio
    from finnorte.herramientas import Herramienta

    def truena(archivo):
        raise OSError("disco lleno")
    h = Herramienta("ejecutar_pytest", "x", {"type": "object"}, truena, sensible=True)
    p = agente_servicio.Pendiente(id="p1", usuario="u", herramienta="ejecutar_pytest",
                                  argumentos={"archivo": "test_rf01.py"})
    agente_servicio._PENDIENTES["p1"] = p
    r = agente_servicio.resolver("p1", "u", True, [h])
    assert r["estado"] == "ejecutada" and r["resultado"]["ok"] is False and "OSError" in r["resultado"]["error"]


# ───────────────────────────── servicio ─────────────────────────────
@pytest.fixture
def cliente(monkeypatch, tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    monkeypatch.setenv("TOKEN_SECRET", "x" * 40)
    import api.producto as m
    m.auth = m.Autenticador(str(tmp_path / "u.db"))
    m._ventanas.clear()
    c = TestClient(m.app)
    cred = {"email": "planb@finnorte.mx", "contrasena": "segura123"}
    c.post("/auth/registro", json=cred)
    c.headers["Authorization"] = "Bearer " + c.post("/auth/login", json=cred).json()["token"]
    return c


def test_ensayo_de_caida_da_503_util_y_no_500(cliente, gemini_caido, embeddings_caidos):
    r = cliente.post("/v1/qa", json={"requisito": "RF15 · Límite diario\nRF15.1 El sistema deberá rechazar transferencias que excedan el límite diario."})
    assert r.status_code == 503
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.headers["Retry-After"] == "60"
    body = r.json()
    assert body["causa"] == "credenciales" and body["trace_id"]
    assert "No se generó nada" in body["detail"] and "API_KEY" not in body["detail"]


def test_salud_muestra_el_plan_b(cliente, monkeypatch):
    monkeypatch.setenv("LLM_RESPALDO", "groq")
    assert cliente.get("/salud").json()["plan_b"]["respaldo"] == ["groq"]


def test_cuota_diaria_no_promete_reintentar_en_60_s():
    import api.producto as m
    err = m.no_disponible(llm.LLMError("HTTP 429 (cuota diaria agotada)", tipo="cuota_diaria", proveedor="gemini"),
                          "La generación de casos")
    assert "medianoche" in err.detail and "Intenta de nuevo en 60 s" not in err.detail
