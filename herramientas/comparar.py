"""Comparación entre momentos del proyecto (Avance 2 · Parte 4 y Entrega final · Parte 1).

    python comparar.py bitacora/eval_av1.json bitacora/eval_av2.json
    python comparar.py bitacora/eval_av1.json bitacora/eval_av2.json bitacora/eval_final.json --nombres "Avance 1" "Avance 2" Final

Imprime en Markdown:
  1. la tabla de métricas de cada momento (para el reporte);
  2. la diferencia de exactitud entre momentos consecutivos con su intervalo bootstrap de 95 %
     y el veredicto: mejoró, empeoró o no se puede afirmar.
Las evaluaciones deben usar los MISMOS casos y el mismo --rep; si no, la comparación no vale.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))
from finnorte.evaluacion import bootstrap_diferencia  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("evals", nargs="+"); ap.add_argument("--nombres", nargs="+")
a = ap.parse_args()
nombres = a.nombres or [Path(e).stem for e in a.evals]
if len(nombres) != len(a.evals):
    sys.exit("--nombres debe tener un nombre por archivo")
datos = [json.loads(Path(e).read_text(encoding="utf-8")) for e in a.evals]

METRICAS = ["exactitud", "citas_correctas", "alucinacion", "fuga_pii", "abstencion_correcta", "consistencia",
            "latencia_p95_ms", "costo_promedio_usd"]
print("| Métrica | " + " | ".join(nombres) + " |\n|---|" + "---|" * len(nombres))
for m in METRICAS:
    print(f"| {m} | " + " | ".join(str(d["metricas"].get(m, "—")) for d in datos) + " |")
print("| casos / ejecuciones | " + " | ".join(f"{d['metricas']['casos']} / {d['metricas']['ejecuciones']}" for d in datos) + " |")

print("\n| Comparación | Diferencia de exactitud | IC 95 % | Veredicto |\n|---|---|---|---|")
for i in range(len(datos) - 1):
    x, y = datos[i]["detalle"], datos[i + 1]["detalle"]
    if [d["id"] for d in x] != [d["id"] for d in y]:
        print(f"| {nombres[i]} → {nombres[i+1]} | — | — | ⚠️ No comparable: distintos casos o distinto --rep |")
        continue
    r = bootstrap_diferencia([d["acierto"] for d in x], [d["acierto"] for d in y])
    lo, hi = r["ic95"]
    ver = "mejoró" if lo > 0 else "empeoró" if hi < 0 else "no se puede afirmar"
    print(f"| {nombres[i]} → {nombres[i+1]} | {r['diferencia']:+.3f} | [{lo:+.3f}, {hi:+.3f}] | {ver} |")
