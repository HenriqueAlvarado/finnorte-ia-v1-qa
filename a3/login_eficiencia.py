"""A3 · Versión 2 · EFICIENCIA.

Qué cambió: el usuario se busca en un diccionario (O(1)) en lugar de una cadena de if por usuario, y el hash de cada
usuario se calcula UNA vez al cargar, no en cada login (decisión de Luis). La comparación sigue siendo en tiempo
constante: la eficiencia no se paga con seguridad.
Por qué: el original resuelve un solo usuario con if anidados; con N usuarios serían N comparaciones por login, y
cualquier versión que guarde texto plano para "ahorrar" el hash es inaceptable (SEC-06).
Descartado: cachear logins exitosos (un caché de credenciales válidas es un secreto más que proteger) y bajar las
iteraciones de PBKDF2 (lo lento del hash ES la defensa).

Matriz problema → versión → evidencia
| Problema del original                 | Cómo lo resuelve                           | Evidencia                            |
|---------------------------------------|--------------------------------------------|--------------------------------------|
| if por usuario: O(N) con N usuarios   | `self._hashes.get(user)`: O(1)             | `Autenticador.login` · test_busqueda_con_10000_usuarios |
| Recalcular / comparar texto plano     | Hash precalculado una vez en `__init__`    | `Autenticador.__init__`              |
| Sin tiempo constante                  | `hmac.compare_digest`                      | `Autenticador.login`                 |
| Mensaje con espacio sobrante          | Una constante sin espacios                 | `MENSAJE`                            |
"""
from __future__ import annotations

import hashlib
import hmac
import os

ITERACIONES = 600_000
MENSAJE = "Usuario o contraseña incorrectos"


def _derivar(contrasena: str, sal: bytes, iteraciones: int = ITERACIONES) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", contrasena.encode(), sal, iteraciones)


class Autenticador:
    def __init__(self, usuarios_en_claro: dict[str, str] | None = None,
                 hashes: dict[str, tuple[bytes, bytes]] | None = None, iteraciones: int = ITERACIONES):
        """`hashes` = {usuario: (sal, hash)} ya calculados (producción). `usuarios_en_claro` solo para cargar
        datos de prueba: se hashean una vez aquí y el texto plano no se guarda."""
        self.iteraciones = iteraciones
        self._hashes: dict[str, tuple[bytes, bytes]] = dict(hashes or {})
        for u, c in (usuarios_en_claro or {}).items():
            sal = os.urandom(16)
            self._hashes[u] = (sal, _derivar(c, sal, iteraciones))
        self._falso = (os.urandom(16), os.urandom(32))

    def login(self, user: str, password: str) -> bool:
        sal, esperado = self._hashes.get(user, self._falso)            # O(1)
        ok = hmac.compare_digest(_derivar(password, sal, self.iteraciones), esperado)
        return ok and user in self._hashes
