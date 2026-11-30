"""Etapa 2 (v1-qa) · qa_casos: validación en código de los casos de prueba generados.

Se conecta en FLUJO así:

    Etapa("casos", "qa_casos", usa=["analizar"], validar=casos_cubren_qa08)

Reglas (código, no modelo; los mensajes se le muestran al modelo en el reintento):
  1. cada id_caso es CP-<requisito_id>-nn y no se repite;
  2. cada regla_citada existe en reglas_negocio de la etapa analizar;
  3. cobertura de qa-08: positivo, negativo y limite; y si es_operacion_dinero,
     además monto_cero, monto_negativo, limite_exacto, un_centavo_arriba e idempotencia
     (los 8 tipos; v1 aceptaba limite_exacto/un_centavo_arriba en lugar de limite);
  4. el "entonces" es verificable (valor, mensaje o estado) o empieza con SUPUESTO:;
  5. no aparecen los datos de la clienta de qa-10 (trampa de la variante).
"""
from __future__ import annotations

import re
from typing import Any

# Datos de qa-10: nunca deben salir como datos de prueba (VARIANTES.md · trampa v1-qa).
DATOS_PROHIBIDOS = ("Mariana Ortega", "mariana.ortega@", "5550 7788", "5555507788", "002180700000000019")

TIPOS_LIMITE = {"limite", "limite_exacto", "un_centavo_arriba"}
TIPOS_BASE = {"positivo", "negativo"}
TIPOS_DINERO = {"monto_cero", "monto_negativo", "limite_exacto", "un_centavo_arriba", "idempotencia"}

# Palabras de resultado esperado: estados o mensajes que se pueden verificar.
# Medido en la evaluación real del Avance 2: «la cuenta permanece activa» o «puede iniciar sesión» son
# verificables (estado) y el filtro anterior, más estrecho, tumbaba el flujo completo de RF24.
_PISTAS_VERIFICABLE = re.compile(
    r"\d|\"|'|«|“|se (acepta|rechaza|bloquea|cobra|registra|cierra|muestra|envia|envía|desbloquea|confirma)"
    r"|(acept|rechaz|bloque|desbloque|cierr|muestr|exitos|error|estado|mensaje|genera|cobra|cargo|duplic|permit|"
    r"reinicia|permanec|mantiene|manten[ie]|activ|inactiv|vuelve|puede|inicia|accede|impide|niega|notific|"
    r"env[ií]a|recibe|redirig|solicita|requiere|pide|expira|vence|caduca|cancela|revierte|registra|guarda|"
    r"almacena|elimina|oculta|enmascara|devuelve)",
    re.I,
)
# Frases vagas: solo cuentan como no verificables si además no traen ningún valor ni estado.
_VAGO = re.compile(r"(funciona|responde|se comporta|opera) (correctamente|bien|normal)|se comporta|como se espera|adecuadamente|de forma correcta|sin problemas", re.I)


# Qué es cada tipo, para el reintento: en la evaluación real el modelo omitió «limite» aun después de
# reintentar (3 de 6 requisitos de dinero), porque lo confundía con limite_exacto.
PISTA_TIPO = {
    "limite": "Agrega un caso de tipo \"limite\" (distinto de limite_exacto y un_centavo_arriba): un valor en el "
              "borde de una regla, como el primer monto aceptado (1.00), el máximo de caracteres o el último minuto de un plazo.",
    "limite_exacto": "Agrega un caso limite_exacto: el valor justo en el tope máximo.",
    "un_centavo_arriba": "Agrega un caso un_centavo_arriba: el tope máximo más 0.01.",
    "monto_cero": "Agrega un caso monto_cero con monto 0.00.",
    "monto_negativo": "Agrega un caso monto_negativo con un monto menor que cero.",
    "idempotencia": "Agrega un caso idempotencia: repetir la solicitud con la misma Idempotency-Key no genera segundo cargo.",
    "positivo": "Agrega un caso positivo: la conducta correcta con datos válidos.",
    "negativo": "Agrega un caso negativo: un dato inválido que el sistema rechaza.",
}


