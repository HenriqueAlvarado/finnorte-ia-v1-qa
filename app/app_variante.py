"""A4 · Interfaz de mi variante v1-qa sobre el SERVICIO de la A3 (no funciones locales).

    uvicorn api.producto:app          (terminal 1)
    streamlit run app/app_variante.py (terminal 2)

Muestra: entrada del requisito, salida estructurada (casos Gherkin), fuentes, el reporte del validador de lógica
tradicional (corre en cada respuesta), estados de carga y error, y el agente con confirmación humana.
"""
from __future__ import annotations

import os
from pathlib import Path

import requests
import streamlit as st


def _cargar_env(archivo: Path = Path(__file__).resolve().parents[1] / ".env") -> None:
    if archivo.exists():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                clave, valor = linea.split("=", 1)
                os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


_cargar_env()
API = os.getenv("API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="FinNorte · v1-qa", page_icon="🧪", layout="wide")


def llamar(metodo: str, ruta: str, **kw) -> tuple[int, dict]:
    h = {"Authorization": f"Bearer {st.session_state['token']}"} if st.session_state.get("token") else {}
    try:
        r = requests.request(metodo, f"{API}{ruta}", headers=h, timeout=120, **kw)
        return r.status_code, (r.json() if r.content else {})
    except requests.Timeout:
        return 0, {"title": "El servicio tardó demasiado", "detail": "Pasaron 120 s sin respuesta; intenta de nuevo."}
    except requests.RequestException as e:
        return 0, {"title": "Servicio no disponible", "detail": f"¿Está corriendo uvicorn en {API}? ({type(e).__name__})"}


def mostrar_error(status: int, cuerpo: dict):
    if status == 401:
        st.session_state.pop("token", None)
        st.warning("Tu sesión expiró o no es válida. Vuelve a iniciar sesión.")
    elif status == 429:
        st.warning(f"{cuerpo.get('detail', 'Demasiadas solicitudes')}. Reintenta en {cuerpo.get('_retry', 'unos')} s.")
    elif status == 503:
        st.error(f"{cuerpo.get('title', 'Modelo no disponible')}: {cuerpo.get('detail', '')}")
    else:
        st.error(f"{cuerpo.get('title', 'Error')}: {cuerpo.get('detail', '')}")
    if cuerpo.get("trace_id"):
        st.caption(f"trace_id: {cuerpo['trace_id']}")


def mostrar_validador(v: dict):
    st.markdown("#### Validador (lógica tradicional, corre en cada respuesta)")
    (st.success if v.get("ok") else st.error)("Cumple todas las reglas" if v.get("ok") else "Hay reglas que no se cumplen")
    for r in v.get("revisiones", []):
        st.markdown(f"{'✅' if r['ok'] else '❌'} **{r['regla']}** · {r['detalle']}")


# ───────────────────────────── sesión ─────────────────────────────
s, salud = llamar("GET", "/salud")
st.sidebar.markdown(f"**Servicio:** {API}  \n" + (f"**Modelo:** {salud.get('llm')}" if s == 200 else "**Servicio caído**"))
if not st.session_state.get("token"):
    st.sidebar.subheader("Iniciar sesión")
    email = st.sidebar.text_input("Correo")
    clave = st.sidebar.text_input("Contraseña", type="password")
    c1, c2 = st.sidebar.columns(2)
    if c1.button("Entrar"):
        st_, r = llamar("POST", "/auth/login", json={"email": email, "contrasena": clave})
        if st_ == 200:
            st.session_state["token"] = r["token"]
            st.rerun()
        mostrar_error(st_, r)
    if c2.button("Registrarme"):
        st_, r = llamar("POST", "/auth/registro", json={"email": email, "contrasena": clave})
        st.sidebar.success("Registrado; ahora entra") if st_ == 201 else mostrar_error(st_, r)
    st.title("🧪 FinNorte · v1-qa")
    st.info("Inicia sesión para usar el generador de casos de prueba. Tu token dura 15 minutos.")
    st.stop()

if st.sidebar.button("Cerrar sesión"):
    st.session_state.clear()
    st.rerun()
modo = st.sidebar.radio("Modo", ["Generar casos (/v1/qa)", "Agente (ejecutar_pytest)"])

# ───────────────────────────── generar casos ─────────────────────────────
if modo.startswith("Generar"):
    st.title("🧪 Generador de casos de prueba · v1-qa")
    requisito = st.text_area("Requisito (debe empezar con RF y un número)", height=150,
                             placeholder="RF01 · Registro de usuarios\nRF01.1 El correo debe ser único.\n"
                                         "RF01.2 La contraseña debe tener al menos 8 caracteres.\n"
                                         "RF01.3 Al completar el registro se envía un mensaje de confirmación.")
    if st.button("Generar", type="primary", disabled=len(requisito.strip()) < 10):
        with st.spinner("Recuperando contexto, corriendo las 4 etapas y validando…"):
            st_, out = llamar("POST", "/v1/qa", json={"requisito": requisito})
        if st_ != 200:
            mostrar_error(st_, out)
        else:
            if out.get("abstuvo"):
                st.warning(out.get("respuesta", ""))
            else:
                st.success("Casos generados")
                st.code(out.get("respuesta", ""), language="gherkin", wrap_lines=True)
            if out.get("fuentes"):
                with st.expander(f"Fuentes ({len(out['fuentes'])})"):
                    st.write(out["fuentes"])
            if out.get("pytest_guardado"):
                st.caption(f"Pytest guardado en el sandbox: {out['pytest_guardado']} (el agente lo puede correr)")
            st.caption(f"⏱ {out.get('latencia_ms', 0):.0f} ms · 💲 US${out.get('costo_usd', 0):.5f}")
            if out.get("validador"):
                mostrar_validador(out["validador"])

# ───────────────────────────── agente ─────────────────────────────
else:
    st.title("🤖 Agente · ejecutar_pytest con confirmación")
    st.caption("El modelo propone; el código valida. Correr un pytest es SENSIBLE: no se ejecuta sin tu autorización.")
    tarea = st.text_input("Tarea", placeholder="Corre el pytest generado test_rf01.py")
    if st.button("Pedir al agente", type="primary", disabled=len(tarea.strip()) < 5):
        st.session_state.pop("resultado", None)       # no dejar el resultado de la acción anterior en pantalla
        with st.spinner("El agente está trabajando…"):
            st_, out = llamar("POST", "/v1/agente", json={"tarea": tarea})
        if st_ != 200:
            mostrar_error(st_, out)
        else:
            st.session_state["agente"] = out
    out = st.session_state.get("agente")
    if out:
        st.markdown(f"**Respuesta:** {out.get('respuesta', '')}")
        with st.expander("Bitácora del agente (pasos)", expanded=True):
            for p in out.get("pasos", []):
                st.markdown(f"**{p['n']}.** `{p.get('herramienta') or p.get('accion')}` {p.get('argumentos') or ''} → "
                            f"**{p['estado']}**")
        v = out.get("validador") or {}
        if not v.get("ok", True):
            st.error("El validador bloqueó la acción: " + "; ".join(v.get("hallazgos", [])))
        for pend in out.get("pendientes", []):
            st.warning(pend["mensaje"])
            a, r = st.columns(2)
            if a.button("Autorizar", key="si" + pend["id"]):
                _, res = llamar("POST", f"/v1/agente/confirmar/{pend['id']}", json={"aprobar": True})
                st.session_state["resultado"] = res
                st.session_state.pop("agente")
                st.rerun()
            if r.button("Rechazar", key="no" + pend["id"]):
                _, res = llamar("POST", f"/v1/agente/confirmar/{pend['id']}", json={"aprobar": False})
                st.session_state["resultado"] = res
                st.session_state.pop("agente")
                st.rerun()
    res = st.session_state.get("resultado")
    if res:
        estado = res.get("estado")
        {"ejecutada": st.success, "rechazada": st.info, "falla": st.error}.get(estado, st.warning)(
            f"Acción {estado}: {res.get('herramienta')} {res.get('argumentos')}")
        if estado == "rechazada":
            st.caption("No se ejecutó nada.")
        if res.get("resultado"):
            if res["resultado"].get("aviso"):
                st.warning(res["resultado"]["aviso"])
            elif res["resultado"].get("ok") is False:
                st.error("El pytest corrió pero no pasó")
            st.code(res["resultado"].get("salida", str(res["resultado"])))
        if res.get("escalar"):
            st.caption(res["escalar"])
