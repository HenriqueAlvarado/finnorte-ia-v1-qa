"""Adaptador multi-proveedor para LLM: una sola función, `generar`, sin importar el proveedor.

    from finnorte.llm import generar
    r = generar("Resume este texto…", sistema="Eres…", json=True)
    r.texto, r.datos (si json=True), r.tokens_entrada, r.costo_usd, r.latencia_ms

Proveedores: gemini, groq, ollama y fake (sin red: para pruebas, CI y clase sin internet).
Cambiar de proveedor = cambiar LLM_PROVIDER en .env. Tu lógica no se toca (patrón adaptador, T13).

Plan B (Entrega final, ARQUITECTURA_Y_COSTO.md §4):
  · LLM_RESPALDO=groq (o ollama; lista separada por comas): si el principal falla, `generar` intenta el respaldo.
    LLM_RESPALDO_MODELO fija el modelo del primer respaldo (p. ej. openai/gpt-oss-120b en Groq).
  · Enfriamiento: si el principal falla por llave, red o cuota diaria, se salta durante LLM_ENFRIAMIENTO_S
    (60 s por defecto) para que las siguientes solicitudes no esperen otra vez todos los reintentos.
  · LLMError.tipo dice qué pasó (credenciales, red, cuota, proveedor) para que el servicio dé un mensaje útil.
"""
from __future__ import annotations

import contextlib
import contextvars
import json as _json
import os
import random
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import requests

from . import trazas
from .config import MODELOS_POR_DEFECTO, PRECIOS, Config, config

