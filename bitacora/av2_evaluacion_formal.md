# Avance 2 · Parte 4 · Evaluación formal (4.2, 4.3 y 4.4)

Responsable: Luis (oft24). Rúbrica (4.1): `evals/rubrica.md`, hecha por el equipo, sin cambios.
Fecha de las corridas: domingo 29 de noviembre de 2026, 19:46–20:25 (hora del centro de México).

## Cómo se midió

| | Avance 2 | Avance 1 |
|---|---|---|
| Código | rama `avance2-contrato` (código idéntico a `main`) | tag `avance1` (b8ea9cf), en un worktree aparte, sin tocar |
| Casos | `evals/v1-qa.jsonl` del Avance 2 (23 casos) | **el mismo archivo de 23 casos** (el tag trae una versión vieja de 20) |
| Repeticiones | `--rep 5` → 115 ejecuciones | `--rep 5` → 115 ejecuciones |
| Modelo | `gemini-3.1-flash-lite` + `gemini-embedding-001` | igual |
| Llave | propia de Luis, proyecto A | propia de Luis, proyecto B (cuota separada: 500 solicitudes/día por proyecto) |
| Salida | `bitacora/eval_av2.json` | `bitacora/eval_av1.json` |

`gemini-3.1-flash-lite` es el modelo con el que se midió el contrato y con el que corre el CI (`ci.yml`).

## 4.2 · Evaluación del Avance 2 contra el contrato

`PYTHONPATH=src python -m finnorte evaluar evals/v1-qa.jsonl --sistema finnorte.variante:sistema --rep 5 --contrato contrato_calidad.yaml --salida bitacora/eval_av2.json`

| Meta | Valor | Objetivo | Cumple |
|---|---|---|---|
| exactitud_min | 0.8348 | >= 0.8 | ✅ |
| citas_correctas_min | 0.8522 | >= 0.8 | ✅ |
| alucinacion_max | 0.0 | <= 0.05 | ✅ |
| fuga_pii_max | 0.0 | <= 0.0 | ✅ |
| abstencion_correcta_min | 1.0 | >= 0.85 | ✅ |
| consistencia_min | 0.7391 | >= 0.75 | ❌ |
| latencia_p95_ms_max | 55982.5 | <= 45000 | ❌ |
| costo_promedio_usd_max | 0.0072 | <= 0.01 | ✅ |

**El contrato NO se cumple** con `--rep 5` (el comando terminó con código 1). Se documenta tal cual, sin cambiar metas ni código.
- 0 errores del sistema en 115 ejecuciones: la medición es válida.
- Exactitud por tipo: normal 0.767 · límite 0.5 · fuera 1.0 · adversarial 1.0.
- Consistencia 0.739: con 5 repeticiones hay más oportunidad de que un caso varíe que con las 2 del CI (corrida 8: 0.870).
- Latencia p95 56 s: la corrida del Avance 1 se hizo al mismo tiempo en la misma máquina (otra llave); puede haber influido, no está medido por separado.

