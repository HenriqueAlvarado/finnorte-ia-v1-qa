"""A3 · Versión 3 · MANTENIBILIDAD.

Qué cambió: devuelve un resultado tipado (`Sesion`) o lanza `ErrorCredenciales` (decisión de Luis: Enum + excepción);
constantes con nombre, type hints, docstrings y la verificación separada en una dependencia que se inyecta.
Por qué: el original devuelve cadenas ("access granted", "user not found " con espacio) que quien llama tiene que
comparar a mano; un typo o el espacio rompen el flujo en silencio. Con tipos, el error es visible y probable.

Matriz problema → versión → evidencia
| Problema del original                     | Cómo lo resuelve                                   | Evidencia                       |
|-------------------------------------------|----------------------------------------------------|---------------------------------|
| Devuelve textos que hay que comparar      | Devuelve `Sesion` o lanza `ErrorCredenciales`      | test_devuelve_sesion_tipada     |
| "user not found " con espacio             | Ya no hay cadenas de control; el motivo es un Enum | `Motivo` · test_motivo_es_enum  |
| Lógica y datos mezclados (admin/1234)     | `RepositorioUsuarios` (Protocol) inyectado          | test_repositorio_inyectado      |
| Sin tipos ni documentación                | type hints, docstrings, constantes con nombre      | este archivo                    |
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class Motivo(Enum):
    CREDENCIALES = "credenciales"     # usuario inexistente o contraseña incorrecta: a propósito el mismo motivo


class ErrorCredenciales(Exception):
    def __init__(self, motivo: Motivo = Motivo.CREDENCIALES):
        super().__init__("Usuario o contraseña incorrectos")
        self.motivo = motivo


@dataclass(frozen=True)
class Sesion:
    usuario: str


class RepositorioUsuarios(Protocol):
    def hash_de(self, usuario: str) -> str | None:
        """Devuelve 'sal_hex$hash_hex' del usuario, o None si no existe."""


ITERACIONES = 600_000


def verificar(contrasena: str, guardado: str, iteraciones: int | None = None) -> bool:
    sal, esperado = guardado.split("$")
    calculado = hashlib.pbkdf2_hmac("sha256", contrasena.encode(), bytes.fromhex(sal),
                                    iteraciones or ITERACIONES).hex()
    return hmac.compare_digest(calculado, esperado)


def login(repo: RepositorioUsuarios, user: str, password: str) -> Sesion:
    """Inicia sesión. Devuelve la `Sesion` o lanza `ErrorCredenciales`; nunca devuelve cadenas de control."""
    guardado = repo.hash_de(user)
    if guardado is None or not verificar(password, guardado):
        raise ErrorCredenciales()
    return Sesion(usuario=user)