ERRORES_REINTENTABLES = {408, 429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    """Falla del proveedor que no se resolvió con reintentos.

    tipo: credenciales (llave inválida o ausente) · red (sin conexión) · cuota (429) · proveedor (5xx, respuesta vacía)."""

    def __init__(self, mensaje: str, tipo: str = "proveedor", proveedor: str = ""):
        super().__init__(mensaje)
        self.tipo = tipo
        self.proveedor = proveedor


# Tipos de falla que no se arreglan en segundos: el proveedor se salta durante el enfriamiento.
_TIPOS_PERSISTENTES = {"credenciales", "red", "cuota_diaria"}
_CAIDO_HASTA: dict[str, tuple[float, str]] = {}   # proveedor → (hasta cuándo, tipo de falla)
_USADOS: contextvars.ContextVar[list[dict] | None] = contextvars.ContextVar("llm_usados", default=None)


def _enfriamiento_s() -> float:
    return float(os.getenv("LLM_ENFRIAMIENTO_S", "60"))


def respaldos() -> list[str]:
    """Proveedores de respaldo configurados en LLM_RESPALDO (en orden)."""
    return [p.strip().lower() for p in os.getenv("LLM_RESPALDO", "").split(",") if p.strip()]


def estado_plan_b() -> dict:
    """Para /salud: qué respaldo hay y qué proveedor está en enfriamiento (y cuántos segundos le quedan)."""
    ahora = time.time()
    return {"respaldo": respaldos() or None,
            "en_enfriamiento": {p: round(h - ahora) for p, (h, _t) in _CAIDO_HASTA.items() if h > ahora}}


@contextlib.contextmanager
def registro_proveedores():
    """Junta qué proveedor respondió cada llamada dentro del bloque (la API lo usa para avisar del modo degradado)."""
    usados: list[dict] = []
    token = _USADOS.set(usados)
    try:
        yield usados
    finally:
        _USADOS.reset(token)


@dataclass
class Respuesta:
    texto: str
    proveedor: str
    modelo: str
    tokens_entrada: int = 0
    tokens_salida: int = 0
    latencia_ms: float = 0.0
    intentos: int = 1
    datos: Any = None          # JSON ya interpretado cuando se pidió json=True
    extra: dict = field(default_factory=dict)

    @property
    def costo_usd(self) -> float:
        pin, pout = PRECIOS.get(self.proveedor, (0.0, 0.0))
        return (self.tokens_entrada * pin + self.tokens_salida * pout) / 1_000_000


# ───────────────────────────── utilidades ─────────────────────────────
def extraer_json(texto: str) -> Any:
    """Interpreta JSON aunque venga envuelto en ```json … ``` o con texto alrededor."""
    t = texto.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    try:
        return _json.loads(t)
    except _json.JSONDecodeError:
        ini = min([i for i in (t.find("{"), t.find("[")) if i >= 0], default=-1)
        fin = max(t.rfind("}"), t.rfind("]"))
        if ini >= 0 and fin > ini:
            return _json.loads(t[ini:fin + 1])
        raise


def _estimar_tokens(texto: str) -> int:
    return max(1, len(texto) // 4)


def _limite_429(r) -> tuple[float | None, bool]:
    """Qué pide el servidor ante un 429: (segundos de espera sugeridos, ¿la cuota es diaria?).

    Gemini manda `RetryInfo.retryDelay` ("23s") y, en `QuotaFailure`, el id de la cuota agotada
    (`...PerMinute...` o `...PerDay...`); otros proveedores mandan la cabecera Retry-After.
    Esperar lo que pide el servidor resuelve un límite por minuto; con uno diario reintentar no sirve."""
    espera: float | None = None
    diaria = False
    try:
        espera = float(r.headers.get("Retry-After", ""))
    except (TypeError, ValueError, AttributeError):
        pass
    try:
        for d in r.json().get("error", {}).get("details", []):
            if str(d.get("@type", "")).endswith("RetryInfo"):
                espera = float(str(d.get("retryDelay", "")).rstrip("s"))
            for v in d.get("violations", []):
                diaria = diaria or "PerDay" in str(v.get("quotaId", ""))
    except (ValueError, TypeError, AttributeError):
        pass
    return espera, diaria


def _post(url: str, cfg: Config, **kw) -> tuple[dict, int]:
    """POST con reintentos y espera exponencial con jitter (T9).

    Ante un 429 respeta la espera que pide el servidor (hasta `cfg.espera_max_s`) en vez de reintentar a
    ciegas en 1, 2 y 4 s: con una llave gratuita el límite por minuto no se libera tan rápido. Si la cuota
    agotada es la diaria, falla de inmediato."""
    ultimo = None
    for intento in range(1, cfg.reintentos + 2):
        # Espera 2, 4, 8, 16 s (+ jitter). Con 1, 2, 4 s un 503 «high demand» de Gemini seguía sin resolverse al
        # último reintento y el caso terminaba en errores_sistema (3 de 91 llamadas en la evaluación real 5).
        espera = (2 ** intento) + random.random() * 0.3
        try:
            # Timeout corto en el primer intento y más holgado en los siguientes: las llamadas normales tardan
            # 1-15 s, y una conexión colgada que esperaba 60 s (dos veces) daba casos de más de 120 s.
            r = requests.post(url, timeout=cfg.timeout_s * (1 + 0.5 * (intento - 1)), **kw)
            if r.status_code in ERRORES_REINTENTABLES:
                ultimo = LLMError(f"HTTP {r.status_code}: {r.text[:200]}",
                                  tipo="cuota" if r.status_code == 429 else "proveedor")
                if r.status_code == 429:
                    pedida, diaria = _limite_429(r)
                    if diaria:
                        raise LLMError(f"HTTP 429 (cuota diaria agotada): {r.text[:200]}", tipo="cuota_diaria")
                    if pedida is not None:
                        espera = max(espera, min(pedida + 0.5, cfg.espera_max_s))
            elif r.status_code >= 400:
                # 400 API_KEY_INVALID (Gemini), 401 y 403: la llave no sirve; reintentar no lo arregla.
                llave = r.status_code in (401, 403) or "API_KEY" in r.text or "api key" in r.text.lower()
                raise LLMError(f"HTTP {r.status_code}: {r.text[:300]}", tipo="credenciales" if llave else "proveedor")
            else:
                return r.json(), intento
        except requests.ConnectionError as e:
            # Sin red (DNS o conexión rechazada): falla al instante, así que basta con un reintento.
            # Con los 4 de siempre la persona esperaba ~30 s de pausas antes de ver el aviso.
            ultimo = LLMError(f"Red: {e}", tipo="red")
            if intento >= 2:
                break
        except requests.RequestException as e:
            ultimo = LLMError(f"Red: {e}", tipo="red")
        if intento <= cfg.reintentos:
            time.sleep(espera)
    raise ultimo or LLMError("Falla desconocida")


# ───────────────────────────── proveedores ─────────────────────────────
def _gemini(prompt, sistema, historial, json, temperatura, cfg: Config):
    if not cfg.gemini_key:
        raise LLMError("Falta GEMINI_API_KEY en .env", tipo="credenciales")
    contents = [{"role": "model" if h["rol"] != "user" else "user", "parts": [{"text": h["texto"]}]} for h in historial]
    contents.append({"role": "user", "parts": [{"text": prompt}]})
    body: dict = {"contents": contents, "generationConfig": {"temperature": temperatura}}
    if sistema:
        body["systemInstruction"] = {"parts": [{"text": sistema}]}
    if json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg.llm_modelo}:generateContent"
    d, intentos = _post(url, cfg, json=body, headers={"x-goog-api-key": cfg.gemini_key})
    try:
        texto = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        motivo = d.get("promptFeedback", {}).get("blockReason") or d.get("candidates", [{}])[0].get("finishReason")
        raise LLMError(f"Respuesta vacía o bloqueada ({motivo})")
    u = d.get("usageMetadata", {})
    return texto, u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0), intentos


