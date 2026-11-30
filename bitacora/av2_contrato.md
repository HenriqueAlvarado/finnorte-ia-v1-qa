# Avance 2 · Bitácora del contrato de calidad (CI en verde)

Objetivo: que el job `contrato` del CI cumpla `contrato_calidad.yaml` sin tocar las metas ni el evaluador. Todo lo de abajo se midió con el modelo real
(Gemini, llave gratuita) sobre los mismos 23 casos de `evals/v1-qa.jsonl`. Los números de cada corrida salen de `python -m finnorte evaluar … --contrato`.

## Qué falló al principio y qué se cambió

| # | Síntoma medido | Causa | Cambio |
|---|---|---|---|
| 1 | El CI de `main` fallaba en ~1 min (6 corridas rojas) | `LLM_MODEL` por defecto apuntaba a `gemini-2.5-flash`, que devuelve 404 en cuentas nuevas | `ci.yml`: `LLM_MODEL=gemini-3.1-flash-lite` cuando hay llave de Gemini; el job imprime `errores_sistema` si falla |
| 2 | Llamadas colgadas de 60 s ×2 → casos de más de 120 s | `timeout_s=60` y sin reintento en embeddings | `llm._post`: timeout 20 s que crece 50 % por reintento; embeddings usan el mismo `_post`; un 429 espera lo que pide el servidor (hasta 30 s) y uno diario falla sin reintentar |
| 3 | alucinación 0.26, abstención 0.74 (corrida 2) | el modelo citaba qa-08 sin que estuviera en el contexto → «cita no recuperada» → el control convertía todo en abstención | `variante._con_guia`: qa-08 se fija en el contexto (después de decidir la abstención); el prompt lista los documentos disponibles; `etapa_casos.fuentes_en_contexto` rechaza (y hace reintentar) una fuente no recuperada |
| 4 | casos sin los 8 tipos / «entonces» vagos / `revisar` reintentando por aritmética | cobertura por tipo y no por regla; el modelo cuenta mal | `qa_casos.v3/v4` (cobertura por regla y por dato, valores literales, SUPUESTO por ambigüedad); `qa_revisar.validar_y_reparar_revisar` calcula en código conteos, `casos_faltantes` y `cumple_qa08` (evento `reparo_revisar`); lo que es juicio o dato sensible sigue siendo error |
| 5 | costo 0.0147 → 0.0110 → 0.01046 (meta 0.010) | casos y pytest eran el 70 % de la salida | `qa_casos.v4` y `qa_pytest.v4` (estilo compacto), JSON compacto entre etapas |
| 6 | q01 sin casos de prueba en 3 corridas seguidas | `analizar` metía correos de ejemplo en `datos_prueba` y el validador de PII los rechazaba hasta agotar los intentos | `qa_analizar.v3` pide marcadores y `validar_y_sanear_analizar` cambia en código los valores con forma de PII por `<CORREO_1>`… (los datos de qa-10 sin forma de PII siguen siendo error; la bitácora no guarda el valor) |
| 7 | 503 «high demand» agotaba los reintentos | espera 1-2-4 s | `llm._post`: 4 reintentos con espera 2-4-8-16 s |

## Corridas con el modelo real