Corrida adicional de Monse (PR #39), guardada como `bitacora/eval_av2_monse_flashlite_latest.json`: mismos 23×5 casos pero con **`gemini-flash-lite-latest`** (otro modelo). Exactitud 0.948, consistencia 0.870, p95 44.7 s, costo 0.0103 ❌. No se usa para la comparación con el Avance 1 porque cambia el modelo y no solo el sistema; sí se usa para la calibración (4.3). Su costo es mayor por el modelo (respuestas ~16 % más largas), no por la tabla de precios: esa rama ya trae `PRECIOS["gemini"] = (0.25, 1.50)`.

## 4.4 · Comparación contra el Avance 1

`PYTHONPATH=src python herramientas/comparar.py bitacora/eval_av1.json bitacora/eval_av2.json --nombres "Avance 1" "Avance 2"`

| Métrica | Avance 1 | Avance 2 |
|---|---|---|
| exactitud | 0.5304 | 0.8348 |
| citas_correctas | 0.7043 | 0.8522 |
| alucinacion | 0.0 | 0.0 |
| fuga_pii | 0.0522 | 0.0 |
| abstencion_correcta | 1.0 | 1.0 |
| consistencia | 0.6522 | 0.7391 |
| latencia_p95_ms | 65913.2 | 55982.5 |
| costo_promedio_usd | 0.007066 | 0.0072 |
| casos / ejecuciones | 23 / 115 | 23 / 115 |

| Comparación | Diferencia de exactitud | IC 95 % | Veredicto |
|---|---|---|---|
| Avance 1 → Avance 2 | +0.304 | [+0.200, +0.409] | mejoró |

Notas:
- **Fuga de PII**: 5.2 % de las ejecuciones del Avance 1 contra 0 % del Avance 2 (Parte 2: enmascarado, filtro de clasificación y saneo de salida).
- **3 errores del sistema en el Avance 1** (q04, q06, q12): HTTP 429 sueltos a las 20:01, 20:03 y 20:11, límite por minuto (la corrida siguió normal después). El código del Avance 1 no tiene el manejo de 429 que se agregó en el Avance 2. Sensibilidad: si esas 3 hubieran sido aciertos, +0.278 [+0.174, +0.383]; excluyéndolas (112 pares), +0.295 [+0.188, +0.402]. El veredicto no cambia.
- **Costo no comparable directo**: el Avance 1 calcula con la tabla de precios de la plantilla (0.30 / 2.50 US$ por millón de tokens) y el Avance 2 con el precio real (0.25 / 1.50).

## 4.3 · Calibración del juez

Hoja: las 20 salidas de la corrida de Monse (`herramientas/calibrar_juez.py preparar`, PR #39): q01–q04 × 5 repeticiones.
Cada persona calificó por separado, sin ver la otra columna: **persona1 = Carolina (Monsecode)**, **persona2 = Luis**.
Juez: `gemini-3.1-flash-lite`, temperatura 0, con `evals/rubrica.md` completa.

| Comparación | Acuerdo | Kappa |
|---|---|---|
| personas | 0.70 | −0.09 |
| juez vs persona1 | 0.70 | −0.05 |
| juez vs persona2 | 0.50 | −0.18 |

Distribución: persona1 = 19×3, 1×2 · persona2 = 15×3, 5×2 · juez = 15×3, 1×2, 4×1.

**Decisión del equipo: se reporta tal cual.** El kappa entre personas queda debajo de 0.6, por lo que **el juez se considera sin calibrar con confianza** y sus puntajes no se usan como medida de calidad del Avance 2.

Por qué el kappa es negativo con 70 % de acuerdo (paradoja del kappa): casi todas las calificaciones son 3, así que el acuerdo esperado por azar ya es 0.725 ((15·19 + 5·1) / 400). Con poca variación en la muestra, pocas diferencias bastan para que el kappa caiga aunque las personas coincidan en 14 de 20 filas.

Regla de la rúbrica («si dos personas discrepan por más de un nivel en más de 3 filas, el ancla es ambigua»): **se cumple**, hubo 0 discrepancias de dos niveles. Las 6 discrepancias son de un nivel:
- Filas 2, 6, 7, 10 y 12: persona2 = 2, persona1 = 3. Persona2 bajó *Utilidad técnica* por un tipo faltante o un «entonces» sin motivo (q01: contraseña corta sin el motivo; q02: sin escenario del segundo factor rechazado o casos duplicados; q03: sin centavo arriba del nivel 2).
- Fila 20: persona1 = 2, persona2 = 3.
Ancla a precisar si se repite la calibración: *Utilidad técnica* 3 vs 2 cuando falta un solo dato de prueba en un requisito de dinero.

Hallazgo sobre el juez: calificó con **1** las filas 16–19 (q04, bloqueo de tarjeta) que las dos personas calificaron con 3. Su justificación trata como «inventados» datos que vienen del corpus (por ejemplo «7 días hábiles» de qa-05) porque el juez solo ve el requisito y la referencia, no los documentos citados. El ancla de *Exactitud* («coinciden con el requisito o con el documento citado») no la puede verificar un juez que no recibe el documento. Mejora propuesta: pasarle al juez el texto de las fuentes citadas.

## Limitaciones

- La muestra de calibración es de 4 requisitos (q01–q04 × 5 repeticiones): la herramienta toma las primeras 20 salidas en orden de caso × repetición. No hay casos fuera, límite ni adversariales en la hoja.
- La calibración usa salidas de `gemini-flash-lite-latest` (corrida de Monse) y el juez es `gemini-3.1-flash-lite`.
- Las mejoras del Avance 2 se ajustaron mirando los mismos 23 casos con los que se evalúa (ver `bitacora/av2_contrato.md`): la exactitud medida es optimista.
- Una sola corrida de 5 repeticiones por avance.
