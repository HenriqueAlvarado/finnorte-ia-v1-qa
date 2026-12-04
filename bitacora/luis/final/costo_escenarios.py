"""Entrega final · costo con supuestos y techo de escala, a partir de una evaluación REAL.

    python bitacora/luis/final/costo_escenarios.py --eval bitacora/eval_av2.json
    python bitacora/luis/final/costo_escenarios.py --eval bitacora/eval_final.json

Costo por solicitud = suma de costo_usd de cada ejecución ÷ ejecuciones (incluye las abstenciones, que cuestan 0:
es la misma mezcla de casos normales, límite, fuera de dominio y adversariales del set de evaluación).
Los precios salen de src/finnorte/config.py (PRECIOS), verificados contra ai.google.dev/pricing el 2026-12-03.
Sin red y sin llave: solo lee el JSON.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from finnorte.config import PRECIOS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--eval", required=True)
ap.add_argument("--llamadas", type=float, default=4.5,
                help="llamadas al modelo por solicitud que NO se abstiene (4 etapas + reintentos; "
                     "Henrique midió 429 llamadas en 95 solicitudes no abstenidas de la evaluación final)")
ap.add_argument("--rpm", type=float, default=None, help="límite de solicitudes por minuto de la llave (AI Studio)")
ap.add_argument("--rpd", type=float, default=500, help="límite diario por modelo de la capa gratuita (bitacora/av2_contrato.md)")
ap.add_argument("--hilos", type=int, default=40, help="hilos del servidor para endpoints síncronos (anyio, por defecto 40)")
a = ap.parse_args()

r = json.loads(Path(a.eval).read_text(encoding="utf-8"))
det = r["detalle"]
n = len(det)
costos = [d["costo_usd"] for d in det]
lat = sorted(d["latencia_ms"] for d in det)
corridas = [d for d in det if d["costo_usd"] > 0]
por_sol = sum(costos) / n
p95 = lat[int(0.95 * (n - 1))]
mediana = lat[n // 2]
fraccion_llama = len(corridas) / n
llamadas_prom = a.llamadas * fraccion_llama          # promedio por solicitud contando abstenciones (0 llamadas)

print(f"# Costo con supuestos · {Path(a.eval).name}\n")
print(f"- Ejecuciones evaluadas: {n} ({len(corridas)} llamaron al modelo, {n - len(corridas)} se abstuvieron sin llamarlo)")
print(f"- Costo total: US${sum(costos):.4f} → **costo por solicitud: US${por_sol:.4f}** "
      f"(solo las que llaman al modelo: US${sum(costos) / max(1, len(corridas)):.4f}; máximo US${max(costos):.4f})")
print(f"- Latencia por solicitud: mediana {mediana / 1000:.1f} s · **p95 {p95 / 1000:.1f} s**")
print(f"- Precio usado (US$ por 1M tokens, entrada/salida): gemini {PRECIOS['gemini']}")
print(f"- Llamadas al modelo por solicitud: {a.llamadas} si no se abstiene → {llamadas_prom:.2f} en promedio\n")

ci_corrida = 46 * por_sol                            # job «contrato» de ci.yml: 23 casos × --rep 2
escenarios = [
    ("Bajo", 50, 0, "mezcla del set de evaluación; sin CI con modelo"),
    ("Medio", 500, 2, "+ 2 corridas de CI con el contrato al día (23×2 ejecuciones c/u)"),
    ("Alto", 5000, 10, "+ 10 corridas de CI al día; requiere capa de pago (ver techo)"),
]
print("| Escenario | Solicitudes al día | Costo del producto al mes | CI al mes | Total al mes | Supuestos |")
print("|---|---|---|---|---|---|")
for nombre, dia, ci, sup in escenarios:
    prod, cim = dia * 30 * por_sol, ci * 30 * ci_corrida
    print(f"| {nombre} | {dia:,} | US${prod:,.2f} | US${cim:,.2f} | **US${prod + cim:,.2f}** | {sup} |")

print("\n## Techo de escala\n")
dia_gratis = a.rpd / llamadas_prom
print(f"- Capa gratuita: {a.rpd:.0f} llamadas/día ÷ {llamadas_prom:.2f} llamadas por solicitud = "
      f"**{dia_gratis:.0f} solicitudes al día** (≈{dia_gratis / 1440:.2f} por minuto).")
servidor = a.hilos * 60 / (mediana / 1000)
print(f"- Servidor (un proceso uvicorn): {a.hilos} hilos × 60 s ÷ {mediana / 1000:.1f} s de mediana = "
      f"**{servidor:.0f} solicitudes por minuto**.")
print("- Límite propio del servicio: 30 solicitudes por minuto **por usuario** (API_LIMITE).")
if a.rpm:
    print(f"- Proveedor con su llave: {a.rpm:.0f} RPM ÷ {a.llamadas} llamadas = **{a.rpm / a.llamadas:.0f} solicitudes por minuto**.")
    print(f"- **Techo = {min(a.rpm / a.llamadas, servidor):.0f} solicitudes por minuto**.")
else:
    print("- Proveedor de pago: techo = RPM de la llave ÷ "
          f"{a.llamadas} (pasar --rpm con el valor que muestra AI Studio).")