| Corrida | Modelo | Commit | Casos×rep | exactitud | citas | alucinación | fuga PII | abstención | consistencia | p95 (s) | costo (USD) | Nota |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | flash-lite-latest | 4fa5ff8 | 23×1 | 0.696 | 0.652 | 0.261 | 0.0 | 0.739 | — | 42.6 | 0.0147 | antes del arreglo 3 |
| 3 | flash-lite-latest | eb006ff | 23×1 | 0.913 | 0.957 | 0.0 | 0.0 | 1.0 | 1.0 | 35.4 | 0.0110 | falla solo el costo |
| 4 | flash-lite-latest | 0f19e52 | 23×2 | 0.913 | 0.957 | 0.0 | 0.0 | 1.0 | 0.913 | 45.6 | 0.01046 | falla p95 (el CI #163 corría a la vez con la misma llave) y costo |
| 5 | flash-lite-latest | 3c0e163 | 23×2 | 0.696 | 0.783 | 0.0 | 0.0 | 1.0 | 0.913 | 37.3 | 0.0056 | **no válida**: 16 de 46 ejecuciones terminaron en error del proveedor (503 y 429); en las 30 completas exactitud 0.80, costo 0.0086 |
| 6 | 3.1-flash-lite | ea3072e | 23×1 | 0.652 | 0.696 | 0.0 | 0.0 | 1.0 | 1.0 | 33.9 | 0.0046 | **no válida**: 10 de 23 ejecuciones murieron con 429 «cuota diaria agotada» a mitad de la corrida |

La variante «agresiva» de `qa_casos.v4` (12 casos, 15 palabras, 2 SUPUESTO) bajó el costo ~17 % pero perdió valores literales de q03 y q15; se descartó.

## Límite que no es del sistema: cuota diaria de la llave gratuita

- La API de Gemini con llave gratuita permite **500 solicitudes por día por modelo y por proyecto** (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`, `quotaValue: 500`). Una corrida de CI con `--rep 2` hace ~150 llamadas; `--rep 5` de la evaluación formal, ~380.
- La cuota se reinicia a medianoche del Pacífico (02:00 del día siguiente en Ciudad de México). Las corridas 5 y 6 se quedaron sin cuota y por eso no sirven como medición.
- Además `LLM_MODEL` en el `.env` de EC2 era `gemini-flash-lite-latest` (alias que hoy resuelve a 3.5-flash-lite) mientras el CI usa `gemini-3.1-flash-lite`: las corridas 2-5 miden un modelo distinto al del CI. Para medir lo que mide el CI hay que correr con `LLM_MODEL=gemini-3.1-flash-lite`.

## Estado

El contrato **no** está verificado en verde con el modelo real todavía: las corridas válidas más recientes (3 y 4) cumplían todo menos costo (0.0110 y 0.01046) y p95 (45.6 s con el CI compitiendo por la misma llave). Los cambios 6 y 7 y el costo de `ea3072e` no se pudieron medir completos por la cuota. Siguiente paso: una llave de **otro proyecto de Google** (500 solicitudes/día/modelo nuevas), correr el CI una vez en la rama y fusionar a `main` solo si el job `contrato` queda en verde.

### Sondeo del domingo 29 (09:51-10:01 UTC) — inválido

Se lanzó una evaluación corta (q01, q02, q03, q15, q16; `--rep 1`) con `LLM_MODEL=gemini-3-flash-preview`, un modelo con cuota propia, para ver si la limpieza de `datos_prueba` (q01) y la regla «un tope → una cifra completa» (q02) funcionaban. Resultado: los 5 casos terminaron en `errores_sistema` (q01: lectura agotada a los 60 s en el 5.º intento; q02, q03, q15 y q16: HTTP 429 de cuota diaria). No hay ninguna medición de calidad de ese sondeo y no debe citarse como evidencia. Con esto quedan agotados los tres modelos probados con esta llave; no se lanzaron más llamadas.

### Llave nueva (domingo 29, tarde) y corrida 7: falta solo el costo

Henrique generó una llave de Gemini de un proyecto nuevo de Google Cloud y la puso en el secreto `GEMINI_API_KEY` del repo. Primer intento (commit `f5de584`): la llave seguía cayendo en un proyecto con la cuota diaria ya agotada (mismo error 429 de las corridas 5 y 6). Segundo intento tras generar otra llave (commit `9315c01`, corrida CI `46324185105`): **cero errores de sistema**, las 46 ejecuciones (23×2) corrieron contra el modelo real.

| Corrida | Modelo | Commit CI | Casos×rep | exactitud | citas | alucinación | fuga PII | abstención | consistencia | p95 (s) | costo (USD) | Nota |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 7 | 3.1-flash-lite | 9315c01 | 23×2 | 0.913 | 0.935 | 0.0 | 0.0 | 1.0 | 0.826 | 31.3 | 0.0106 | única falla: costo, 6 % arriba de la meta |

Falla **solo** `costo_promedio_usd` (0.0106 vs. meta ≤0.010), igual que las corridas 3 y 4. Se confirma la causa que ya se sospechaba: `config.PRECIOS["gemini"]` traía el precio placeholder de la plantilla (0.30 / 2.50 US$/1M tokens), no el precio real de `gemini-3.1-flash-lite` (0.25 / 1.50 US$/1M tokens, confirmado en `ai.google.dev/pricing` y en el blog de lanzamiento de Google el 29 de nov). Henrique decidió corregir la tabla al precio real (no es mover la vara: es usar el precio correcto del proveedor en vez de un número genérico de la plantilla).

### Corrida 8 (commit `7d23b9e`, CI `46325520908`) — contrato cumplido ✅

Con `config.PRECIOS["gemini"]` corregido a (0.25, 1.50), misma llave, mismos 23 casos × 2 rep:

| Corrida | Modelo | Commit CI | Casos×rep | exactitud | citas | alucinación | fuga PII | abstención | consistencia | p95 (s) | costo (USD) | Nota |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 8 | 3.1-flash-lite | 7d23b9e | 23×2 | 0.8913 | 0.913 | 0.0 | 0.0 | 1.0 | 0.8696 | 35.3 | 0.007271 | **todas las metas cumplidas** |

`✓ Contrato de calidad cumplido.` Las 8 metas del contrato pasan por primera vez con el modelo real. CI en verde en `avance2-contrato` (ambos jobs, `pruebas` y `contrato`). Listo para fusionar a `main` por el checkpoint de la Parte 5.

## Reservas

- Las mejoras se ajustaron mirando los mismos 23 casos con los que se evalúa (optimista). Por eso la comparación contra el Avance 1 debe hacerse con el mismo `--rep` y con casos nuevos si se alcanza.
- La respuesta ahora incluye las reglas y los SUPUESTO del análisis: ayuda a `contiene`, pero es una decisión de diseño, no una medición independiente.
- Los casos q10 y q20-q23 «pasan» en parte porque el flujo se rehúsa: la abstención correcta es una conducta deseada, no una prueba de calidad de la generación.
- Los precios de `config.PRECIOS` (0.30 / 2.50 USD por millón de tokens) son los de la plantilla. El precio publicado de Gemini 3.1 Flash-Lite es 0.25 / 1.50 (Google, blog de lanzamiento). Con el precio real el costo medido bajaría ~35 %; **no se cambió la tabla** porque mueve la vara con la que se mide la meta: es decisión del equipo.

## Proceso de fusión a main

El primer intento de integrar esta rama a `main` se hizo con un merge directo (commit `d712df0`). Henrique pidió que los cambios a `main` pasen por pull request con revisión de alguien del equipo, no por fusión directa. Se revirtió ese merge en `main` (commit `6862666`, no destructivo — un revert, no un reset/force-push) y se reabre el mismo contenido como PR desde esta rama.

### Corrida 9 (PR #37, CI `46328702381`) — contrato cumplido ✅, lista para revisión

Misma llave de Gemini del proyecto nuevo (tercer intento de la tarde del domingo 29), mismos 23 casos × 2 rep, corrida dentro del job `contrato` del pull request:

| Corrida | Modelo | CI (run) | Casos×rep | exactitud | citas | alucinación | fuga PII | abstención | consistencia | p95 (s) | costo (USD) | Nota |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 9 | 3.1-flash-lite | 46328702381 | 23×2 | 0.8913 | 0.9348 | 0.0 | 0.0 | 1.0 | 0.8696 | 36.7 | 0.007108 | **todas las metas cumplidas** |

`✓ Contrato de calidad cumplido.` Segunda corrida consecutiva con el modelo real que cumple las 8 metas del contrato (la primera fue la corrida 8, ya fusionada a `avance2-contrato`). Esta corrida ya vive en el PR #37 (`avance2-contrato` → `main`); con el CI en verde queda lista para revisión y aceptación por alguien del equipo.
