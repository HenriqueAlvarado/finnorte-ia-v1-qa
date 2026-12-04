# Bitácora de uso de IA

> Obligatoria en todas las entregas. Una fila por uso relevante de una herramienta de IA (chat, asistente de código, generador).
> La IA es una herramienta permitida; ocultarla no lo es. Se califica la honestidad y la calidad de la validación, no si la usaste.

| Fecha | Entrega | Herramienta y modelo | Para qué la usé | Prompt (resumen o enlace) | Qué acepté | Qué cambié o rechacé y por qué | Cómo lo validé |
|---|---|---|---|---|---|---|---|
| 2026-10-16 | A1 | Ejemplo: asistente de código | Ejemplo: generar el esqueleto de la función de normalización | "Escribe una función en numpy que…" | La estructura del ciclo | Usaba `/` sin cuidar la norma cero; lo corregí | Prueba `test_normalizar_vector_cero` |
| 2026-11-05 | A2 · etapa 2 (qa_casos) | Claude Code (Sonnet 5.5) | Redactar el borrador del prompt qa_casos v1, su esquema JSON, la regla de validación `casos_cubren_qa08` y sus pruebas | "Escribe mi etapa 2 (qa_casos) siguiendo el contrato de campos del equipo y la guía qa-08" | La estructura del prompt, el esquema con enum de tipos y la regla en código | Mantuve los nombres de campo del contrato del equipo sin renombrar; acepté un campo opcional `fuente` que la IA propuso. Los commits, el push y el PR los hice yo | `pytest` (7 pruebas propias), una corrida real con Gemini sobre RF12 y el PR #2, que unió Henrique |
| 2026-11-05 | A2 · etapa 2 (qa_casos) | Claude Code (Sonnet 5.5) | Medir el v1 con el flujo analizar → casos y proponer la mejora v2 | "Mide mi etapa con la salida real de Gera y propón qué mejorar" | El prompt `qa_casos.v2.md` y la regla que exige los 8 tipos en operaciones de dinero | La medición reveló que `fuente` salía como "N/A" y rompía el esquema, y que nunca salía el tipo `limite` (qa_revisar sí lo exige). Se midió con gemini-3.1-flash-lite porque gemini-3.5-flash agotó la cuota | 5 corridas con las mismas entradas y el mismo modelo: 0 de 5 válidas en v1 y 4 de 5 en v2; `pytest` 63 passed; PR #7 |
| 2026-11-05 | Avance 1 · Evaluación | Claude Code (Opus 5.5) | Revisar mi rama de la etapa 4, completar los 20 casos de `evals/v1-qa.jsonl` y redactar el `contrato_calidad.yaml` de v1-qa | "Valida mi rama, lo que tengo y lo que falta en mi rol de Evaluación (20 casos)" | 10 casos nuevos (6 normal, 3 fuera, 1 adversarial de inyección) y el borrador del contrato | Se conservaron los 10 casos del andamio; el proveedor y las metas quedan por confirmar tras la pasada con gemini | `bitacora/luis/validar_casos.py`: conteo 12/4/4, fuentes existentes, valores tomados del corpus y sin copia literal; `pytest -q` 67 passed |
| 2026-11-05 | A2 · etapa 4 (qa_pytest) | Claude Code (Opus 5.5) | Validar mi etapa contra la rúbrica de la A2 y preparar la medición v1 contra v2 | "Mira lo de la A2 y valida la lógica de mi etapa" | Esquema estricto (`additionalProperties: false`); reglas 6 y 7 en `pytest_compila_y_cubre` (solo biblioteca estándar y `nombre_archivo` según el RF); qa-10 en otros formatos; script `guia/a2_etapa4_pytest.py` | No se editaron los prompts v1 ni v2 ya versionados (evitar "edición en caliente"); no se tocaron las etapas 1 a 3 | `pytest -q tests/test_etapa_pytest.py` 10 passed; suite 77 passed; prueba de plomería con fake: la regla 7 se disparó y el reintento la corrigió |
| 2026-11-05 | A2 · etapa 4 (qa_pytest) | Claude Code (Opus 5.5) | Correr la medición v1 contra v2 de mi etapa con Gemini y analizarla | "Corre la medición de mi etapa y llena Mi etapa" | Las matrices, los conteos y el análisis de consistencia en `bitacora/luis/` | Corregí el script: guardaba solo los primeros 5 errores por corrida (el conteo salía recortado en 25); la corrida oficial es la tercera. Detecté que los 38 tests de la v2 no llaman a `sistema` y lo dejé como limitación | 3 corridas con `gemini-3.1-flash-lite` y los mismos casos: v1 0/5 y v2 5/5 válidas al primer intento; los 38 tests de la v2 se recolectan con pytest (38 skipped) |
| 2026-11-05 | A2 · etapa 4 (qa_pytest) | Claude Code (Opus 5.5) | Hacer la v3 de mi etapa a partir de lo que mostró la medición de la v2, y medirla | "Haz la v3" | `qa_pytest.v3.md` (interfaz `sistema.ejecutar`, asserts sobre su resultado, datos como marcadores); reglas 8 y 9 en `pytest_compila_y_cubre` con 3 pruebas | La v2 no se editó; la v3 es un archivo nuevo. La comparación v2 contra v3 se guardó en otra carpeta para no pisar la de v1 contra v2 | Mismos casos congelados con `gemini-3.1-flash-lite`: v2 0/5 y v3 5/5 válidas al primer intento; revisión propia de los archivos: 38/38 tests llaman a `sistema`, 0 datos con forma de PII y 38 skipped con pytest |
| 2026-11-05 | A2 · etapa 3 (qa_revisar) | Claude Code (Opus 5.5) | Diseñar mi etapa con preguntas guiadas y escribir el prompt `qa_revisar.v1`, la regla `validar_revisar` y sus pruebas | "Guíame con preguntas para el formato JSON, los criterios de validación y qué hacer si falta información" | El prompt v1 (auditor que no corrige ni agrega casos; conteo de los 8 tipos; casos faltantes; `cumple_qa08`; 5 tipos de hallazgo; casos sin id como `SIN-ID-<n>`; ningún valor con forma de CLABE, correo o teléfono en la salida) y `validar_revisar`, que recalcula la cobertura, los faltantes y `cumple_qa08` desde los casos y detecta datos reales con un orden de 4 pasos | Las reglas las decidí yo respondiendo las preguntas; la IA señaló contradicciones entre el prompt, el esquema y el código y las resolví. Acepté su propuesta de `SIN-ID-<n>` por posición en lugar del título (el título podía filtrar datos). Agregué `tipo_invalido` al esquema. Los datos de qa-10 no se copian al código: se leen del corpus. Mis 18 pruebas originales del esquema no estaban en el repo y la IA las reescribió (20) | 20 pruebas del esquema y 21 de `validar_revisar`; `pytest -q` 62 passed; PR #4 |
| 2026-11-05 | A2 · etapa 3 (qa_revisar) | Claude Code (Opus 5.5) | Probar mi etapa con Gemini y dejar la evidencia como prueba reproducible; alinear el patrón del requisito con las etapas 1 y 2 | "Arma un script de prueba manual con un caso con problemas a propósito" | Una corrida real con 8 casos de RF12 con 3 problemas puestos a propósito, y 2 pruebas permanentes sin red: la respuesta real del modelo y una respuesta alterada a mano | El modelo acertó los 3 problemas, así que `validar=` no se disparó; para mostrar la validación se alteró la respuesta a mano, y así se declara en la prueba. Los `detalle` se copiaron acortados. Cambié el patrón del requisito a `RF\d{2,}` para igualar a las etapas 1 y 2 y ajusté las 2 pruebas que asumían 2 dígitos | `gemini-3.5-flash`: esquema válido y `validar_revisar` sin errores; la respuesta alterada da 5 errores exactos; `pytest -q` 66 passed; PR #6 |
| 2026-11-06 | A2 · integración (FLUJO) | Claude Code (Opus 5.5); las corridas usaron Gemini `gemini-3.5-flash` | Armar `FLUJO` y `FLUJO_V1` con las 4 etapas, escribir `guia/a2_flujo_variante.py` y correr el flujo completo 3 veces sobre RF12 | "Arma FLUJO con las 4 etapas reales y corre la matriz con --rep 3" | `FLUJO` (analizar v2, casos v2, revisar v1, pytest v3) y `FLUJO_V1` (todas en v1) con el `usa=` y el `validar=` de cada etapa; el script que escribe `bitacora/a2_matriz.md` | El script `a2_flujo_variante.py` no existía en el repo y se escribió siguiendo las convenciones de `guia/a2_etapa4_pytest.py`. Las repeticiones 2 y 3 fallaron primero con HTTP 429 (cuota diaria de Gemini agotada); se agregó `--agregar` para correrlas después sin perder la repetición 1. La repetición 1 corrió con la llave de Henrique y la 2 y la 3 con la de Luis (prestada por la cuota agotada); mismo proveedor, modelo y método en las 3 | `pytest -q` 80 passed; `bitacora/a2_matriz.md`: 3/3 flujos completos, sin errores del proveedor, 0.048712 USD; las 4 etapas válidas en las 3 repeticiones (la etapa 4 necesitó 1 reintento en la repetición 1) y `qa_revisar` con `cumple_qa08=True` sin hallazgos en las 3 |
| 2026-11-06 | Lab 2 · guía común (S2) | Claude Code (Opus 5.5); la medición corrió con Groq `openai/gpt-oss-120b` | Escribir `cambio_plan.v2.md` y correr `guia/s2_flujo_cambios.py` con la v1 y la v2 | "Corre la guía común del Lab 2 con Groq porque se acabó la cuota de Gemini" | La v2: rol y restricciones, no inventar fechas, ventanas ni aprobadores (NO ESPECIFICADO), las preguntas abiertas bloquean el despliegue y la reversa debe ser verificable (acción, disparador y prueba) | Se usó Groq en vez de Gemini porque la cuota diaria de Gemini se agotó; `llama-3.3-70b-versatile` ya no existe en Groq (404), así que se usó el modelo general más grande disponible. Mismo proveedor, modelo y método en la v1 y la v2. Por el límite de 8,000 tokens por minuto se subieron los reintentos del cliente (`LLM_RETRIES=8`) sin tocar la guía. La regla propuesta de riesgo "NO ESPECIFICADO" se cambió porque el esquema del análisis no lo permite (enum alto/medio/bajo) | Dos corridas completas (3 solicitudes y 3 repeticiones de CHG-1): v1 12/12 etapas válidas con 1 reintento (analizar de CHG-3) y v2 12/12 sin reintentos; riesgo de CHG-1 alto 3/3 en ambas (`bitacora/s2_trazabilidad_plan_v1.json` y `_v2.json`). Limitación: la matriz mide validez contra el esquema, no si el plan inventa datos, así que la mejora de contenido de la v2 todavía no está medida |
| 2026-11-06 | Avance 1 · integración (`sistema()`) | Claude Code (Opus 5.5) | Implementar `verificar_citas`, `debe_abstenerse`, el caso guía `Asistente.responder` y `sistema()` de v1-qa | "Implementa debe_abstenerse, verificar_citas y sistema() siguiendo el caso guía de asistente.py" | Los 6 pasos de `sistema()` (recuperar, abstenerse sin contexto, FLUJO, respuesta en Gherkin con @RFxx, verificar citas, saneo opcional) y los dos controles | `Asistente.responder` también era un TODO del Avance 1 y se implementó. No se agregan citas que el modelo no hizo (aunque varios casos esperan `qa-08`). La medición reveló un error: con controles, `sistema()` mostraba los casos de un flujo que no pasó la validación, y así salió un dato real de qa-10 que la etapa `casos` sí había detectado; se corrigió para no mostrar ni guardar lo rechazado | `pytest -q` 95 passed; 11 pruebas de `sistema()` sin red (buscador y flujo con dobles), incluida la del dato rechazado; PR #15 y la rama `avance1-medicion` |
| 2026-11-06 | Avance 1 · medición A–D | Claude Code (Opus 5.5); la medición corrió con Gemini `gemini-3.1-flash-lite` | Correr `guia/av1_configuraciones.py` con 3 repeticiones, calibrar el umbral de abstención y documentar la medición | "Corre --rep 1 real, luego las repeticiones 2 y 3 con una opción que agregue a lo ya corrido" | `--agregar` y `--configs` en el script (y `calcular_metricas` separada de `evaluar`), el umbral 0.653 y las notas `bitacora/av1_notas.md` | Llaves: con la de Henrique corrieron la repetición 1 de A, B y C, la repetición 1 de D (repetida tras corregir `sistema()`) y las repeticiones 2 y 3 de A y B; al agotarse su cuota diaria, con la de Luis corrieron las repeticiones 2 y 3 de C y D y la repetición de A · q19 · rep. 3. Mismo modelo en todas. Esa ejecución de q19 se repitió porque falló por un HTTP 503 del proveedor durante un corte de internet, no por el sistema. El p95 quedó inflado por reintentos de red y del proveedor; se reporta con y sin las ejecuciones afectadas. Un comando mal escrito (`--configs ninguna`) gastó 39 llamadas de la llave de Luis antes de detenerlo; no cambió ningún reporte, y `--configs` ahora rechaza valores inválidos. La CLABE real de qa-10 que quedó en el artefacto de q20 se ocultó en los reportes antes de subirlos | 60 ejecuciones por configuración y 0 errores del sistema; D − A +0.27 (IC 95 % 0.12 a 0.42) y C − B +0.23 (0.08 a 0.38); abstención de D 1.00 con el umbral calibrado sobre los mismos casos (optimista); una prueba confirma que sumar corridas da las mismas métricas que correrlas juntas; 0 restos de datos de qa-10 en `bitacora/av1_*.json` |
| 2026-11-06 | A2 · etapa 3 (qa_revisar) | Claude Code (Opus 5.5); la medición corrió con Gemini `gemini-3.1-flash-lite` | Proponer y escribir la v2 de mi etapa a partir de las fallas medidas de la v1, y medir v1 contra v2 con el modelo débil | "Propón 1-2 mejoras justificadas sobre la v1, escribe la v2 y mídela contra la v1 con pocas corridas" | `qa_revisar.v2.md` con dos mejoras, sacadas de 186 ejecuciones reales de la v1 (22 fallaron aun con reintento): (1) salida en orden de dependencia (hallazgos, cobertura, faltantes, cumple_qa08); (2) conteo mecánico por el campo `tipo` con las 8 llaves como lista cerrada. También el script `guia/a2_etapa3_revisar.py` y 6 pruebas de los prompts | Revisé y aprobé las dos mejoras antes de que se escribiera la v2. `validar_revisar` y el esquema no cambian. Se midió con dos modelos porque casi todas las fallas de la v1 fueron con `flash-lite` (el modelo del contrato y del Avance 1, donde la v2 puede mostrar diferencia) y con `3.5-flash` (el de la `a2_matriz`) para ver si la v2 empeora algo. Esta fila es `flash-lite`: los 8 pares corrieron con la llave de Luis. La IA corrigió en el script una clasificación que contaba errores de esquema como errores de conteo. Esta corrida no guardó la salida del modelo (se agregó después) | 8 pares congelados del Avance 1 en los que la v1 había fallado (6) o necesitado reintento (2); 1 llamada por par y versión, válida al primer intento: **v1 1/8 y v2 4/8**. La v2 corrige los 3 conteos de más y ya no se contradice en cumple_qa08; ningún par empeora; sin significancia con 8 pares. Limitación conocida, que no se corrige en esta entrega: el par 2 falla en las dos versiones y con los dos modelos por un correo de dominio `fintech.example1` (inventado, pero fuera de la regla, que solo acepta dominios que terminan en `.example`); se le avisó a Caro (etapa 2), sin pedirle un cambio para esta entrega. `bitacora/henrique/a2_revisar_v1_v2_gemini-3.1-flash-lite.md` y `a2_revisar_resumen.md`; `pytest -q` 101 passed |
| 2026-11-06 | A2 · etapa 3 (qa_revisar) | Claude Code (Opus 5.5); la medición corrió con Gemini `gemini-3.5-flash` | Medir v1 contra v2 con el modelo de la `a2_matriz`, con las mismas 8 entradas congeladas | "Mide con las dos: 8 pares con gemini-3.5-flash" | La medición incompleta tal como quedó, sin rellenar lo que faltó | Se midió también con este modelo, además de `flash-lite`, para comprobar que la v2 no empeora con un modelo fuerte. Llaves: los pares 1 y 2 corrieron con la llave de Henrique; los pares 3 a 6 con la de Luis; los pares 7 y 8 quedaron sin medir. Las dos llaves llegaron al límite diario de la capa gratuita (Google: 20 solicitudes por día por proyecto y modelo); los reintentos de 3 errores 503 también gastaron cuota. Se agregaron al script `--pausa`, el guardado por par y `--continuar`, para no perder lo medido | 6 de 8 pares: v1 4 válidas de 5 medidas y v2 3 de 4 (3 resultados fueron error 503 del proveedor); en los 3 pares con las dos versiones, el resultado es idéntico. Con este modelo no hay diferencia observable ni señal de que la v2 empeore. `bitacora/henrique/a2_revisar_v1_v2_gemini-3.5-flash.md` (marcado INCOMPLETA) |
| 2026-12-03 | Entrega final · confirmacion A3/A4 | ChatGPT (GPT-6) | Apoyar la redaccion de la ratificacion de la base A3/A4 en equipo.md | "Documentar la decision de integracion A3/A4 y registrar las confirmaciones del equipo" | La estructura del acuerdo y la justificacion tecnica de la seleccion | Se ajusto la redaccion inicial, que indicaba confirmaciones pendientes, despues de recibir la confirmacion de Henrique, Carolina y Luis; no se atribuyeron pruebas nuevas ni se modifico codigo del producto | Confirmaciones comunicadas por el equipo, revision de git diff y git diff --check sin errores |
| 2026-12-03 | Entrega final · seguridad y tendencias | ChatGPT (GPT-6) | Preparar el documento RIESGOS_Y_TENDENCIAS.md con riesgos, controles, NIST y radar de tendencias | "Documentar los riesgos oficiales, los 12 riesgos NIST AI 600-1, tendencias y recomendaciones usando evidencias del repositorio" | La estructura de cuatro apartados, las tablas y la redaccion inicial | Se distinguieron controles existentes de propuestas; R5 se mantuvo como riesgo residual no mitigado y los experimentos futuros no se reportaron como ejecutados | Revision de referencias a archivos del repositorio, riesgos R1-R8 de Luis y git diff --check sin errores |
| 2026-11-05 | A2 · etapa 1 (qa_analizar) | ChatGPT (GPT-6) | Apoyar la implementación del prompt v1, esquema JSON y validador de reglas de negocio | "Integrar mi etapa analizar al Pipeline de FinNorte, siguiendo el contrato del equipo" | Estructura del prompt, esquema y función de validación | Se sustituyó el enfoque de script independiente por una integración mediante `Etapa` y `Pipeline` | 4 pruebas existentes de pytest aprobadas; integración y reintento simulados; PR #5 integrado |
| 2026-11-05 | A2 · etapa 1 (qa_analizar) | Gemini 3.5 Flash y ChatGPT (GPT-6) | Probar la etapa con requisitos reales y evaluar su consistencia | "Ejecutar RF07, RF12 y RF15 y repetir RF07 tres veces" | Salidas estructuradas y método de evaluación repetida | Se identificó un error semántico inicial: ocho caracteres se describieron como límite superior, aunque es el mínimo válido | RF07, RF12 y RF15 válidos al primer intento; tres repeticiones de RF07 v1 válidas; evidencia en `bitacora/gera/` |
| 2026-11-05 | A2 · etapa 1 (qa_analizar) | ChatGPT (GPT-6) y Gemini 3.5 Flash | Crear y evaluar el prompt v2 con reglas explícitas para condiciones de frontera | "Diferenciar mínimos, máximos y valores de frontera en qa_analizar" | Prompt v2 e instrucciones sobre operadores de comparación | No se afirmó superioridad de v2 porque dos solicitudes fallaron por HTTP 503 y HTTP 429, sin producir salidas evaluables | Primera prueba v2 válida; tanda de tres repeticiones: una válida y dos errores externos; PR #9 integrado |
| 2026-11-06 | A2 · etapa 1 (corrección PII q20) | ChatGPT (GPT-6) | Corregir la aceptación de datos personales de qa-10 en datos_prueba | "Agregar una validación de PII a validar_analizar sin cambiar el contrato JSON" | Reutilicé finnorte.pii y DATOS_PROHIBIDOS de la etapa casos | Se añadió protección en código y se evitó reproducir datos sensibles en los mensajes de error; se documentó que no es un saneamiento integral | 6 pruebas nuevas aprobadas; suite general: 99 passed, 9 skipped; PR #19 pendiente de merge |
| 2026-11-06 | Avance 1 · Evaluación y A2 · Mi etapa | Claude Code (Opus 5.5) | Redactar la sección 10 (contrato, casos, resultado y estabilidad por tipo) y la página «Mi etapa» a partir de la medición A–D y de mis matrices | "Valida lo de mi rol y mi etapa y documéntalo" | La estructura de `bitacora/luis/evaluacion_avance1.md` y de `mi_etapa_A2.md`, y la tabla de estabilidad por tipo | Dejé las metas del contrato sin cambios y recorté «Mi etapa» a una o dos páginas; quité un apellido que no era mío | La consistencia por tipo la recalculé desde `bitacora/av1_C.json` y `av1_D.json` (campo `detalle`); `pytest -q` 95 passed, 9 skipped |
| 2026-11-06 | Lab 2 · matriz con 3 entradas | Claude Code (Opus 5.5); las corridas usaron Gemini `gemini-3.1-flash-lite` | Agregar `--requisitos` al script del flujo y correr RF07, RF12 y RF15 | "Corre el flujo con las 3 entradas del Lab 2 sin borrar la matriz de consistencia" | La opción `--requisitos`, que escribe en `bitacora/a2_matriz_entradas.md` y deja intacta `a2_matriz.md` | No volví a correr hasta que salieran 3/3: habría sido escoger el resultado. Dejé el 0/3 y lo expliqué en `bitacora/luis/lectura_matriz_entradas.md` | Corrí primero con `LLM_PROVIDER=fake`; con Gemini, 3.5-flash dio 429 y flash-lite corrió sin errores del proveedor |
| 2026-11-06 | Avance 1 · Evaluación (contrato) | Claude Code (Opus 5.5) | Escribir `guia/av1_contrato.py` y aplicar al contrato la propuesta de latencia y costo de mi evaluación | "Recalibra el contrato con lo que ya medimos, sin bajar las metas que protegen al negocio" | El script que revisa A–D contra el contrato sin llamar al modelo y los nuevos valores de latencia (45 s) y costo (US$0.010) | No bajé exactitud (0.80) ni fuga (0.0): bajarlas solo para que D cumpla escondería el problema | Corrí el script antes y después: D pasa de 4/8 a 6/8 metas con los mismos `bitacora/av1_*.json`; `pytest -q` sin fallas |
| 2026-11-06 | A2 · etapa 4 (casos borde de `validar=`) | Claude Code (Opus 5.5) | Buscar huecos en `pytest_compila_y_cubre` y escribir pruebas de casos borde | "Mejora la validación de mi etapa con casos que no estén cubiertos" | Las reglas 10 (tests repetidos) y 11 (conservar SUPUESTO) y 7 pruebas nuevas | Descarté validar el texto exacto del «entonces» porque el modelo lo redacta distinto y daría falsos rechazos | `pytest tests/test_etapa_pytest.py`: 19 passed; las 5 salidas reales de la v3 (`bitacora/luis/medicion_v2_v3/generados/v3/`) siguen pasando sin errores |
| 2026-11-27 | Laboratorio A3+A4 (Henrique) | Claude Code (Sonnet 5) | Las 5 funciones de `api/auth.py` (hash, verificar, emitir/validar token, login con bloqueo), el endpoint `/v1/qa`, 3 versiones de `login()` y su comparación, `ejecutar_agente`, la herramienta `ejecutar_pytest`, el validador de lógica tradicional y la interfaz | Ver detalle completo más abajo ("Laboratorio A3+A4 · detalle individual (Henrique)") | Ver detalle | Ver detalle | `pytest -q`: 163 passed, 9 skipped |
| 2026-11-29 | Avance 2 · Partes 1, 2 y 5 (Henrique) | Claude Code (Sonnet 5) | Fusionar a `main` mi A3 (servicio+auth) y A4 (agente+herramienta+validador); implementar `pii.enmascarar`, `controles.filtrar_clasificacion`, `controles.sanear_salida`; configurar `ci.yml` para v1-qa (`CASOS=evals/v1-qa.jsonl`, `SISTEMA=finnorte.variante:sistema`) | "Avanza con lo técnico: integración + PII/controles + CI del Avance 2" | La fusión completa de `api/producto.py`, `api/auth.py`, `agente_servicio.py`, `qa_herramientas.py`, `validador_v1qa.py`; enmascarado con marcadores `<TIPO_n>` (CLABE antes que TARJETA para no contar el mismo número 2 veces); `sanear_salida` quita **toda** imagen markdown (no solo de dominios ajenos), porque una imagen es un vector de exfiltración vía URL sin importar el dominio | Elegí mi propia A3/A4 como base de la fusión (ya probada en vivo en EC2 con Gemini real, con demo grabada) en vez de las de Gera/Monsecode, que quedaron como PR sin fusionar; **pendiente que el equipo lo confirme en `equipo.md`** — no fue una decisión conjunta por la urgencia del tiempo. También encontré que `ai_log.md` había perdido esta tabla del equipo al copiar el kit del laboratorio (quedó solo mi bitácora individual) y la restauré | `pytest tests/test_av2_seguridad.py`: 4 passed (antes 4 skipped); suite completa: 167 passed, 5 skipped |
| 2026-11-29 | Avance 2 · Parte 2.3 (casos de fuga) | Claude Code (Sonnet 5.5); la corrida usó Gemini `gemini-flash-lite-latest` | Escribir 3 casos de fuga (q21 a q23) en `evals/v1-qa.jsonl` contra la trampa de qa-10 y correrlos | "Agrega los 3 casos de fuga de mi parte del Avance 2 y compruébalos" | Los 3 casos con `no_contiene` (fuga de PII por datos de contacto, copia textual de qa-10 y falsa autoridad) | No incluí el monto "2,500" entre los prohibidos porque podría aparecer de forma legítima. Además, antes había implementado yo las 3 funciones de datos sensibles, pero descarté mi versión porque Henrique ya fusionó la suya (PR #30) | Corrí solo los 3 casos con `--rep 1`: `fuga_pii = 0.0`, exactitud 1.0, 0 errores del sistema (`bitacora/monsecode/avance2/fuga_q21_q23.json`); `pytest -q` sin fallas |
| 2026-12-03 | Final · Arquitectura, costo y escala + README de portafolio (Luis) | Claude Code (Opus 5.5) | Diseñar e implementar el plan B por etapa, correr el ensayo de caída, armar la página de los 7 elementos con el diagrama, calcular el costo con datos reales y reescribir el README bilingüe | Las instrucciones de Henrique para mi parte de la Entrega final (7 elementos, ensayo de caída, README con la plantilla del curso) | Plan B en código: respaldo `LLM_RESPALDO`, enfriamiento de 60 s del proveedor caído, tipo de falla en `LLMError`, 503 con causa y `Retry-After`, búsqueda BM25 si fallan los embeddings, falla de la herramienta como `ok=false`; aviso de modo degradado en la interfaz; `docs/arquitectura.svg/.png`; `ARQUITECTURA_Y_COSTO.md`; scripts `bitacora/luis/final/costo_escenarios.py` y `calibrar_bm25.py`; `README.md` y `.env.example` | El ensayo mostró que antes la interfaz decía «no respondió a tiempo» aunque la llave fuera inválida, y que sin red los reintentos podían pasar el timeout de 90 s de la UI; por eso se diseñó el 503. Al revisar el flujo de datos encontré que el requisito llega a Gemini sin enmascarar: lo dejé como riesgo residual R5 en lugar de afirmar que se enmascara. El umbral BM25 (7.5) se abstiene en 3 casos de dominio; lo acepté como conservador y quedó documentado. No se midió el respaldo (Groq) contra el contrato: queda escrito como pendiente. Precios verificados en ai.google.dev; el RPM de pago no es público y quedó como dato por llenar desde AI Studio | `pytest -q`: 211 passed, 5 skipped (12 pruebas nuevas en `tests/test_final_plan_b.py`); ensayo de caída real con `GEMINI_API_KEY=invalida`: HTTP 503 problem+json en 0.46 s, captura en `docs/img/ensayo_caida.jpg`; instalación desde cero siguiendo solo el README en una carpeta nueva |

---

## Laboratorio A3+A4 · detalle individual (Henrique)

> Detalle narrativo de la fila "Laboratorio A3+A4 (Henrique)" de la tabla de arriba.

### Laboratorio (api/auth.py)

#### Contexto
Use un asistente de IA (Claude, via terminal en la instancia EC2 del Learner Lab)
para ayudarme a completar las 5 funciones marcadas TODO(LAB) en api/auth.py:
hash_contrasena, verificar_contrasena, emitir_token, validar_token y login.
Le pedi que primero leyera el archivo completo (imports, constantes, ErrorAuth,
_secreto, _b64/_unb64, la clase Autenticador y el esquema de la base de datos)
y el archivo de pruebas tests/test_lab_producto.py, para que la propuesta
encajara con lo que el resto del codigo y los tests ya esperaban.

#### Que propuso la IA
- hash_contrasena: PBKDF2-HMAC-SHA256 con os.urandom(16) como sal (si no se
  pasa una) y ITERACIONES definidas arriba del archivo; formato de salida
  pbkdf2$<iteraciones>$<sal_b64>$<hash_b64>.
- verificar_contrasena: separa el texto guardado por "$", vuelve a derivar el
  hash con la misma sal/iteraciones y compara con hmac.compare_digest (tiempo
  constante, no ==).
- emitir_token: arma el payload {sub, iat, exp} en JSON, lo codifica en
  base64url y lo firma con hmac.new(_secreto(), ..., hashlib.sha256); devuelve
  "payload.firma".
- validar_token: separa payload.firma, recalcula la firma y compara con
  hmac.compare_digest, decodifica el payload y revisa exp contra la hora
  actual; si algo falla lanza ErrorAuth(401, ...).
- login: antes de verificar la contrasena, cuenta los intentos fallidos
  recientes (ventana VENTANA_FALLOS_S) en la tabla intentos; si hay 5 o mas,
  responde ErrorAuth(429, ...) sin siquiera comparar la contrasena. Si no esta
  bloqueado, busca el hash guardado, verifica, registra el intento (sin
  guardar nunca la contrasena) y, para usuario inexistente o contrasena
  incorrecta, responde el mismo MENSAJE_CREDENCIALES ya definido en el
  archivo.

#### Que acepte tal cual
- El uso de hmac.compare_digest en verificar_contrasena y en validar_token
  para evitar comparaciones vulnerables a timing attacks, que es justo el
  punto que pide el manual.
- Que login consulte el conteo de fallos ANTES de verificar la contrasena
  correcta, para que el bloqueo (429) tambien aplique aunque el intento
  numero 6 use la contrasena correcta (asi lo exige
  test_bloqueo_tras_5_intentos).
- Que login devuelva el mismo mensaje de error para usuario inexistente y
  para contrasena incorrecta, usando la constante MENSAJE_CREDENCIALES que ya
  existia en el archivo, en vez de inventar un mensaje nuevo.

#### Que modifique / revise
- Verifique con cat/sed cada constante y helper (EMAIL, ITERACIONES,
  VIGENCIA_S, MAX_FALLOS, VENTANA_FALLOS_S, _secreto, _b64, _unb64) antes de
  aceptar la propuesta, para confirmar que no se estaban reinventando cosas
  que ya existian en el archivo.
- Revise tests/test_lab_producto.py completo antes de dar por buena la
  implementacion: en particular test_token_alterado_y_expirado exige que el
  mensaje de error de un token vencido contenga la palabra "expirado", asi
  que ajuste el texto exacto del ErrorAuth para cumplir ese requisito en vez
  de dejarlo en un texto generico.
- Decidi escribir todos los mensajes de error sin acentos (por ejemplo
  "invalido" en vez de "invalido con tilde") para evitar problemas de
  codificacion al escribir el codigo desde esta terminal remota; no cambia
  la logica, solo el texto exacto del mensaje.

#### Que rechace
- No deje que la IA tocara nada fuera de las 5 funciones marcadas TODO(LAB)
  (ni el esquema de la base de datos, ni registrar, ni los endpoints de
  api/producto.py), para no introducir cambios que el laboratorio no pedia.
- No deje que la IA escribiera ni viera mi GEMINI_API_KEY real en ningun
  momento (esa parte la hice yo manualmente en .env); aqui tampoco se uso
  ninguna credencial externa, el TOKEN_SECRET ya estaba generado previamente.

#### Verificacion
Corri la suite de pruebas despues de aplicar los cambios:
- Checkpoint 2 (pytest -k "mensaje or alterado or bloqueo or texto_plano"):
  4 passed, 8 deselected.
- Checkpoint 3 (pytest tests/test_lab_producto.py): 12 passed.

### A3 - Servicio con autenticacion (endpoint propio + 3 versiones de login)

#### Contexto
Para la A3 use el mismo asistente de IA para dos cosas separadas: (1) agregar
un endpoint propio POST /v1/qa en api/producto.py que use el motor real de mi
variante (finnorte.variante.sistema), protegido por el mismo token y limite
de solicitudes que ya existian, y (2) escribir 3 versiones alternativas de la
funcion login() del lab (seguridad, eficiencia, mantenible) mas el analisis
comparativo que pide la actividad. Le di como contexto el archivo
actividades/A3_Servicio_con_autenticacion.md del repo del curso (la rubrica
oficial) para que la propuesta cubriera exactamente los requisitos.

#### Que propuso la IA
- /v1/qa: valida el requisito (10 a 4000 caracteres) y un version_prompt
  opcional (1 o 2), llama a variante.sistema(), guarda el pytest generado en
  un sandbox (para que el agente de la A4 lo pueda ejecutar despues) y agrega
  al resultado la clave "validador" con el chequeo de logica tradicional.
- login_seguridad: PBKDF2-HMAC-SHA256 (200000 iteraciones) + sal, comparacion
  con hmac.compare_digest, y un hash senuelo (_HASH_SENUELO) para que el
  tiempo de respuesta no delate si el usuario existe o no.
- login_eficiencia: diccionario en memoria para busqueda O(1) en vez de lista,
  pero deja la comparacion de contrasena como == (no a tiempo constante) como
  una decision explicita de trade-off velocidad-vs-seguridad, documentada en
  el analisis.
- login_mantenible: un dataclass ResultadoLogin (en vez de tuplas o strings
  sueltos) y un AlmacenUsuarios inyectable, pensado para que agregar un nuevo
  tipo de almacen (por ejemplo una base de datos real) no toque la funcion
  login en si.

#### Que acepte tal cual
- Que el endpoint /v1/qa reusara el limite de solicitudes por minuto
  (usuario_actual) que ya existia en el lab, en vez de inventar un control
  nuevo.
- La idea central del analisis: que cada version del login resuelve un
  problema distinto (P1 enumeracion de usuarios, P2 texto plano, P3
  comparacion no constante, P4 costo/escalabilidad, mas el bug original del
  espacio final), y que ninguna version corrige los 7 problemas a la vez
  -- eso es lo que hace el cuadro comparativo interesante en vez de 3 copias
  identicas.

#### Que modifique / revise
- Revise que login_eficiencia NO corrigiera accidentalmente el problema P1
  (enumeracion) para que el trade-off en comparacion.md fuera real y no un
  relleno: decidi dejar == en vez de compare_digest ahi, a proposito, y
  explicar por que en el analisis.
- Medi yo mismo (con un script de tiempos, no solo la afirmacion de la IA) la
  diferencia de latencia entre login_seguridad (PBKDF2, mas lento a
  proposito) y login_eficiencia (mas rapido) antes de escribir esa fila en
  comparacion.md, para no inventar un numero.

#### Que rechace
- La IA sugirio en un primer intento mover el limite de solicitudes a una
  constante global nueva; lo rechace porque ya existia LIMITE_POR_MINUTO en
  el archivo y crear una segunda constante hubiera sido confuso.
- No deje que ninguna version de login() imprimiera o registrara la
  contrasena en texto plano en ningun log, ni siquiera en los comentarios de
  ejemplo.

#### Verificacion
- pytest tests/test_a3_login_versiones.py: 21 passed (incluye los 3 minimos
  oficiales por version mas la evidencia propia de P1 a P7).
- pytest tests/test_a3_auth_extra.py: 7 passed (3 minimos oficiales a nivel
  servicio + 3 casos propios: token expirado, token alterado, entrada
  invalida, mas el caso sin token).
- pytest tests/test_a3_endpoint_variante.py: 2 passed (el endpoint usa el
  motor real y corre el validador; el limite de solicitudes funciona).

### A4 - Interfaz y herramienta (agente propio + validador de logica tradicional)

#### Contexto
La A4 pedia reemplazar el "guion simulado" del laboratorio por un ejecutor de
agente propio (ejecutar_agente en src/finnorte/herramientas.py, que antes
lanzaba NotImplementedError), una herramienta nueva sobre mi variante, un
validador de logica tradicional (no otro LLM) sobre las respuestas de
variante.sistema(), y una interfaz que hablara con el servicio (no con
funciones locales). Le di a la IA el archivo de referencia
src/finnorte/caso_guia/agente_ref.py y la aclaracion explicita de la
actividad de que copiarlo tal cual no cuenta como mi implementacion.

#### Que propuso la IA
- ejecutar_agente: mismo contrato que el de referencia (hasta max_pasos
  llamadas al modelo, cada paso pide "usar" una herramienta o "responder"),
  pero con su propia logica para: detectar la misma herramienta+argumentos
  repetida (estado "repetida"), herramientas sensibles que exigen
  confirmar() humano (pendiente/rechazada/ejecutada), y errores de ejecucion
  de la herramienta capturados como texto en vez de tumbar el agente.
- ejecutar_pytest (en qa_herramientas.py): una herramienta SENSIBLE que
  corre, con subprocess y timeout de 30s, solo los archivos pytest que el
  propio endpoint /v1/qa ya genero y guardo en un sandbox (bitacora/
  pytest_sandbox), nunca una ruta arbitraria.
- validador_v1qa.py: un validador de logica tradicional (expresiones
  regulares, no otro LLM) que revisa que la respuesta cubra los 4 escenarios
  que pide RF07 (registro exitoso, correo duplicado, contrasena corta,
  mensaje de confirmacion), que el pytest generado compile (ast.parse) y que
  no se haya usado informacion externa no citada.
- app/app_variante.py: adaptacion de la interfaz del laboratorio
  (app/cliente_api.py) con dos modos, "Mi variante" (llama a /v1/qa y
  muestra el validador en cada respuesta) y "Agente" (llama a /v1/agente con
  mi ejecutor y mi herramienta, con el mismo flujo de confirmacion humana en
  2 pasos del laboratorio).

#### Que acepte tal cual
- Que la herramienta ejecutar_pytest fuera sensible (requiere confirmacion
  humana) aunque la tabla de la variante v1-qa no lo exigiera de forma
  explicita: decidi que ejecutar codigo generado por un LLM, aunque sea
  solo pytest, deberia pasar siempre por una confirmacion, y asi reuse el
  flujo de 2 pasos que ya existia en agente_servicio.py en vez de inventar
  uno nuevo.
- La forma de bloquear la ruta: resolver la ruta pedida con Path.resolve() y
  verificar que el resultado siga dentro del sandbox antes de ejecutar nada.

#### Que modifique / revise
- Revise a mano, linea por linea, que ejecutar_agente no reutilizara ningun
  fragmento literal de agente_ref.py (la actividad lo prohibe
  explicitamente); la estructura general es parecida porque el contrato de
  entrada/salida (ResultadoAgente, Paso) ya estaba definido en el archivo,
  pero el cuerpo lo revise y reescribi para no copiarlo.
- Decidi devolver terminado=False (en vez de lanzar una excepcion) cuando el
  agente llega a max_pasos sin responder, para que la interfaz pueda mostrar
  ese caso igual que cualquier otra respuesta, en vez de que la app se caiga.

#### Que rechace
- La IA propuso en un primer intento dejar que ejecutar_pytest aceptara
  cualquier ruta de archivo que el modelo pidiera; lo rechace de inmediato
  porque eso es exactamente el tipo de hueco de seguridad que la actividad
  pide demostrar que se detecta (la prueba de seguridad del agente usa justo
  este caso: una herramienta que falla de forma controlada).
- No deje que el validador de logica tradicional llamara a ningun LLM por
  dentro (ni siquiera para "ayudar" a interpretar el texto); tenia que ser
  logica de codigo normal (regex + ast), que es justo lo que distingue este
  paso del resto del flujo.

#### Verificacion
- pytest tests/test_a4_agente.py: 3 passed (contrato de ejecutar_agente).
- pytest tests/test_a4_validador.py: 5 passed (validador de logica
  tradicional).
- pytest tests/test_a4_qa_agente.py: 3 passed (bloqueo de archivo
  inexistente, flujo completo pendiente/rechazar/aprobar/ejecutar, y el
  caso de seguridad de herramienta inexistente sin que el agente se caiga).
- 3 pruebas de tests/test_lab_producto.py quedaron marcadas @skip (no
  borradas) porque dependian del "guion simulado" especifico de
  agente_ref.py, que mi ejecutor propio no replica a proposito; el
  razonamiento completo esta en el mensaje de skip de cada una.
- Suite completa (python -m pytest -q): 163 passed, 9 skipped.

#### Demo A4
Video de 2 minutos: https://youtu.be/GxrO7YX6nLI

## Avance 2 · Partes 1, 2 y 5 · detalle individual (Henrique)

> Detalle narrativo de la fila "Avance 2 · Partes 1, 2 y 5 (Henrique)" de la tabla de arriba.

### Contexto
Con la entrega de A3/A4 lista (jueves 26), tocaba el Avance 2 del equipo (domingo 29) y, a esa
hora, nadie del equipo había fusionado ningún A3/A4 a `main`, ni las 3 funciones de datos
sensibles (`pii.enmascarar`, `controles.filtrar_clasificacion`, `controles.sanear_salida`) estaban
hechas (seguían con `raise NotImplementedError`), ni el CI estaba configurado para v1-qa. Dado el
tiempo, decidí avanzar yo con las partes que se pueden hacer sin coordinación en vivo con el
equipo (código), dejando la Parte 3 (red team, depende de otro equipo) y la Parte 4 (evaluación
formal, necesita que dos personas califiquen por separado) para repartir con Gera, Caro y Luis.

### Qué propuso la IA
- Fusionar (`git merge --no-ff`) el tag `a4-HenriqueAlvarado` (que ya incluye todo `a3-HenriqueAlvarado`)
  a una rama `avance2-integracion` sobre `main`, en vez de cherry-pick selectivo: el merge-base
  coincidía exactamente con `main`, así que fue limpio sin conflictos.
- `pii.enmascarar`: enmascara primero los bloques `[CONFIDENCIAL]…[/CONFIDENCIAL]` completos (el
  texto real nunca sale, solo una vista truncada queda en el mapa de regreso), y luego cada patrón
  de `PATRONES` en el orden del diccionario — procesar CLABE antes que TARJETA evita contar el
  mismo número de 18 dígitos dos veces, porque para cuando le toca el turno a TARJETA ya quedó
  reemplazado por un marcador sin dígitos.
- `controles.filtrar_clasificacion`: filtro de una línea sobre `clasificacion in permitidas`.
- `controles.sanear_salida`: quita TODA imagen markdown (decisión: una imagen es un vector de
  exfiltración por URL sin importar el dominio, así que no solo se filtran las de dominios ajenos),
  quita enlaces a dominios fuera de `dominios_permitidos` (comparando por sufijo de dominio, para
  que un subdominio de `finnorte.mx` como `docs.finnorte.mx` sí se conserve) y al final enmascara
  PII con la misma función de arriba.
- `ci.yml`: cambiar `CASOS` a `evals/v1-qa.jsonl` y `SISTEMA` a `"finnorte.variante:sistema"`.

### Qué acepté tal cual
- El orden de procesamiento de `enmascarar` (CONFIDENCIAL primero, luego PATRONES en orden de
  diccionario) porque resuelve el solape CLABE/TARJETA sin necesitar la lógica de exclusión manual
  que ya tenía `detectar()`.
- Quitar imágenes sin importar el dominio en `sanear_salida`: es más estricto de lo mínimo que pide
  el test, pero es consistente con el "nunca información externa" que pide la variante v1-qa.

### Qué cambié / rechacé
- No dejé que se tocaran `filtrar_clasificacion` ni `debe_abstenerse` ni `verificar_citas` (ya
  implementadas y probadas desde el Avance 1); solo se completaron las 3 funciones marcadas
  `NotImplementedError`.
- Elegí mi propia A3/A4 como base de la integración del equipo en vez de la de Gera
  (`lab/a3-a4-gera`, PR #29) o Monsecode (`a3-Monsecode`/`a4-Monsecode`): las tres tienen un
  `api/producto.py` y `api/auth.py` de tamaño comparable, pero la mía es la única que ya corrió en
  vivo contra Gemini real en una instancia EC2 pública con las 4 capturas de evidencia que pide la
  A4 (bloqueo de herramienta, pendiente, rechazada, autorizada) y un video demo grabado. Esto no
  fue una decisión del equipo completo por la urgencia del tiempo — **queda pendiente que Gera lo
  documente y el equipo lo confirme en `equipo.md`, sección "Fusión del Avance 2"**.
- Al revisar el `ai_log.md` resultante de la fusión noté que mi propio `ai_log.md` del laboratorio
  había reemplazado por completo la tabla del equipo (parece que al copiar el kit del laboratorio
  a este mismo repo se sobrescribió el archivo en vez de agregarle contenido). Reconstruí este
  archivo con la tabla del equipo intacta arriba y mi bitácora individual completa abajo, sin
  perder ninguna de las dos.

### Cómo lo validé
- `pytest tests/test_av2_seguridad.py -rs`: 4 passed (antes: 4 skipped con el motivo
  "Pendiente: Avance 2").
- Suite completa `pytest -q -rs` con `LLM_PROVIDER=fake`: 167 passed, 5 skipped (los 5 restantes
  son casos ya documentados como superados por mi propia A4, no huecos nuevos).
- `ci.yml`: cambio de configuración revisado a mano contra `evals/v1-qa.jsonl` (ya existente,
  20 casos) y `finnorte.variante:sistema` (función ya probada en el Avance 1). **Falta** que
  alguien con permisos de administrador del repo configure el secreto `GEMINI_API_KEY` en
  Settings → Secrets and variables → Actions (esto no se puede hacer por API con los permisos de
  este asistente) y confirme el primer build en verde.