def _groq(prompt, sistema, historial, json, temperatura, cfg: Config):
    if not cfg.groq_key:
        raise LLMError("Falta GROQ_API_KEY en .env", tipo="credenciales")
    msgs = ([{"role": "system", "content": sistema}] if sistema else [])
    msgs += [{"role": "assistant" if h["rol"] != "user" else "user", "content": h["texto"]} for h in historial]
    msgs.append({"role": "user", "content": prompt})
    body: dict = {"model": cfg.llm_modelo, "messages": msgs, "temperature": temperatura}
    if json:
        body["response_format"] = {"type": "json_object"}
    d, intentos = _post("https://api.groq.com/openai/v1/chat/completions", cfg, json=body,
                        headers={"Authorization": f"Bearer {cfg.groq_key}"})
    u = d.get("usage", {})
    return d["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0), intentos


def _ollama(prompt, sistema, historial, json, temperatura, cfg: Config):
    msgs = ([{"role": "system", "content": sistema}] if sistema else [])
    msgs += [{"role": "assistant" if h["rol"] != "user" else "user", "content": h["texto"]} for h in historial]
    msgs.append({"role": "user", "content": prompt})
    body: dict = {"model": cfg.llm_modelo, "messages": msgs, "stream": False, "options": {"temperature": temperatura}}
    if json:
        body["format"] = "json"
    d, intentos = _post(f"{cfg.ollama_url}/api/chat", cfg, json=body)
    return d["message"]["content"], d.get("prompt_eval_count", 0), d.get("eval_count", 0), intentos


class _Fake:
    """Proveedor simulado y determinista.

    Por defecto: si se pide JSON, responde con el primer fragmento citado en el prompt
    (marcas [doc:ID]) para que un flujo RAG funcione de punta a punta sin red.
    En pruebas puedes reemplazar el comportamiento:  llm.fake.responder = lambda prompt, sistema: "..."
    """

    responder: Callable[[str, str], str] | None = None

    def __call__(self, prompt, sistema, historial, json, temperatura, cfg):
        if self.responder:
            texto = self.responder(prompt, sistema or "")
        elif json:
            ids = re.findall(r"\[doc:([\w\-./#]+)\]", prompt)
            frag = ""
            if ids:
                m = re.search(r"\[doc:" + re.escape(ids[0]) + r"\]\s*(.+)", prompt)
                frag = (m.group(1) if m else "")[:220]
            texto = _json.dumps({
                "respuesta": frag or "No encontré información suficiente en el contexto.",
                "fuentes": ids[:2],
                "abstuvo": not ids,
                "confianza": 0.7 if ids else 0.2,
            }, ensure_ascii=False)
        else:
            ultima = [l for l in prompt.strip().splitlines() if l.strip()][-1:] or [""]
            texto = f"[respuesta simulada] {ultima[0][:200]}"
        return texto, _estimar_tokens((sistema or "") + prompt), _estimar_tokens(texto), 1


fake = _Fake()
_PROVEEDORES = {"gemini": _gemini, "groq": _groq, "ollama": _ollama, "fake": fake}


# ───────────────────────────── API pública ─────────────────────────────
def generar(prompt: str, sistema: str | None = None, *, json: bool = False, temperatura: float = 0.2,
            historial: list[dict] | None = None, proveedor: str | None = None, modelo: str | None = None,
            etiqueta: str = "", registrar: bool = True) -> Respuesta:
    """Llama al modelo configurado y devuelve una `Respuesta` uniforme.

    historial: lista de {"rol": "user"|"model", "texto": "..."} (memoria de conversación, T9).
    etiqueta: nombre de la etapa o del experimento; aparece en la bitácora.
    Sin `proveedor` explícito aplica el plan B: si el principal falla, intenta los de LLM_RESPALDO en orden.
    """
    cfg = config()
    if proveedor:
        cfg.llm_proveedor = proveedor
        cfg.llm_modelo = modelo or ""
        cfg.__post_init__()
        return _generar_con(cfg, prompt, sistema, json, temperatura, historial, etiqueta, registrar)
    if modelo:
        cfg.llm_modelo = modelo
    cadena = [cfg] + [_config_respaldo(p, i) for i, p in enumerate(respaldos()) if p != cfg.llm_proveedor]
    primero: LLMError | None = None
    for i, c in enumerate(cadena):
        hasta, tipo = _CAIDO_HASTA.get(c.llm_proveedor, (0.0, ""))
        if hasta > time.time():
            # No se vuelve a esperar a un proveedor que acaba de fallar por llave, red o cuota diaria.
            primero = primero or LLMError(f"{c.llm_proveedor} en enfriamiento ({round(hasta - time.time())} s) "
                                          f"tras una falla de tipo {tipo}", tipo=tipo, proveedor=c.llm_proveedor)
            continue
        try:
            r = _generar_con(c, prompt, sistema, json, temperatura, historial, etiqueta, registrar, respaldo=i > 0)
        except LLMError as e:
            e.proveedor = c.llm_proveedor
            if e.tipo in _TIPOS_PERSISTENTES and _enfriamiento_s() > 0:
                _CAIDO_HASTA[c.llm_proveedor] = (time.time() + _enfriamiento_s(), e.tipo)
            primero = primero or e     # el mensaje para la persona describe la falla del principal
            continue
        usados = _USADOS.get()
        if usados is not None:
            usados.append({"proveedor": r.proveedor, "modelo": r.modelo, "respaldo": i > 0})
        return r
    raise primero or LLMError("Sin proveedor disponible")


def _config_respaldo(proveedor: str, orden: int) -> Config:
    c = config()
    c.llm_proveedor = proveedor
    c.llm_modelo = (os.getenv("LLM_RESPALDO_MODELO") if orden == 0 else None) or MODELOS_POR_DEFECTO.get(proveedor, "")
    return c


def _generar_con(cfg: Config, prompt, sistema, json, temperatura, historial, etiqueta, registrar,
                 respaldo: bool = False) -> Respuesta:
    fn = _PROVEEDORES.get(cfg.llm_proveedor)
    if fn is None:
        raise LLMError(f"Proveedor desconocido: {cfg.llm_proveedor}", tipo="credenciales")
    t0 = time.perf_counter()
    error = None
    try:
        texto, tin, tout, intentos = fn(prompt, sistema, historial or [], json, temperatura, cfg)
    except LLMError as e:
        error = str(e)
        if registrar:
            trazas.registrar("llm", etiqueta=etiqueta, proveedor=cfg.llm_proveedor, modelo=cfg.llm_modelo,
                             ok=False, error=error[:300], tipo_error=e.tipo, respaldo=respaldo,
                             latencia_ms=round((time.perf_counter() - t0) * 1000, 1))
        raise
    r = Respuesta(texto=texto, proveedor=cfg.llm_proveedor, modelo=cfg.llm_modelo, tokens_entrada=tin,
                  tokens_salida=tout, latencia_ms=round((time.perf_counter() - t0) * 1000, 1), intentos=intentos)
    if json:
        try:
            r.datos = extraer_json(texto)
        except ValueError:
            r.datos = None
    if registrar:
        trazas.registrar("llm", etiqueta=etiqueta, proveedor=r.proveedor, modelo=r.modelo, ok=True, respaldo=respaldo,
                         tokens_entrada=r.tokens_entrada, tokens_salida=r.tokens_salida, intentos=r.intentos,
                         latencia_ms=r.latencia_ms, costo_usd=round(r.costo_usd, 6), json_valido=(r.datos is not None) if json else None)
    return r
