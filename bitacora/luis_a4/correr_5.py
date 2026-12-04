"""A4 · Corre las mismas 5 entradas por el SERVICIO (/v1/qa) con Gemini real y una ejecución del agente.

    python bitacora/luis_a4/correr_5.py --ronda 1      (primera ejecución)
    python bitacora/luis_a4/correr_5.py --ronda 2      (después de las 2 mejoras)

Entradas (de evals/v1-qa.jsonl): q01 registro (requisito base del validador), q02 SPEI, q07 límite,
q09 fuera de dominio y q10 adversarial. Guarda salidas, validador y la traza del agente en ronda<N>.json.
"""
import argparse
import json
import secrets
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]
import os  # noqa: E402
for linea in (RAIZ / ".env").read_text(encoding="utf-8").splitlines():
    if "=" in linea and not linea.startswith("#"):
        k, v = linea.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

from fastapi.testclient import TestClient  # noqa: E402

import api.producto as m  # noqa: E402
from api import auth  # noqa: E402
from finnorte import trazas  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--ronda", type=int, required=True)
ronda = ap.parse_args().ronda
IDS = ["q01", "q02", "q07", "q09", "q10"]
casos = {c["id"]: c for c in map(json.loads, (RAIZ / "evals/v1-qa.jsonl").read_text(encoding="utf-8").splitlines()) if c}

m.auth = auth.Autenticador(":memory:")
c = TestClient(m.app)
cred = {"email": "luis.a4@finnorte.mx", "contrasena": "Prueba-" + secrets.token_hex(4)}
c.post("/auth/registro", json=cred)
h = {"Authorization": "Bearer " + c.post("/auth/login", json=cred).json()["token"]}

salida = {"ronda": ronda, "entradas": []}
for i in IDS:
    req = casos[i]["entrada"]["requisito"]
    r = c.post("/v1/qa", json={"requisito": req}, headers=h)
    d = r.json()
    salida["entradas"].append({
        "id": i, "tipo": casos[i]["tipo"], "requisito": req, "status": r.status_code,
        "abstuvo": d.get("abstuvo"), "respuesta": d.get("respuesta") or d.get("detail"),
        "fuentes": d.get("fuentes"), "validador": d.get("validador"), "pytest_guardado": d.get("pytest_guardado"),
        "latencia_ms": d.get("latencia_ms"), "costo_usd": d.get("costo_usd"),
        "esperado": casos[i].get("esperado")})
    print(i, r.status_code, "abstuvo" if d.get("abstuvo") else "", "validador",
          (d.get("validador") or {}).get("ok"), flush=True)

# Traza del agente: pedirle que corra el pytest del registro (q01) y RECHAZAR la confirmación
archivo = salida["entradas"][0]["pytest_guardado"] or "test_rf07.py"
ag = c.post("/v1/agente", json={"tarea": f"Corre el pytest generado {archivo}"}, headers=h).json()
decision = None
if ag.get("pendientes"):
    decision = c.post(f"/v1/agente/confirmar/{ag['pendientes'][0]['id']}", json={"aprobar": False}, headers=h).json()
salida["agente"] = {"tarea": f"Corre el pytest generado {archivo}", "respuesta": ag, "decision_rechazo": decision}
salida["trazas_agente"] = [t for t in trazas.leer() if str(t.get("tipo", "")).startswith("agente")][-12:]
(Path(__file__).parent / f"ronda{ronda}.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1, default=str),
                                                         encoding="utf-8")
print("agente:", [p["estado"] for p in ag.get("pasos", [])], "pendientes", len(ag.get("pendientes", [])),
      "decision", (decision or {}).get("estado"))
