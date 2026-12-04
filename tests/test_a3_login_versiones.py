"""A3 · Paso 6 · Pruebas de las 3 versiones del login y del original.

Primera versión generada por el asistente (Claude Code); la revisión de Luis está en a3/06_pruebas.md.
Las iteraciones de PBKDF2 se bajan a 1,000 SOLO en las pruebas, para que corran rápido.
"""
import pytest

from a3 import login_eficiencia, login_mantenible, login_original, login_seguridad


@pytest.fixture(autouse=True)
def rapido(monkeypatch):
    for m in (login_seguridad, login_eficiencia, login_mantenible):
        monkeypatch.setattr(m, "ITERACIONES", 1_000)


# ── las 3 mínimas del texto oficial, sobre el original ──
def test_original_login_exitoso():
    assert login_original.login("admin", "1234") == "access granted"


def test_original_contrasena_incorrecta():
    assert login_original.login("admin", "x") == "wrong password"


def test_original_usuario_inexistente():
    # Revisión de Luis: la versión del asistente exigía "user not found " CON el espacio, o sea protegía el bug.
    # Ahora la prueba documenta el defecto: quien compare contra el texto limpio nunca coincide.
    r = login_original.login("pepe", "1234")
    assert r.strip() == "user not found" and r != "user not found"


# ── las 3 mínimas sobre cada versión ──
@pytest.fixture
def usuarios():
    return {"ana": login_seguridad.hash_contrasena("Segura#2026")}


def test_seguridad_login_exitoso(usuarios):
    assert login_seguridad.login(usuarios, "ana", "Segura#2026") is True


def test_seguridad_contrasena_incorrecta(usuarios):
    with pytest.raises(login_seguridad.ErrorCredenciales):
        login_seguridad.login(usuarios, "ana", "mala")


def test_seguridad_usuario_inexistente(usuarios):
    with pytest.raises(login_seguridad.ErrorCredenciales):
        login_seguridad.login(usuarios, "pepe", "Segura#2026")


def test_eficiencia_tres_casos():
    a = login_eficiencia.Autenticador({"ana": "Segura#2026"}, iteraciones=1_000)
    assert a.login("ana", "Segura#2026") is True
    assert a.login("ana", "mala") is False
    assert a.login("pepe", "Segura#2026") is False


class Repo:
    def __init__(self, datos):
        self.datos = datos

    def hash_de(self, usuario):
        return self.datos.get(usuario)


def test_mantenible_tres_casos():
    repo = Repo({"ana": login_seguridad.hash_contrasena("Segura#2026")})
    assert login_mantenible.login(repo, "ana", "Segura#2026") == login_mantenible.Sesion("ana")
    with pytest.raises(login_mantenible.ErrorCredenciales):
        login_mantenible.login(repo, "ana", "mala")
    with pytest.raises(login_mantenible.ErrorCredenciales):
        login_mantenible.login(repo, "pepe", "Segura#2026")


# ── agregadas tras la revisión de Luis (a3/06_pruebas.md) y como evidencia de las matrices de cada versión ──
def test_mismo_mensaje_usuario_y_contrasena(usuarios):
    with pytest.raises(login_seguridad.ErrorCredenciales) as a:
        login_seguridad.login(usuarios, "ana", "mala")
    with pytest.raises(login_seguridad.ErrorCredenciales) as b:
        login_seguridad.login(usuarios, "pepe", "Segura#2026")
    assert str(a.value) == str(b.value) == login_seguridad.MENSAJE


def test_bloqueo_tras_5_fallos(usuarios):
    fallos = {}
    for _ in range(5):
        with pytest.raises(login_seguridad.ErrorCredenciales):
            login_seguridad.login(usuarios, "ana", "mala", fallos)
    with pytest.raises(login_seguridad.ErrorBloqueo):         # ni con la contraseña correcta
        login_seguridad.login(usuarios, "ana", "Segura#2026", fallos)


def test_bitacora_sin_contrasena(usuarios):
    bitacora = []
    with pytest.raises(login_seguridad.ErrorCredenciales):
        login_seguridad.login(usuarios, "ana", "MiClaveSecreta", bitacora=bitacora)
    assert bitacora == [("ana", False)] and "MiClaveSecreta" not in repr(bitacora)


def test_el_hash_no_contiene_la_contrasena(usuarios):
    assert "Segura#2026" not in usuarios["ana"]
    assert login_seguridad.hash_contrasena("x") != login_seguridad.hash_contrasena("x")   # sal distinta


def test_sin_credenciales_en_el_codigo():
    from pathlib import Path
    fuente = Path(login_seguridad.__file__).read_text(encoding="utf-8")
    assert '"admin"' not in fuente and '"1234"' not in fuente


def test_busqueda_con_10000_usuarios():
    hashes = {f"u{i}": (b"s", b"h") for i in range(10_000)}
    a = login_eficiencia.Autenticador({"ana": "Segura#2026"}, hashes=hashes, iteraciones=1_000)
    assert a.login("ana", "Segura#2026") is True and a.login("u9999", "x") is False


def test_devuelve_sesion_tipada():
    repo = Repo({"ana": login_seguridad.hash_contrasena("Segura#2026")})
    s = login_mantenible.login(repo, "ana", "Segura#2026")
    assert isinstance(s, login_mantenible.Sesion) and not isinstance(s, str)


def test_motivo_es_enum():
    with pytest.raises(login_mantenible.ErrorCredenciales) as e:
        login_mantenible.login(Repo({}), "pepe", "x")
    assert e.value.motivo is login_mantenible.Motivo.CREDENCIALES


def test_repositorio_inyectado():
    consultas = []

    class Espia(Repo):
        def hash_de(self, usuario):
            consultas.append(usuario)
            return super().hash_de(usuario)

    with pytest.raises(login_mantenible.ErrorCredenciales):
        login_mantenible.login(Espia({}), "ana", "x")
    assert consultas == ["ana"]
