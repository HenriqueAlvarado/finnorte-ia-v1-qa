"""Servicio HTTP del producto (Laboratorio A3+A4).   uvicorn api.producto:app --reload   →  http://127.0.0.1:8000/docs

Archivo NUEVO del kit: no reemplaza tu api/main.py.
Base resuelta del laboratorio: el caso guía (src/finnorte/caso_guia/). Lo que completas tú:
  · Laboratorio y A3: las 5 funciones TODO(LAB) de api/auth.py
  · A3: tu endpoint POST /v1/<tu-variante> con su propio modelo de entrada, conectado a tu motor
  · A4: tus herramientas y tu ejecutor (ver _herramientas() y agente())

Endpoints
  GET  /salud                                estado, proveedor y modelo (sin token)
  POST /auth/registro   {"email","contrasena"} crea usuario (contraseña con hash y sal)
  POST /auth/login      {"email","contrasena"} → {"token", "tipo": "Bearer", "expira_en_s"}
  POST /v1/preguntas    {"pregunta"}          caso guía: respuesta con citas (requiere token)
  POST /v1/variante     {"entrada": {...}}    tu variante.sistema(); si aún no existe, motor DEMO (requiere token)
  POST /v1/agente       {"tarea"}             agente con herramientas; lo sensible queda PENDIENTE    ← A4
  POST /v1/agente/confirmar/{id} {"aprobar"}   confirmación humana con los datos exactos               ← A4

Todos los errores salen en problem+json (ing-07). Límite de solicitudes por usuario y por minuto.
"""
from __future__ import annotations

import os
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from api.auth import VIGENCIA_S, Autenticador, ErrorAuth, validar_token
from finnorte import agente_servicio, herramientas, llm, qa_herramientas, variante
from finnorte.caso_guia import asistente as caso_guia
from finnorte.caso_guia import motor_demo
from finnorte.caso_guia.herramientas import herramientas_caso_guia
from finnorte.config import RAIZ, config

app = FastAPI(title="FinNorte · Producto (servicio con token + Gemini + agente)", version="2.0")
auth = Autenticador(os.getenv("AUTH_DB", str(RAIZ / "bitacora" / "usuarios.db")))
_ventanas: dict[str, list[float]] = {}
LIMITE_POR_MINUTO = int(os.getenv("API_LIMITE", "30"))


# ───────────────────────────── errores problem+json (ing-07) ─────────────────────────────
def problema(status: int, title: str, detail: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, media_type="application/problem+json", headers=headers,
                        content={"type": f"https://docs.finnorte.mx/errores/{status}", "title": title,
                                 "status": status, "detail": detail, "trace_id": uuid.uuid4().hex[:12]})


class ErrorHTTP(Exception):
    def __init__(self, status, title, detail, headers: dict | None = None):
        self.status, self.title, self.detail, self.headers = status, title, detail, headers


@app.exception_handler(ErrorHTTP)
async def _manejar(_: Request, e: ErrorHTTP):
    return problema(e.status, e.title, e.detail, e.headers)


@app.exception_handler(RequestValidationError)
async def _validacion(_: Request, e: RequestValidationError):
    detalle = "; ".join(f"{'.'.join(str(x) for x in err['loc'][1:])}: {err['msg']}" for err in e.errors())[:300]
    return problema(422, "Entrada inválida", detalle)


@app.exception_handler(NotImplementedError)
async def _pendiente(_: Request, e: NotImplementedError):
    return problema(501, "Pieza pendiente", f"{e} · complétala siguiendo el manual del laboratorio")


TITULOS = {401: "No autorizado", 409: "Conflicto", 422: "Entrada inválida", 429: "Demasiadas solicitudes"}


def _de_auth(e: ErrorAuth) -> ErrorHTTP:
    # A3: el 429 del bloqueo lleva Retry-After (ing-07)
    headers = {"Retry-After": str(e.reintentar_s)} if e.reintentar_s else None
    return ErrorHTTP(e.status, TITULOS.get(e.status, "Error"), str(e), headers)


# ───────────────────────────── autenticación ─────────────────────────────
class Credenciales(BaseModel):
    email: str = Field(min_length=5, max_length=120)
    contrasena: str = Field(min_length=1, max_length=128)


@app.post("/auth/registro", status_code=201)
def registro(c: Credenciales):
    try:
        auth.registrar(c.email, c.contrasena)
    except ErrorAuth as e:
        raise _de_auth(e)
    return {"mensaje": "Registro exitoso"}


@app.post("/auth/login")
def login(c: Credenciales):
    try:
        return {"token": auth.login(c.email, c.contrasena), "tipo": "Bearer", "expira_en_s": VIGENCIA_S}
    except ErrorAuth as e:
        raise _de_auth(e)


_bearer = HTTPBearer(auto_error=False, description="Pega aquí SOLO el token de /auth/login (sin la palabra Bearer)")


