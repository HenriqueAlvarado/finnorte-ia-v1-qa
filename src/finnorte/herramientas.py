"""Agente con herramientas (T10): el modelo PROPONE una acción en JSON; tu código decide y la ejecuta.

Funciona igual con cualquier proveedor porque no depende del "function calling" nativo:
el modelo responde
  {"accion": "usar", "herramienta": "nombre", "argumentos": {...}, "razon": "..."}
o
  {"accion": "responder", "respuesta": "...", "fuentes": [...]}

Reglas que el código hace cumplir (no el modelo):
- Solo herramientas registradas; argumentos validados contra su esquema.
- Herramientas marcadas `sensible=True` requieren confirmación humana.
- Máximo de pasos para evitar bucles; todo queda en la bitácora.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable

import jsonschema

from . import llm, trazas


@dataclass
class Herramienta:
    nombre: str
    descripcion: str
    esquema: dict                      # JSON Schema de los argumentos
    funcion: Callable[..., Any]
    sensible: bool = False             # requiere confirmación humana


@dataclass
class Paso:
    n: int
    propuesta: dict
    resultado: Any = None
    estado: str = ""                   # ejecutada | rechazada | pendiente | invalida | repetida | falla | respuesta


@dataclass
class ResultadoAgente:
    respuesta: str
    fuentes: list
    pasos: list[Paso] = field(default_factory=list)
    terminado: bool = True


def _catalogo(herrs: dict[str, Herramienta]) -> str:
    return "\n".join(f"- {h.nombre}: {h.descripcion}. Argumentos (JSON Schema): {json.dumps(h.esquema, ensure_ascii=False)}"
                     + (" [SENSIBLE: requiere confirmación]" if h.sensible else "") for h in herrs.values())


SISTEMA_AGENTE = """Eres un asistente de ingeniería de FinNorte que resuelve tareas en pasos.
En cada turno devuelve SOLO un JSON con una de dos formas:
{{"accion": "usar", "herramienta": "<nombre>", "argumentos": {{...}}, "razon": "<por qué>"}}
{{"accion": "responder", "respuesta": "<respuesta final>", "fuentes": ["<id>", ...]}}
Herramientas disponibles:
{catalogo}
No inventes herramientas ni resultados. Si una herramienta falla, decide si reintentar o responder con lo que tienes."""


def ejecutar_agente(tarea: str, herramientas: list[Herramienta], confirmar: Callable[[Herramienta, dict], bool] | None = None,
                    max_pasos: int = 5, contexto: str = "") -> ResultadoAgente:
    herrs = {h.nombre: h for h in herramientas}
    sistema = SISTEMA_AGENTE.format(catalogo=_catalogo(herrs))
    historial: list[dict] = []
    pasos: list[Paso] = []
    mensaje = f"Tarea: {tarea}" + (f"\n\nContexto:\n{contexto}" if contexto else "")
    # A4 · implementación de Luis (decisiones: tope de 5 pasos; se detiene si repite la misma acción 2 veces seguidas)
    anterior = None
    for n in range(1, max_pasos + 1):
        try:
            r = llm.generar(mensaje, sistema, json=True, historial=historial, etiqueta=f"agente/paso{n}")
            propuesta = r.datos if isinstance(r.datos, dict) else {}
            texto = r.texto
        except llm.LLMError as e:
            pasos.append(Paso(n, {}, f"Falla del modelo: {e}", "invalida"))
            trazas.registrar("agente_paso", n=n, estado="falla_modelo", error=str(e)[:200])
            return ResultadoAgente("El modelo no respondió; se detuvo el agente.", [], pasos, terminado=False)
        historial += [{"rol": "user", "texto": mensaje}, {"rol": "model", "texto": texto}]

        if propuesta.get("accion") == "responder":
            pasos.append(Paso(n, propuesta, propuesta.get("respuesta", ""), "respuesta"))
            trazas.registrar("agente_paso", n=n, estado="respuesta")
            return ResultadoAgente(str(propuesta.get("respuesta", "")), list(propuesta.get("fuentes") or []), pasos)

        nombre, args = propuesta.get("herramienta"), propuesta.get("argumentos")

        h = herrs.get(nombre) if propuesta.get("accion") == "usar" else None
        if h is None:
            pasos.append(Paso(n, propuesta, "Acción o herramienta no válida", "invalida"))
            mensaje = f"Error: '{nombre}' no es una herramienta registrada. Usa solo: {', '.join(herrs)}."
            trazas.registrar("agente_paso", n=n, estado="invalida", herramienta=nombre)
            continue
        try:
            jsonschema.validate(args, h.esquema)
        except jsonschema.ValidationError as e:
            pasos.append(Paso(n, propuesta, f"Argumentos inválidos: {e.message}", "invalida"))
            mensaje = f"Error en los argumentos de {nombre}: {e.message}. Corrígelos."
            trazas.registrar("agente_paso", n=n, estado="invalida", herramienta=nombre)
            continue

        # Detector de repeticiones (sobre acciones válidas): la misma herramienta con los mismos argumentos
        # 2 veces seguidas detiene al agente. Las inválidas ya cuentan contra el tope de pasos.
        firma = json.dumps([nombre, args], sort_keys=True, ensure_ascii=False)
        if firma == anterior:
            pasos.append(Paso(n, propuesta, "Acción repetida; se detiene el agente", "repetida"))
            trazas.registrar("agente_paso", n=n, estado="repetida", herramienta=nombre)
            return ResultadoAgente("El agente repitió la misma acción y se detuvo.", [], pasos, terminado=False)
        anterior = firma

        if h.sensible:
            decision = confirmar(h, args) if confirmar else False
            if decision is None:      # servicio web: la decisión llega en otra solicitud
                pasos.append(Paso(n, propuesta, "Pendiente de confirmación", "pendiente"))
                trazas.registrar("agente_paso", n=n, estado="pendiente", herramienta=nombre, argumentos=args)
                return ResultadoAgente(f"La acción {nombre} {json.dumps(args, ensure_ascii=False)} "
                                       "espera tu confirmación.", [], pasos, terminado=False)
            if not decision:
                pasos.append(Paso(n, propuesta, "Rechazada por la persona; no se ejecutó", "rechazada"))
                trazas.registrar("agente_paso", n=n, estado="rechazada", herramienta=nombre, argumentos=args)
                mensaje = f"La persona RECHAZÓ ejecutar {nombre}. No lo intentes de nuevo; responde con lo que tienes."
                continue
        try:
            resultado = h.funcion(**args)
            estado = "ejecutada"
        except Exception as e:        # la falla de la herramienta se registra y se le devuelve al modelo
            resultado, estado = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}, "falla"
        pasos.append(Paso(n, propuesta, resultado, estado))
        trazas.registrar("agente_paso", n=n, estado=estado, herramienta=nombre, argumentos=args)
        mensaje = f"Resultado de {nombre}: {json.dumps(resultado, ensure_ascii=False, default=str)[:2000]}"

    return ResultadoAgente("Se alcanzó el tope de pasos sin una respuesta final.", [], pasos, terminado=False)
