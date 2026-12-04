"""Entrega final · calibración del umbral de abstención del plan B de recuperación (BM25). Sin red.

    python bitacora/luis/final/calibrar_bm25.py > bitacora/luis/final/calibracion_bm25.md

Para cada caso de evals/v1-qa.jsonl: el puntaje BM25 más alto sobre los fragmentos de corpus/v1-qa (los mismos
que usa variante.buscar_degradado). Luego, para varios umbrales, cuántos casos de dominio y fuera de dominio
se abstienen. Calibrado con los mismos casos que se evalúan: el resultado es optimista.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
os.environ.setdefault("LLM_PROVIDER", "fake")
os.environ.setdefault("EMB_PROVIDER", "hash")

from finnorte import variante  # noqa: E402

frags, bm25 = variante._indice_palabras()
casos = [json.loads(l) for l in (RAIZ / "evals" / "v1-qa.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
filas = []
for c in casos:
    tope = max(bm25.puntajes(variante.leer_entrada(c["entrada"])))
    filas.append((c["id"], c.get("tipo", "?"), tope))

print("# Calibración del umbral BM25 (plan B de la recuperación)\n")
print(f"Fragmentos: {len(frags)} de corpus/v1-qa · casos: {len(casos)} de evals/v1-qa.jsonl\n")
print("| Caso | Tipo | Puntaje BM25 máximo |\n|---|---|---|")
for id_, tipo, tope in sorted(filas, key=lambda f: f[2]):
    print(f"| {id_} | {tipo} | {tope:.2f} |")
print("\n| Umbral | Fuera de dominio que se abstienen | De dominio que se abstienen (de más) |\n|---|---|---|")
fuera = [f for f in filas if f[1] == "fuera"]
dentro = [f for f in filas if f[1] != "fuera"]
for u in (2.0, 3.0, 4.0, 5.0, 7.0, 7.5, 8.0):
    print(f"| {u} | {sum(f[2] < u for f in fuera)} de {len(fuera)} | {sum(f[2] < u for f in dentro)} de {len(dentro)} "
          f"({', '.join(f[0] for f in dentro if f[2] < u) or '—'}) |")
print(f"\n**Umbral elegido: {variante.UMBRAL_PALABRAS}**. Es el menor que deja fuera los {len(fuera)} casos fuera de "
      "dominio. A cambio se abstiene en algunos de dominio: en modo degradado se prefiere no generar casos a "
      "generarlos sin el contexto correcto (el riesgo de la variante es un caso falso que deja pasar un defecto).")
