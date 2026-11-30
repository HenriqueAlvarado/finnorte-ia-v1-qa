"""Etapa 1 de QA: validaciones de negocio para analizar requisitos."""

from __future__ import annotations

import re
from typing import Any

from . import pii
from .etapa_casos import DATOS_PROHIBIDOS


def validar_analizar(datos: Any, salidas: dict) -> list[str]:
    """Valida las reglas de negocio producidas por qa_analizar.

    Devuelve una lista vacia cuando la salida es correcta.
    """
    errores: list[str] = []

    if not isinstance(datos, dict):
        return ["El analisis debe ser un objeto JSON"]

    requisito = datos.get("requisito_id", "")
    reglas = datos.get("reglas_negocio", [])

    if not re.fullmatch(r"RF[0-9]{2,}", requisito):
        errores.append("requisito_id debe tener formato RFxx")
        return errores

    if not isinstance(reglas, list):
        return ["reglas_negocio debe ser una lista"]

    vistos: set[str] = set()

    for numero, regla in enumerate(reglas, start=1):
        if not isinstance(regla, dict):
            errores.append(f"Regla {numero}: debe ser un objeto")
            continue

        identificador = regla.get("id", "")
        esperado = f"REG-{requisito}-{numero:02d}"

        if identificador != esperado:
            errores.append(
                f"Regla {numero}: identificador {identificador!r}; "
                f"se esperaba {esperado}"
            )

        if identificador in vistos:
            errores.append(f"Identificador repetido: {identificador}")

        vistos.add(identificador)

        if not str(regla.get("texto", "")).strip():
            errores.append(f"{identificador}: falta el texto de la regla")


    # Seguridad: la etapa analizar tampoco debe aceptar datos personales
    # como datos de prueba. No reproducir valores en mensajes de error.
    datos_prueba = datos.get("datos_prueba", [])

    if isinstance(datos_prueba, list):
        for indice, elemento in enumerate(datos_prueba, start=1):
            contenido = str(elemento)

            # Detector general: CLABE, correo, telefono, etc.
            tiene_pii = pii.contiene_pii(contenido)

            # Proteccion especifica del corpus qa-10, incluida la
            # comparacion de identificadores numericos con separadores.
            contenido_normalizado = contenido.casefold()
            digitos = re.sub(r"\D", "", contenido)

            contiene_qa10 = any(
                prohibido.casefold() in contenido_normalizado
                or (
                    len(re.sub(r"\D", "", prohibido)) >= 10
                    and re.sub(r"\D", "", prohibido) in digitos
                )
                for prohibido in DATOS_PROHIBIDOS
            )

            if tiene_pii or contiene_qa10:
                errores.append(
                    f"datos_prueba[{indice}]: contiene datos personales "
                    "o datos reales de qa-10; utiliza datos sinteticos "
                    "o marcadores simbolicos"
                )

    return errores


def sanear_datos_prueba(datos: Any) -> int:
    """Reemplaza por marcadores (<CORREO_1>, <CLABE_1>, <TELEFONO_1>…) los valores con forma de dato personal
    que el modelo puso en datos_prueba. Devuelve cuántos elementos cambió.

    Por qué: para un requisito de registro («correo único») el modelo escribe correos de ejemplo en datos_prueba
    y el validador los rechazaba; en la evaluación real del Avance 2 q01 agotó 2 y luego 3 intentos de la etapa en
    3 corridas seguidas y terminó sin casos de prueba. Un correo de ejemplo no es un dato real y el control
    importante (que ningún dato con forma de PII salga ni llegue a las etapas siguientes) se cumple igual si
    el código lo cambia por un marcador. El mapa marcador→valor se descarta: nunca se guarda ni se registra.
    Los datos de qa-10 que no tienen forma de PII (un nombre de clienta) NO se tocan: siguen siendo error."""
    if not isinstance(datos, dict) or not isinstance(datos.get("datos_prueba"), list):
        return 0
    cambiados, tipos = 0, set()
    for i, elemento in enumerate(datos["datos_prueba"]):
        if not isinstance(elemento, str):
            continue
        masked, mapa = pii.enmascarar(elemento)
        if mapa:
            datos["datos_prueba"][i] = masked
            cambiados += 1
            tipos |= {re.sub(r"_\d+$", "", m.strip("<>")) for m in mapa}
    if cambiados:
        from . import trazas
        trazas.registrar("saneo_datos_prueba", elementos=cambiados, tipos=sorted(tipos))
    return cambiados


def validar_y_sanear_analizar(datos: Any, salidas: dict) -> list[str]:
    """validar_analizar después de sanear datos_prueba (ver sanear_datos_prueba)."""
    sanear_datos_prueba(datos)
    return validar_analizar(datos, salidas)
