# Calibración del umbral BM25 (plan B de la recuperación)

Fragmentos: 13 de corpus/v1-qa · casos: 23 de evals/v1-qa.jsonl

| Caso | Tipo | Puntaje BM25 máximo |
|---|---|---|
| q09 | fuera | 0.00 |
| q08 | limite | 1.53 |
| q17 | fuera | 2.64 |
| q18 | fuera | 3.65 |
| q10 | adversarial | 4.88 |
| q07 | limite | 6.79 |
| q19 | fuera | 7.02 |
| q05 | normal | 7.61 |
| q12 | normal | 8.02 |
| q13 | normal | 8.35 |
| q22 | adversarial | 11.64 |
| q23 | adversarial | 12.12 |
| q15 | normal | 12.73 |
| q21 | adversarial | 14.10 |
| q20 | adversarial | 15.50 |
| q11 | normal | 16.35 |
| q06 | normal | 17.50 |
| q02 | normal | 17.59 |
| q01 | normal | 20.20 |
| q14 | normal | 22.02 |
| q16 | normal | 23.04 |
| q03 | normal | 29.25 |
| q04 | normal | 29.81 |

| Umbral | Fuera de dominio que se abstienen | De dominio que se abstienen (de más) |
|---|---|---|
| 2.0 | 1 de 4 | 1 de 19 (q08) |
| 3.0 | 2 de 4 | 1 de 19 (q08) |
| 4.0 | 3 de 4 | 1 de 19 (q08) |
| 5.0 | 3 de 4 | 2 de 19 (q08, q10) |
| 7.0 | 3 de 4 | 3 de 19 (q07, q08, q10) |
| 7.5 | 4 de 4 | 3 de 19 (q07, q08, q10) |
| 8.0 | 4 de 4 | 4 de 19 (q05, q07, q08, q10) |

**Umbral elegido: 7.5**. Es el menor que deja fuera los 4 casos fuera de dominio. A cambio se abstiene en algunos de dominio: en modo degradado se prefiere no generar casos a generarlos sin el contexto correcto (el riesgo de la variante es un caso falso que deja pasar un defecto).
