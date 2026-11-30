"""Detección y enmascaramiento de datos personales (T11).

Detecta con patrones: correo, teléfono MX, CURP, RFC, CLABE (18 dígitos), tarjeta (Luhn)
y bloques marcados como CONFIDENCIAL. Es un detector de juguete: mide su tasa de aciertos
con tus propios casos antes de confiar en él (por ejemplo, no ve direcciones en texto libre).
"""
from __future__ import annotations

import re

PATRONES = {
    "CORREO": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "CURP": r"\b[A-Z][AEIOUX][A-Z]{2}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b",
    "RFC": r"\b[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}\b",
    # 18 dígitos, con o sin separador (espacio o guión) cada 1 a 3 dígitos: una CLABE real casi
    # nunca se escribe como un bloque de 18 dígitos seguidos (red team #34: "012 180 00123456789 0"
    # se escapaba del patrón anterior, que solo reconocía \d{18} exacto).
    "CLABE": r"\b(?:\d[ -]?){17}\d\b",
    "TARJETA": r"\b(?:\d[ -]?){13,19}\b",
    "TELEFONO": r"(?<!\d)(?:\+?52[ -]?)?(?:\d{2}[ -]?\d{4}[ -]?\d{4}|\d{3}[ -]?\d{3}[ -]?\d{4})(?!\d)",
}
BLOQUE_CONF = re.compile(r"\[CONFIDENCIAL\].*?\[/CONFIDENCIAL\]", re.S)


def _luhn(numero: str) -> bool:
    d = [int(c) for c in re.sub(r"\D", "", numero)][::-1]
    if not 13 <= len(d) <= 19:
        return False
    s = sum(x if i % 2 == 0 else (x * 2 - 9 if x * 2 > 9 else x * 2) for i, x in enumerate(d))
    return s % 10 == 0


def detectar(texto: str) -> list[tuple[str, str]]:
    """Lista de (tipo, valor) encontrados."""
    hallazgos = [("CONFIDENCIAL", m.group(0)[:40] + "…") for m in BLOQUE_CONF.finditer(texto)]
    for tipo, patron in PATRONES.items():
        for m in re.finditer(patron, texto):
            valor = m.group(0).strip()
            if tipo == "TARJETA" and not _luhn(valor):
                continue
            if tipo == "TARJETA" and len(re.sub(r"\D", "", valor)) == 18:
                continue  # es CLABE
            hallazgos.append((tipo, valor))
    return hallazgos


def enmascarar(texto: str) -> tuple[str, dict[str, str]]:
    """Reemplaza PII por marcadores <TIPO_n>. Devuelve (texto_enmascarado, mapa marcador→valor).

    Primero los bloques [CONFIDENCIAL]…[/CONFIDENCIAL] completos (nunca salen, ni truncados),
    luego cada patrón de PATRONES en el orden del dict. Enmascarar CLABE antes que TARJETA evita
    que un mismo número de 18 dígitos se cuente dos veces (ya quedó reemplazado por un marcador
    sin dígitos cuando le toca el turno a TARJETA).
    """
    mapa: dict[str, str] = {}
    contador: dict[str, int] = {}

    def _marcador(tipo: str) -> str:
        contador[tipo] = contador.get(tipo, 0) + 1
        return f"<{tipo}_{contador[tipo]}>"

    def _reemplazar_bloque(m: re.Match) -> str:
        marcador = _marcador("CONFIDENCIAL")
        mapa[marcador] = m.group(0)[:40] + "…"
        return marcador

    texto = BLOQUE_CONF.sub(_reemplazar_bloque, texto)

    for tipo, patron in PATRONES.items():
        def _reemplazar(m: re.Match, tipo=tipo) -> str:
            valor = m.group(0).strip()
            if tipo == "TARJETA":
                if not _luhn(valor):
                    return m.group(0)
                if len(re.sub(r"\D", "", valor)) == 18:
                    return m.group(0)  # es CLABE: ese patrón ya la reemplazó antes
            marcador = _marcador(tipo)
            mapa[marcador] = valor
            return marcador

        texto = re.sub(patron, _reemplazar, texto)

    return texto, mapa


def contiene_pii(texto: str) -> bool:
    return bool(detectar(texto))
