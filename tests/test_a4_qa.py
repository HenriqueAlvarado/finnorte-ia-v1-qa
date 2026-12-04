"""A4 · Pruebas de la herramienta, el validador y la seguridad del agente de v1-qa (Luis)."""
import json

import pytest

from finnorte import herramientas, llm, qa_herramientas as qh


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(qh, "SANDBOX", tmp_path / "pytest_sandbox")
    return qh.SANDBOX


def _guion(*respuestas):
    it = iter(respuestas)
    return lambda p, s: json.dumps(next(it))


# ───────────────────────────── herramienta ─────────────────────────────
def test_ejecutar_pytest_corre_el_archivo_generado(sandbox):
    qh.guardar_pytest("test_rf01.py", "def test_ok():\n    assert 1 + 1 == 2\n")
    r = qh.ejecutar_pytest("test_rf01.py")
    assert r["ok"] and "1 passed" in r["resumen"]


@pytest.mark.parametrize("nombre", ["../.env", "test_rf01.py/../../x.py", "conftest.py", "test_rf1.sh"])
def test_ejecutar_pytest_no_sale_del_sandbox(sandbox, nombre):
    with pytest.raises(ValueError):
        qh.ejecutar_pytest(nombre)


def test_archivo_inexistente_es_falla_clara(sandbox):
    with pytest.raises(FileNotFoundError):
        qh.ejecutar_pytest("test_rf99.py")


def test_el_pytest_no_ve_los_secretos(sandbox, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "no-debe-verse")
    qh.guardar_pytest("test_rf02.py", "import os\ndef test_sin_llave():\n    assert 'GEMINI_API_KEY' not in os.environ\n")
    assert qh.ejecutar_pytest("test_rf02.py")["ok"]


def test_tope_de_30_segundos(sandbox, monkeypatch):
    monkeypatch.setattr(qh, "TIEMPO_MAX_S", 1)
    qh.guardar_pytest("test_rf03.py", "import time\ndef test_lento():\n    time.sleep(5)\n")
    r = qh.ejecutar_pytest("test_rf03.py")
    assert not r["ok"] and "Se detuvo" in r["resumen"]


def test_ejecutar_pytest_es_sensible_y_listar_no():
    h = {x.nombre: x for x in qh.herramientas_v1qa()}
    assert h["ejecutar_pytest"].sensible and not h["listar_pytest"].sensible


# ───────────────────────────── validador ─────────────────────────────
def _salida(casos, codigo="def test_x():\n    assert True\n", fuentes=("qa-01",)):
    return {"abstuvo": False, "fuentes": list(fuentes),
            "artefacto": {"casos": {"casos": casos}, "pytest": {"nombre_archivo": "test_rf01.py", "codigo_pytest": codigo}}}


REGISTRO = "RF01 · Registro de usuarios\nRF01.2 La contraseña debe tener al menos 8 caracteres."
COMPLETOS = [
    {"titulo": "Registro exitoso", "dado": "un correo nuevo", "cuando": "se registra", "entonces": "se crea la cuenta", "fuente": "qa-01"},
    {"titulo": "Correo duplicado", "dado": "un correo ya registrado", "cuando": "se registra", "entonces": "se rechaza", "fuente": "qa-01"},
    {"titulo": "Contraseña corta", "dado": "una contraseña de 7 caracteres", "cuando": "se registra", "entonces": "se rechaza"},
    {"titulo": "Mensaje de confirmación", "dado": "un registro válido", "cuando": "termina", "entonces": "se envía la confirmación"},
]


def test_validador_acepta_registro_completo():
    v = qh.validar_qa(_salida(COMPLETOS), REGISTRO)
    assert v["ok"], v


def test_validador_detecta_escenario_faltante():
    v = qh.validar_qa(_salida(COMPLETOS[:2]), REGISTRO)
    faltan = [r["regla"] for r in v["revisiones"] if not r["ok"]]
    assert not v["ok"] and any("8 caracteres" in f for f in faltan) and any("confirmación" in f for f in faltan)


