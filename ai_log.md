# Bitácora de uso de IA · A3 de Luis (oft24)

Asistente: Claude Code (Claude Opus 5.5). Fecha: 2026-12-04. Rama `a3-a4-luis`, desde el kit del laboratorio
(commit 682a7ed) con `api/auth.py` regresado al original del kit (5 funciones sin implementar).

Forma de trabajo: el asistente propuso y escribió; Luis tomó las decisiones respondiendo preguntas (muchas en
opciones que mezclaban respuestas correctas e incorrectas) y pidió que el asistente validara y corrigiera sus
respuestas. Cada corrección quedó marcada como tal en `a3/`.

| Paso | Qué hizo la IA | Qué decidió Luis | Qué corrigió la IA a Luis | Evidencia |
|---|---|---|---|---|
| 1 · Diseño | Redactó el prompt con la estructura de Luis (rol → contexto → tarea) y respondió la propuesta | Estructura del prompt; que aguante a mucha gente (la IA eligió 500 al día / 50 simultáneos y Luis lo aprobó) | — | `a3/01_diseno_asistido.md` |
| 2 · Evaluación | Puso los puntos de la propuesta como opciones contra ing-07, SEC-03, SEC-06 y la A3 | 4 fallas (formato de error, rutas sin `/v1/`, 404 vs 401, log con correo); SQLite; riesgo de enumeración | Faltaba el token de 1 h (ing-07: 15 min); bloqueo por cuenta y no por IP | `a3/02_evaluacion_propuesta.md` |
| 3 · Implementación | Escribió las 5 funciones de `api/auth.py`, `Retry-After` y `POST /v1/qa` | 600,000 iteraciones, hash falso para usuarios inexistentes, 5 fallos/15 min, `Retry-After`, entrada solo `requisito` con `RF`, 503 ante falla de Gemini, límite de 30/min | — | `a3/03_implementacion.md` |
| 4 · Análisis del `login()` | Hizo la tabla de problemas | Detectó 2 faltantes (espacio en el mensaje, sin bitácora) y descartó 3 opciones falsas | Faltaron 3 (devuelve textos, sin validar entrada, sin fila de eficiencia); veredicto de *suficiente* a *incompleta* | `a3/04_analisis_login.md` |
| 5 · Tres versiones | Escribió las 3 versiones y sus matrices | Diccionario con hash; búsqueda O(1) con hash precalculado; `Enum` + excepción. Evitó cachear logins y bajar iteraciones | — | `a3/login_*.py` |
| 6 · Pruebas | Generó 8 pruebas; luego agregó las de evidencia | Críticas: consagran el bug, no revisan el mensaje, no prueban el bloqueo. Casos propios: token expirado, alterado, bloqueo con `Retry-After` | "Llaman a Gemini" era falso; faltaba probar el servicio (se agregaron 422 y otros) | `a3/06_pruebas.md`, `tests/test_a3_*.py` (24 passed) |
| 7 · Comparación | **Redactó la tabla de 5 criterios** a partir del código y las pruebas | Las decisiones de la lista aceptado/modificado/descartado son las de los pasos 1 a 6 | — | `a3/07_comparacion.md` |
| 8 · Reflexión | **Redactó la reflexión con el estilo de Luis** a partir de sus decisiones y errores reales en esta sesión | La revisó | — | `a3/08_reflexion.md` |

No se usó ninguna llave de API en el repositorio; `TOKEN_SECRET` se lee de `.env`, que está en `.gitignore`.

# Bitácora de uso de IA · A4 de Luis (oft24)

Asistente: Claude Code (Claude Opus 5.5). Fecha: 2026-12-04. Misma rama `a3-a4-luis`. Corridas con Gemini real
(`gemini-3.1-flash-lite`) usando la llave de Luis desde `.env` (no se subió).

| Paso | Qué hizo la IA | Qué decidió Luis | Qué corrigió la IA | Evidencia |
|---|---|---|---|---|
| 1 · Diseño e interfaz | Escribió `app/app_variante.py` y `POST /v1/qa` sobre el servicio de la A3 | — | — | `a4/01_diseno.md`, capturas |
| 2 · Herramienta y catálogo | Escribió `qa_herramientas.py` (`ejecutar_pytest` sensible con sandbox, sin secretos y 30 s) y el bucle del agente | Agregar `listar_pytest` de lectura; 5 pasos; cortar a la 2.ª repetición | — | `a4/02_catalogo.md` |
| 3 · Validador | Escribió `validar_qa` | Revisar fuentes **y** cifras; mostrar y marcar, no bloquear | — | `a4/03_validador.md` |
| 4 · Errores y refinamiento | Corrió las 5 entradas dos veces, leyó las trazas, clasificó los errores y propuso las 2 mejoras (prompt `qa_analizar` v3 y un reintento más en *revisar*) | — | Ajustó su propio validador (cifras por valor y fronteras de qa-08) y la herramienta (todo *skipped* no es aprobado) | `ronda1.json`, `ronda2.json`, `a4/04_errores_y_refinamiento.md` |
| 5 · Agente y pruebas | Corrió la interfaz real, autorizó y rechazó, tomó las capturas; pasó 3 pruebas del caso guía a la herramienta de v1-qa | — | Corrigió la interfaz: no mostraba el aviso y dejaba el resultado anterior en pantalla | `a4/05_agente_confirmacion.md`, `tests/test_a4_qa.py` |
| 6 · Matriz | **La redactó** | — | — | `a4/06_matriz_trazabilidad.md` |
| 7 · Reflexión | **La redactó con el estilo de Luis** | Pendiente de revisar | — | `a4/07_reflexion.md` |

Las mejoras del paso 4 las propuso y aplicó la IA a partir de las trazas; en el documento se presentan como trabajo
del sistema, no como decisión de Luis. Suite completa al cierre: 173 passed, 9 skipped.

Video demo de la A4 (grabado por Luis): https://youtu.be/4sW_4NycNiE
