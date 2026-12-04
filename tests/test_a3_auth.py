"""A3 · Paso 6 · Casos propios de Luis sobre api/auth.py y el servicio.

Luis eligió: token expirado, token alterado y bloqueo con Retry-After. La revisión de la IA agregó la entrada inválida
(422) porque las pruebas del asistente no tocaban el servicio y Luis no lo había marcado.
"""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from api import auth  # noqa: E402

CRED = {"email": "luis@finnorte.mx", "contrasena": "Segura#2026"}


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setenv("TOKEN_SECRET", "x" * 40)
    monkeypatch.setattr(auth, "ITERACIONES", 1_000)
    import api.producto as m
    m.auth = auth.Autenticador(":memory:")
    m._ventanas.clear()
    c = TestClient(m.app)
    assert c.post("/auth/registro", json=CRED).status_code == 201
    return c


def _token(c):
    return c.post("/auth/login", json=CRED).json()["token"]


def test_token_expirado_da_401(monkeypatch):
    monkeypatch.setenv("TOKEN_SECRET", "x" * 40)
    viejo = auth.emitir_token("luis@finnorte.mx", ahora=1_000_000)
    with pytest.raises(auth.ErrorAuth) as e:
        auth.validar_token(viejo, ahora=1_000_000 + 16 * 60)
    assert e.value.status == 401 and "expirado" in str(e.value)


def test_token_alterado_da_401(cliente):
    token = _token(cliente)
    payload, firma = token.split(".")
    alterado = payload + "." + ("A" if firma[0] != "A" else "B") + firma[1:]
    r = cliente.post("/v1/qa", json={"requisito": "RF12 · Transferencia SPEI"},
                     headers={"Authorization": "Bearer " + alterado})
    assert r.status_code == 401 and r.headers["content-type"].startswith("application/problem+json")


def test_bloqueo_con_retry_after_y_bitacora_sin_contrasena(cliente):
    import api.producto as m
    for _ in range(5):
        assert cliente.post("/auth/login", json={**CRED, "contrasena": "MalaClave99"}).status_code == 401
    r = cliente.post("/auth/login", json=CRED)                 # ni con la correcta
    assert r.status_code == 429 and 0 < int(r.headers["Retry-After"]) <= 15 * 60
    filas = m.auth.db.execute("SELECT * FROM intentos").fetchall()
    assert filas and all("MalaClave99" not in repr(f) for f in filas)


def test_mismo_mensaje_para_usuario_y_contrasena(cliente):
    a = cliente.post("/auth/login", json={**CRED, "contrasena": "MalaClave99"}).json()["detail"]
    b = cliente.post("/auth/login", json={"email": "nadie@finnorte.mx", "contrasena": "MalaClave99"}).json()["detail"]
    assert a == b


@pytest.mark.parametrize("requisito", ["hola, esto no empieza con RF", "RF1 " + "x" * 4001])
def test_entrada_invalida_da_422(cliente, requisito):
    r = cliente.post("/v1/qa", json={"requisito": requisito}, headers={"Authorization": "Bearer " + _token(cliente)})
    assert r.status_code == 422


def test_v1_qa_sin_token_da_401(cliente):
    assert cliente.post("/v1/qa", json={"requisito": "RF12 · Transferencia SPEI"}).status_code == 401