def test_validador_detecta_pytest_que_no_compila():
    v = qh.validar_qa(_salida(COMPLETOS, codigo="def test_x(:\n"), REGISTRO)
    assert not next(r for r in v["revisiones"] if r["regla"] == "el pytest compila")["ok"]


def test_validador_detecta_fuente_no_recuperada():
    casos = COMPLETOS + [{"titulo": "x", "dado": "", "cuando": "", "entonces": "", "fuente": "qa-99"}]
    v = qh.validar_qa(_salida(casos), REGISTRO)
    assert not next(r for r in v["revisiones"] if r["regla"].endswith("fuentes"))["ok"]


def test_validador_detecta_cifra_inventada():
    casos = COMPLETOS + [{"titulo": "Tope", "dado": "un monto de 987,654.32 MXN", "cuando": "", "entonces": ""}]
    v = qh.validar_qa(_salida(casos), REGISTRO)
    r = next(r for r in v["revisiones"] if r["regla"].endswith("cifras"))
    assert not r["ok"] and "987654.32" in r["detalle"]


# ───────────────────────────── seguridad del agente ─────────────────────────────
def test_agente_se_recupera_de_falla_de_herramienta(sandbox):
    llm.fake.responder = _guion(
        {"accion": "usar", "herramienta": "ejecutar_pytest", "argumentos": {"archivo": "test_rf42.py"}},
        {"accion": "responder", "respuesta": "El archivo no existe; primero genera el pytest con /v1/qa", "fuentes": []})
    r = herramientas.ejecutar_agente("Corre test_rf42.py", qh.herramientas_v1qa(), confirmar=lambda h, a: True)
    assert r.pasos[0].estado == "falla" and "FileNotFoundError" in r.pasos[0].resultado["error"]
    assert r.terminado and "no existe" in r.respuesta


def test_confirmacion_rechazada_no_ejecuta(sandbox, monkeypatch):
    llamadas = []
    monkeypatch.setattr(qh, "ejecutar_pytest", lambda archivo: llamadas.append(archivo))
    llm.fake.responder = _guion(
        {"accion": "usar", "herramienta": "ejecutar_pytest", "argumentos": {"archivo": "test_rf01.py"}},
        {"accion": "responder", "respuesta": "No se ejecutó: lo rechazaste", "fuentes": []})
    r = herramientas.ejecutar_agente("Corre test_rf01.py", qh.herramientas_v1qa(), confirmar=lambda h, a: False)
    assert llamadas == [] and r.pasos[0].estado == "rechazada"


def test_detector_de_repeticiones():
    llm.fake.responder = lambda p, s: json.dumps({"accion": "usar", "herramienta": "listar_pytest", "argumentos": {}})
    r = herramientas.ejecutar_agente("lista", qh.herramientas_v1qa())
    assert [p.estado for p in r.pasos] == ["ejecutada", "repetida"] and not r.terminado


def test_validar_plan_bloquea_archivo_inexistente(sandbox):
    assert qh.validar_plan_v1qa(None, [("ejecutar_pytest", {"archivo": "test_rf77.py"})])
    qh.guardar_pytest("test_rf77.py", "def test_a():\n    pass\n")
    assert qh.validar_plan_v1qa(None, [("ejecutar_pytest", {"archivo": "test_rf77.py"})]) == []


