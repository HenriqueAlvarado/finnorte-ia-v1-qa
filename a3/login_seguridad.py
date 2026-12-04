"""A3 · Versión 1 · SEGURIDAD.

Qué cambió: los usuarios llegan en un diccionario {usuario: hash PBKDF2} (decisión de Luis); la contraseña se
compara contra el hash con hmac.compare_digest; un solo mensaje para usuario inexistente y contraseña incorrecta;
bloqueo tras 5 fallos; la bitácora de intentos no guarda la contraseña.
Por qué: el original tiene credenciales en el código, texto plano, comparación con == y mensajes que delatan
qué usuarios existen (análisis del paso 4).

Matriz problema → versión → evidencia
| Problema del original              | Cómo lo resuelve                               | Evidencia                                   |
|------------------------------------|------------------------------------------------|---------------------------------------------|
| Credenciales en el código          | `usuarios` es un parámetro; no hay literales   | `login(usuarios, ...)` · test_sin_credenciales_en_el_codigo |
| Texto plano                        | PBKDF2-SHA256, sal de 16 bytes, 600,000 iter.  | `hash_contrasena` · test_el_hash_no_contiene_la_contrasena |
| Comparación con ==                 | `hmac.compare_digest`                          | `_verificar`                                |
| Mensajes distintos (enumeración)   | Siempre MENSAJE con ErrorCredenciales          | test_mismo_mensaje_usuario_y_contrasena     |
| Sin límite de intentos             | 5 fallos → ErrorBloqueo                        | test_bloqueo_tras_5_fallos                  |
| Sin bitácora                       | `bitacora` guarda (usuario, ok), nunca la clave| test_bitacora_sin_contrasena                |
"""
from __future__ import annotations

import hashlib
import hmac
import os

ITERACIONES = 600_000
MAX_FALLOS = 5
MENSAJE = "Usuario o contraseña incorrectos"


class ErrorCredenciales(Exception):
    pass


class ErrorBloqueo(Exception):
    pass


def hash_contrasena(contrasena: str, sal: bytes | None = None) -> str:
    sal = sal or os.urandom(16)
    return sal.hex() + "$" + hashlib.pbkdf2_hmac("sha256", contrasena.encode(), sal, ITERACIONES).hex()


def _verificar(contrasena: str, guardado: str) -> bool:
    sal, esperado = guardado.split("$")
    calculado = hashlib.pbkdf2_hmac("sha256", contrasena.encode(), bytes.fromhex(sal), ITERACIONES).hex()
    return hmac.compare_digest(calculado, esperado)


_HASH_FALSO = hash_contrasena(os.urandom(8).hex())   # para que un usuario inexistente tarde lo mismo


def login(usuarios: dict[str, str], user: str, password: str,
          fallos: dict[str, int] | None = None, bitacora: list | None = None) -> bool:
    """Devuelve True si las credenciales son válidas; si no, lanza ErrorCredenciales o ErrorBloqueo."""
    fallos = fallos if fallos is not None else {}
    if fallos.get(user, 0) >= MAX_FALLOS:
        raise ErrorBloqueo("Demasiados intentos fallidos")
    guardado = usuarios.get(user)
    ok = _verificar(password, guardado or _HASH_FALSO) and guardado is not None
    if bitacora is not None:
        bitacora.append((user, ok))          # nunca la contraseña
    if not ok:
        fallos[user] = fallos.get(user, 0) + 1
        raise ErrorCredenciales(MENSAJE)
    fallos.pop(user, None)
    return True