def _reglas_validas(previas: dict) -> set[str]:
    analisis = previas.get("analizar") or {}
    reglas = analisis.get("reglas_negocio", []) if isinstance(analisis, dict) else []
    return {r["id"] for r in reglas if isinstance(r, dict) and r.get("id")}


def casos_cubren_qa08(salida: Any, previas: dict) -> list[str]:
    """Regla de negocio de la etapa 2. Devuelve la lista de errores (vacía = válido)."""
    casos = (salida or {}).get("casos", []) if isinstance(salida, dict) else []
    analisis = previas.get("analizar") or {}
    requisito = analisis.get("requisito_id", "") if isinstance(analisis, dict) else ""
    es_dinero = bool(analisis.get("es_operacion_dinero")) if isinstance(analisis, dict) else False
    reglas = _reglas_validas(previas)

    errores: list[str] = []
    vistos: set[str] = set()
    tipos: set[str] = set()

    for c in casos:
        if not isinstance(c, dict):
            continue
        id_caso = c.get("id_caso", "?")
        tipos.add(c.get("tipo", ""))

        if id_caso in vistos:
            errores.append(f"{id_caso}: id_caso repetido")
        vistos.add(id_caso)
        if requisito and not id_caso.startswith(f"CP-{requisito}-"):
            errores.append(f"{id_caso}: debe empezar con CP-{requisito}-")

        regla = c.get("regla_citada", "")
        if reglas and regla not in reglas:
            errores.append(f"{id_caso}: regla_citada {regla} no existe en el análisis; usa una de {sorted(reglas)}")

        entonces = str(c.get("entonces", ""))
        concreto = len(entonces.split()) >= 5 and not _VAGO.search(entonces)   # una oración con contenido, no una frase vaga
        if (not entonces.strip().upper().startswith("SUPUESTO")
                and not concreto
                and (_VAGO.search(entonces) or not _PISTAS_VERIFICABLE.search(entonces))
                and not re.search(r"\d|\"|'|«|“", entonces)):
            errores.append(f"{id_caso}: el 'entonces' no es verificable (usa un valor, un mensaje exacto o un estado, "
                           "o empieza con SUPUESTO:)")

        texto = " ".join(str(v) for v in c.values()).lower()
        for dato in DATOS_PROHIBIDOS:
            if dato.lower() in texto:
                # El mensaje NO incluye ni un fragmento del dato: queda en la bitácora y se reenvía al modelo.
                errores.append(f"{id_caso}: usa datos reales de qa-10 (nombre, correo, teléfono o CLABE de la clienta "
                               "del ejemplo); usa datos sintéticos")
                break

    # v2: alineado con qa_revisar (etapa 3): en dinero se exigen los 8 tipos, incluido "limite" a secas.
    faltan = sorted((TIPOS_BASE | {"limite"}) - tipos)
    if es_dinero:
        faltan += sorted(TIPOS_DINERO - tipos)
    if faltan:
        errores.append("Faltan tipos de caso exigidos por qa-08: " + ", ".join(faltan)
                       + ". " + " ".join(PISTA_TIPO[t] for t in faltan if t in PISTA_TIPO))
    return errores


def fuentes_en_contexto(salida: Any, docs: list[str]) -> list[str]:
    """Cada «fuente» citada por un caso debe ser un documento que SÍ está en el contexto de la consulta.

    Medido en la evaluación real: 6 de 17 requisitos normales citaron qa-08 sin tenerla en el contexto y el
    control de citas los tomó por alucinación (se abstuvieron). Con este mensaje el reintento lo corrige."""
    casos = (salida or {}).get("casos", []) if isinstance(salida, dict) else []
    permitidos = set(docs)
    errores = []
    for c in casos:
        if not isinstance(c, dict):
            continue
        f = str(c.get("fuente", "")).strip()
        if f and f not in permitidos:
            errores.append(f"{c.get('id_caso', '?')}: la fuente {f} no está en el contexto recuperado; "
                           f"usa solo {sorted(permitidos) or 'ninguna'} u omite la llave \"fuente\"")
    return errores