def usuario_actual(cred: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> str:
    """Dependencia: exige 'Authorization: Bearer <token>' válido y aplica el límite por usuario.
    HTTPBearer hace que /docs muestre el botón Authorize (candado)."""
    if cred is None or cred.scheme.lower() != "bearer":
        raise ErrorHTTP(401, "No autorizado", "Falta la cabecera Authorization: Bearer <token>")
    try:
        usuario = validar_token(cred.credentials.strip())
    except ErrorAuth as e:
        raise _de_auth(e)
    ahora = time.time()
    ventana = [t for t in _ventanas.get(usuario, []) if ahora - t < 60]
    if len(ventana) >= LIMITE_POR_MINUTO:
        espera = int(60 - (ahora - ventana[0])) + 1
        raise ErrorHTTP(429, "Demasiadas solicitudes", f"Límite de {LIMITE_POR_MINUTO} por minuto",
                        {"Retry-After": str(espera)})
    _ventanas[usuario] = ventana + [ahora]
    return usuario


# ───────────────────────────── endpoints del producto ─────────────────────────────
@app.get("/salud")
def salud():
    c = config()
    return {"estado": "ok", "llm": f"{c.llm_proveedor}/{c.llm_modelo}", "embeddings": c.emb_proveedor,
            "variante": variante.VARIANTE, "caso_guia": "BM25 + agente de referencia"}


class Pregunta(BaseModel):
    pregunta: str = Field(min_length=3, max_length=500)


@app.post("/v1/preguntas")
def preguntar(p: Pregunta, usuario: str = Depends(usuario_actual)):
    try:
        out = caso_guia.responder(p.pregunta)
    except llm.LLMError as e:
        raise ErrorHTTP(503, "Proveedor del modelo no disponible", str(e)[:200])
    return {k: out[k] for k in ("respuesta", "fuentes", "abstuvo", "latencia_ms", "costo_usd")}


class EntradaVariante(BaseModel):
    entrada: dict = Field(description='La entrada de tu variante, p. ej. {"pregunta": "..."} o {"codigo": "..."}')


@app.post("/v1/variante")
def ejecutar_variante(e: EntradaVariante, usuario: str = Depends(usuario_actual)):
    """Llama a TU variante.sistema() (Avance 1). Si aún no existe, responde el motor DEMO ("motor": "demo").
    A3: crea además tu propio endpoint POST /v1/<tu-variante> con un modelo de entrada propio de tu variante."""
    try:
        try:
            out = variante.sistema(e.entrada)
        except NotImplementedError:
            out = motor_demo.sistema(e.entrada)
    except ValueError as err:
        raise ErrorHTTP(422, "Entrada inválida", str(err)[:200])
    except llm.LLMError as err:
        raise ErrorHTTP(503, "Proveedor del modelo no disponible", str(err)[:200])
    return out


# ───────────────────────────── A3 · endpoint de mi variante (v1-qa) ─────────────────────────────
class EntradaQA(BaseModel):
    """Solo el requisito (decisión de Luis). SEC-04: tipo, longitud y formato antes de usarlo."""
    requisito: str = Field(min_length=10, max_length=4000, pattern=r"^\s*RF\d+",
                           description='Debe empezar con RF y un número, p. ej. "RF12 · Transferencia SPEI\nRF12.4 …"')


@app.post("/v1/qa")
def ejecutar_qa(e: EntradaQA, usuario: str = Depends(usuario_actual)):
    """Genera casos de prueba Gherkin + revisión + pytest para un requisito, con fuentes del corpus.
    Protegido por token y por el límite de 30 por minuto de usuario_actual (decisión de Luis: ing-07 permite 100,
    pero cada solicitud gasta ~4.5 llamadas a Gemini). Solo pasa {"requisito": …} a sistema(): nunca "archivo"."""
    try:
        out = variante.sistema({"requisito": e.requisito})
    except ValueError as err:
        raise ErrorHTTP(422, "Entrada inválida", str(err)[:200])
    except llm.LLMError:
        # El detalle del proveedor no se muestra (SEC-05); el cliente sabe cuándo reintentar (ing-07)
        raise ErrorHTTP(503, "Modelo no disponible", "El proveedor del modelo no respondió; intenta de nuevo en un minuto",
                        {"Retry-After": "60"})
    # A4: el validador de lógica tradicional corre en CADA respuesta (decisión de Luis: se muestra y se marca, no bloquea)
    out["validador"] = qa_herramientas.validar_qa(out, e.requisito)
    # A4: el pytest generado queda en el sandbox para que el agente pueda correrlo (con confirmación)
    pytest_ = (out.get("artefacto") or {}).get("pytest") or {}
    try:
        if pytest_.get("codigo_pytest"):
            out["pytest_guardado"] = qa_herramientas.guardar_pytest(str(pytest_.get("nombre_archivo", "")),
                                                                    str(pytest_["codigo_pytest"]))
    except ValueError as err:
        out["pytest_guardado"] = None
        out["validador"]["revisiones"].append({"regla": "nombre del pytest", "ok": False, "detalle": str(err)[:120]})
        out["validador"]["ok"] = False
    return out


class Tarea(BaseModel):
    tarea: str = Field(min_length=5, max_length=800)


class Decision(BaseModel):
    aprobar: bool


def _herramientas():
    return qa_herramientas.herramientas_v1qa()      # A4: listar_pytest (lectura) y ejecutar_pytest (sensible)


@app.post("/v1/agente")
def agente(t: Tarea, usuario: str = Depends(usuario_actual)):
    try:
        # A4: agente_servicio.iniciar(t.tarea, usuario, _herramientas(), ejecutor=herramientas.ejecutar_agente, validador=tu_validador)
        return agente_servicio.iniciar(t.tarea, usuario, _herramientas(), max_pasos=5,
                                       ejecutor=herramientas.ejecutar_agente, validador=qa_herramientas.validar_plan_v1qa)
    except llm.LLMError as e:
        raise ErrorHTTP(503, "Proveedor del modelo no disponible", str(e)[:200])


@app.post("/v1/agente/confirmar/{id_}")
def confirmar(id_: str, d: Decision, usuario: str = Depends(usuario_actual)):
    try:
        return agente_servicio.resolver(id_, usuario, d.aprobar, _herramientas())
    except KeyError as e:
        raise ErrorHTTP(404, "Acción no encontrada", str(e))
