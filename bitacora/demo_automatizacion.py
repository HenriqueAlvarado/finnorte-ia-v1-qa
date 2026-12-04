"""
Demo reproducible de la automatización con confirmación humana (Entrega Final - A3/A4).

Ejecuta de punta a punta el flujo de agente con herramienta sensible:
  1. Login.
  2. El agente intenta ejecutar una herramienta sensible sobre un archivo que
     TODAVÍA no existe -> el validador de negocio lo bloquea antes de ofrecer
     la confirmación (no se genera ningún "pendiente").
  3. /v1/qa genera el pytest correspondiente y lo guarda en el sandbox.
  4. El agente propone la misma acción -> ahora sí llega como "pendiente".
  5. Se RECHAZA la confirmación -> no se ejecuta nada.
  6. El agente la vuelve a proponer -> nuevo "pendiente".
  7. Se APRUEBA la confirmación -> se ejecuta pytest de verdad dentro del sandbox.

Uso (con la API corriendo en http://127.0.0.1:8000):
    PYTHONPATH=src python bitacora/demo_automatizacion.py

Guarda el resultado completo en bitacora/demo_agente_confirmacion.json
"""
import json
import sys
import requests

BASE = "http://127.0.0.1:8000"
RF = "RF08"
ARCHIVO = f"test_{RF.lower()}.py"
pasos = {}


def post(path, body=None, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    r = requests.post(BASE + path, json=body or {}, headers=headers, timeout=90)
    return r.status_code, (r.json() if r.content else {})


# 1. Login (cuenta de prueba de este demo, no son credenciales reales del equipo)
status, resp = post("/auth/login", {"email": "debug@test.com", "contrasena": "test12345"})
if status != 200:
    print("No se pudo iniciar sesión:", status, resp)
    sys.exit(1)
token = resp["token"]
pasos["1_login"] = {"status": status}

# 2. El agente intenta correr un archivo que todavía no existe -> bloqueo
status, resp = post("/v1/agente", {"tarea": f"Corre el pytest generado {ARCHIVO}"}, token)
pasos["2_agente_bloqueo_archivo_inexistente"] = {"status": status, "respuesta": resp}

# 3. /v1/qa genera el pytest y lo guarda en el sandbox
requisito = (
    f"{RF} - Transferencias\n"
    f"{RF}.1 El sistema deberá validar que el monto a transferir sea mayor a cero.\n"
    f"{RF}.2 El sistema deberá rechazar transferencias si el saldo es insuficiente.\n"
    f"{RF}.3 El sistema deberá registrar la transferencia exitosa en el historial.\n"
    f"{RF}.4 El sistema deberá mostrar confirmación al completar la transferencia.\n"
)
status, resp = post("/v1/qa", {"requisito": requisito}, token)
archivo_generado = ((resp.get("artefacto") or {}).get("pytest") or {}).get("nombre_archivo")
pasos["3_qa_genera_pytest_en_sandbox"] = {
    "status": status, "archivo_generado": archivo_generado, "abstuvo": resp.get("abstuvo"),
}

# 4. El agente propone la misma acción -> ahora sí llega pendiente
status, resp = post("/v1/agente", {"tarea": f"Corre el pytest generado {archivo_generado or ARCHIVO}"}, token)
pasos["4_agente_propone_pendiente"] = {"status": status, "respuesta": resp}
pendiente = (resp.get("pendientes") or [None])[0]

if pendiente:
    # 5. Se rechaza
    status, resp = post(f"/v1/agente/confirmar/{pendiente['id']}", {"aprobar": False}, token)
    pasos["5_confirmar_rechazada"] = {"status": status, "respuesta": resp}

    # 6. Se propone de nuevo
    status, resp = post("/v1/agente", {"tarea": f"Corre el pytest generado {archivo_generado or ARCHIVO}"}, token)
    pasos["6_agente_propone_pendiente_otra_vez"] = {"status": status, "respuesta": resp}
    pendiente2 = (resp.get("pendientes") or [None])[0]

    if pendiente2:
        # 7. Se aprueba -> se ejecuta de verdad
        status, resp = post(f"/v1/agente/confirmar/{pendiente2['id']}", {"aprobar": True}, token)
        pasos["7_confirmar_autorizada_ejecutada"] = {"status": status, "respuesta": resp}
else:
    pasos["_nota"] = "No hubo pendiente; revisar archivo_generado y el sandbox."

with open("bitacora/demo_agente_confirmacion.json", "w", encoding="utf-8") as f:
    json.dump(pasos, f, ensure_ascii=False, indent=2)

print(json.dumps(pasos, ensure_ascii=False, indent=2))