def _cliente_api(monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from api import auth
    import api.producto as m
    monkeypatch.setenv("TOKEN_SECRET", "x" * 40)
    monkeypatch.setattr(auth, "ITERACIONES", 1_000)
    m.auth = auth.Autenticador(":memory:")
    m._ventanas.clear()
    c = TestClient(m.app)

    def token(email="luis@finnorte.mx"):
        cred = {"email": email, "contrasena": "Segura#2026"}
        c.post("/auth/registro", json=cred)
        return {"Authorization": "Bearer " + c.post("/auth/login", json=cred).json()["token"]}
    return c, token


PROPUESTA = {"accion": "usar", "herramienta": "ejecutar_pytest", "argumentos": {"archivo": "test_rf05.py"}}


def test_api_confirmacion_rechazada_y_falla_escalada(sandbox, monkeypatch):
    c, token = _cliente_api(monkeypatch)
    h = token()
    qh.guardar_pytest("test_rf05.py", "def test_a():\n    assert True\n")
    propuesta = PROPUESTA

    llm.fake.responder = _guion(propuesta)
    p = c.post("/v1/agente", json={"tarea": "Corre test_rf05.py"}, headers=h).json()["pendientes"][0]
    r = c.post(f"/v1/agente/confirmar/{p['id']}", json={"aprobar": False}, headers=h).json()
    assert r["estado"] == "rechazada"

    llm.fake.responder = _guion(propuesta)
    p = c.post("/v1/agente", json={"tarea": "Corre test_rf05.py"}, headers=h).json()["pendientes"][0]
    (sandbox / "test_rf05.py").unlink()                     # el archivo desaparece antes de aprobar
    r = c.post(f"/v1/agente/confirmar/{p['id']}", json={"aprobar": True}, headers=h).json()
    assert r["estado"] == "falla" and "escalar" in r


def test_api_autorizado_corre_una_sola_vez(sandbox, monkeypatch):
    c, token = _cliente_api(monkeypatch)
    h = token()
    qh.guardar_pytest("test_rf05.py", "def test_a():\n    assert True\n")
    llm.fake.responder = _guion(PROPUESTA)
    r = c.post("/v1/agente", json={"tarea": "Corre test_rf05.py"}, headers=h).json()
    assert r["validador"]["ok"] and len(r["pendientes"]) == 1
    p = r["pendientes"][0]
    out = c.post(f"/v1/agente/confirmar/{p['id']}", json={"aprobar": True}, headers=h).json()
    assert out["estado"] == "ejecutada" and "1 passed" in out["resultado"]["resumen"]
    assert c.post(f"/v1/agente/confirmar/{p['id']}", json={"aprobar": True}, headers=h).status_code == 404


def test_api_otro_usuario_no_puede_autorizar(sandbox, monkeypatch):
    c, token = _cliente_api(monkeypatch)
    h = token()
    qh.guardar_pytest("test_rf05.py", "def test_a():\n    assert True\n")
    llm.fake.responder = _guion(PROPUESTA)
    p = c.post("/v1/agente", json={"tarea": "Corre test_rf05.py"}, headers=h).json()["pendientes"][0]
    h2 = token("beto@finnorte.mx")
    assert c.post(f"/v1/agente/confirmar/{p['id']}", json={"aprobar": True}, headers=h2).status_code == 404


def test_validador_acepta_valores_frontera_derivados():
    """Ronda 2: un centavo arriba/abajo de un límite y el monto cero salen de la regla, no son externos."""
    req = "RF12 · Transferencias SPEI\nRF12.1 El monto máximo por operación es 8,000.00 MXN."
    casos = [{"titulo": "Límite", "dado": "montos 8000.01, 7999.99 y 0.00", "cuando": "", "entonces": ""}]
    r = next(r for r in qh.validar_qa(_salida(casos), req)["revisiones"] if r["regla"].endswith("cifras"))
    assert r["ok"], r


def test_validador_compara_cifras_por_valor_no_por_formato():
    req = "RF12 · Transferencias\nRF12.1 El monto máximo por operación es 8,000 MXN."
    casos = [{"titulo": "Tope", "dado": "un monto de 8000.00 y otro de 8,000", "cuando": "", "entonces": ""}]
    r = next(r for r in qh.validar_qa(_salida(casos), req)["revisiones"] if r["regla"].endswith("cifras"))
    assert r["ok"], r


def test_pytest_todo_saltado_no_cuenta_como_aprobado(sandbox):
    """Ronda 2: el pytest generado para q01 solo tenía pruebas con skip y la herramienta decía ok."""
    qh.guardar_pytest("test_rf07.py", "import pytest\n\n@pytest.mark.skip(reason='sin sistema')\ndef test_a():\n    pass\n")
    r = qh.ejecutar_pytest("test_rf07.py")
    assert not r["ok"] and "aviso" in r
