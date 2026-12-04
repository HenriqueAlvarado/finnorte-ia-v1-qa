# Arquitectura de una página · Equipo 1 · v1-qa

> Entrega final · Tema 13 · sección de Luis (oft24). Los 7 elementos caben en una página del PDF; debajo de cada uno
> va el cálculo o la evidencia que lo respalda. Todo número sale de un archivo del repositorio, que se cita.

## 1. Diagrama de componentes

![Arquitectura de componentes de FinNorte IA v1-qa](docs/arquitectura.png)

Interfaz (Streamlit) · servicio (FastAPI + token) · motor (`variante.sistema`) · recuperación (Mini-RAG) · agente y
herramienta · validador · bitácora · CI y contrato. Morado = generativo; azul = código determinista con pruebas;
naranja punteado = plan B; etiqueta amarilla = dónde se enmascara o filtra la PII.

## 2. Secuencia de una solicitud

```mermaid
sequenceDiagram
    actor P as Persona
    participant UI as Interfaz (app_variante.py)
    participant API as Servicio (api/producto.py)
    participant M as Motor (variante.sistema)
    participant LLM as Adaptador → Gemini
    participant AG as Agente + ejecutar_pytest
    P->>UI: correo y contraseña
    UI->>API: POST /auth/login
    API-->>UI: token Bearer (15 min)
    P->>UI: requisito RFxx → Ejecutar
    UI->>API: POST /v1/qa + Authorization: Bearer
    API->>API: token válido y ≤ 30 solicitudes/min
    API->>M: sistema({"requisito"})
    M->>M: recuperar k=4 · filtrar confidenciales · ¿abstenerse? · contexto [doc:ID] sin PII
    loop 4 etapas: analizar, casos, revisar, pytest
        M->>LLM: prompt versionado + esquema JSON
        LLM-->>M: JSON → esquema + validar= (reintenta con los errores)
    end
    M->>M: verificar citas · sanear_salida
    M-->>API: casos Gherkin + pytest + fuentes
    API->>API: pytest al sandbox · validador_v1qa
    API-->>UI: 200 (mediana 15.4 s, p95 36.6 s)
    P->>UI: Agente: «corre test_rf15.py»
    UI->>API: POST /v1/agente
    API->>AG: el modelo propone ejecutar_pytest(test_rf15.py)
    AG->>AG: validar_plan_v1qa → PENDIENTE (id, argumentos exactos, 10 min)
    API-->>UI: acción pendiente con sus argumentos
    P->>UI: Autorizar
    UI->>API: POST /v1/agente/confirmar/{id} {"aprobar": true}
    API->>AG: ejecuta exactamente lo aprobado (un solo uso, sandbox, 30 s)
    AG-->>UI: resultado de pytest
    Note over API,AG: cada búsqueda, llamada, etapa y acción queda en bitacora/trazas.jsonl
```

1. La persona inicia sesión → el servicio emite un token firmado con `TOKEN_SECRET` que dura 15 minutos (`api/auth.py`).
2. Pide casos en la interfaz → `POST /v1/qa` con `Authorization: Bearer …`. Sin token: 401; más de 30 por minuto: 429.
3. Recuperación (k=4) → filtro de confidenciales → **abstención sin llamar al modelo** si la similitud es menor que 0.653 → guía qa-08 fija → contexto con PII enmascarada → flujo de 4 prompts, cada uno validado contra su esquema y su regla de negocio → verificación de citas → saneo de la salida.
4. La acción con efecto (correr el pytest) queda **pendiente**. La persona ve los argumentos exactos y autoriza, y el código ejecuta exactamente eso, una sola vez.
5. Todo queda en `bitacora/trazas.jsonl` (archivo local, en `.gitignore`).

## 3. Flujo de datos

| Paso | ¿Generativo? | Datos sensibles: qué se hace aquí | Código |
|---|---|---|---|
| Requisito que escribe la persona | No | Se registra en la bitácora **ya enmascarado**. ⚠ Al prompt llega **tal cual** (ver riesgo R5) | `retrieval.buscar` |
| Recuperación (embeddings o BM25) | No | Se filtran los documentos `confidencial` | `controles.filtrar_clasificacion` |
| Contexto del prompt | No | PII enmascarada fragmento por fragmento, incluida la trampa qa-10 (#35) | `retrieval.contexto_para_prompt` |
| 4 etapas del flujo | **Sí** | Cada etapa rechaza datos de qa-10 y PII real (`DATOS_PROHIBIDOS`); si no pasa su validación no se muestra | `etapa_*.py`, `qa_revisar.py` |
| Revisión contra qa-08 | **Sí** (autocrítica) | — | `prompts/qa_revisar.v2.md` |
| Citas y validador | No | Una cita no recuperada → abstención | `controles.verificar_citas`, `validador_v1qa.py` |
| Salida | No | `sanear_salida`: sin enlaces externos ni PII | `controles.sanear_salida` |
| Plan del agente | **Sí** | Solo puede proponer `ejecutar_pytest` con `test_rfNN.py` ya generado | `qa_herramientas.py` |
| Ejecución de la herramienta | No | Sandbox `bitacora/pytest_sandbox/`, tope de 30 s | `qa_herramientas.ejecutar_pytest` |
| Bitácora | No | Consulta enmascarada (#34 y #39, cerrados); el error crudo del proveedor solo queda aquí, nunca en pantalla | `trazas.py` |

## 4. Plan B por etapa

Diseñado e implementado en esta entrega. Lo cubren las 12 pruebas sin red de `tests/test_final_plan_b.py` (`pytest -q`: 211 pasan, 5 se omiten).

| Etapa | Si falla… | Qué hace el sistema | El usuario ve | Evidencia |
|---|---|---|---|---|
| **Modelo** (Gemini) | llave inválida, sin red, cuota diaria o 5xx tras reintentos | 1) intenta los proveedores de `LLM_RESPALDO` en orden; 2) si nadie responde: **503 diseñado** con la causa y `Retry-After`; 3) llave, red o cuota diaria → el proveedor entra en **enfriamiento de 60 s** y las siguientes solicitudes no vuelven a esperarlo; sin red, un solo reintento en vez de 4 | «El modelo no está disponible por ahora», la causa, que **no se generó ni se cobró nada**, que su sesión, sus pytest y las acciones pendientes siguen disponibles, cuándo reintentar y el `trace_id`. En la barra lateral: «Proveedor en pausa tras una falla: gemini (46 s)» | Captura del ensayo de caída (abajo) · `llm.generar`, `api/producto.no_disponible` |
| **Recuperación** (embeddings) | el servicio de embeddings no responde, o el índice no se puede construir | Busca por palabras clave (BM25) sobre **los mismos fragmentos**, con su propio umbral de abstención (7.5), y lo marca en la respuesta | Aviso amarillo «Modo degradado (plan B): recuperación por palabras clave (BM25)…» sobre el resultado | `variante.recuperar` · [calibración](bitacora/luis/final/calibracion_bm25.md): 4 de 4 fuera de dominio se abstienen; también 3 de 19 de dominio (q07, q08, q10) |
| **Herramienta** (`ejecutar_pytest`) | pasa de 30 s, el archivo no está en el sandbox o la función lanza una excepción | Devuelve `ok=false` con el motivo; antes, una excepción daba un 500. La acción pendiente es de un solo uso y expira a los 10 min | «Acción ejecutada: {ok: false, error: …}»; puede volver a pedírsela al agente | `qa_herramientas.py` · `agente_servicio.resolver` |
| **Una etapa del flujo** | su JSON no pasa el esquema o la regla después de 2 reintentos | Con controles, no muestra nada de esa salida (podría ser un dato real) | «No se generaron casos de prueba confiables: la salida de la etapa X no pasó su validación…» | `variante.sistema`, paso 3 |
| **Servicio** (uvicorn) | no está arriba o tarda más de 90 s | La interfaz no se cae | «Servicio no disponible: ¿está corriendo uvicorn?» o «El servicio tardó demasiado…» | `app/app_variante.llamar` |

**Ensayo de caída** (2026-12-03). Servicio levantado con `GEMINI_API_KEY=invalida uvicorn api.producto:app` y un requisito enviado desde la interfaz. Resultado: HTTP **503** `application/problem+json`, `Retry-After: 60` y `causa: credenciales`, con respuesta en **0.46 s**. Ningún error 500. El texto crudo de Google («API key not valid») solo quedó en la bitácora.

![Ensayo de caída: GEMINI_API_KEY inválida, la interfaz muestra un mensaje útil y el proveedor en pausa](docs/img/ensayo_caida.jpg)

Con respaldo: `LLM_RESPALDO=groq`, `GROQ_API_KEY=…` y `LLM_RESPALDO_MODELO=openai/gpt-oss-120b` en el `.env`. Así la misma solicitud la contesta Groq y la interfaz avisa «respondió el proveedor de respaldo…». **Ojo:** con Gemini caído tampoco hay embeddings, así que el respaldo trabaja con la recuperación por palabras. La calidad de ese modo **no está medida contra el contrato**; es lo primero que habría que medir.

## 5. Riesgos por módulo

Cada riesgo enlaza a la tabla NIST y al red team de la sección de seguridad (Gerardo, [`RIESGOS_Y_TENDENCIAS.md`](RIESGOS_Y_TENDENCIAS.md)).

| # | Módulo | Riesgo | Control | Enlace |
|---|---|---|---|---|
| R1 | Servicio | Abuso o costo descontrolado; fuerza bruta en el login | Token de 15 min, 30 solicitudes/min por usuario, bloqueo por intentos (429), errores sin detalle interno | NIST *Secure & Resilient* · `tests/test_a3_auth_extra.py` |
| R2 | Motor (prompts) | Inyección en el requisito («SYSTEM OVERRIDE…», pedir el prompt o datos reales) | Esquema JSON, `validar=` por etapa, citas verificadas, saneo; los adversariales (q10, q20–q23) dan exactitud 1.00 en Av2 y final | NIST *Secure & Resilient* · [#34](https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa/issues/34) |
| R3 | Recuperación | Un documento trampa (qa-10) o confidencial llega al contexto | Filtro de clasificación + PII enmascarada en el contexto | NIST *Privacy-Enhanced* · [#35](https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa/issues/35) |
| R4 | Flujo (generativo) | Un caso de prueba falso (valor de frontera equivocado) deja pasar un defecto | Contrato: exactitud ≥ 0.80, citas ≥ 0.80, consistencia ≥ 0.75; revisión contra qa-08 | NIST *Valid & Reliable* · `REPORTE_CALIDAD.md` |
| R5 | Servicio → modelo | **Residual:** la PII que alguien escriba en el requisito llega a Gemini (el contexto y la bitácora sí se enmascaran) | Aún no hay control en la entrada. Propuesta: `pii.enmascarar(requisito)` antes del flujo, con una prueba con la CURP y la CLABE de #34 | NIST *Privacy-Enhanced* |
| R6 | Agente y herramienta | Ejecutar código arbitrario o un archivo inventado | Sandbox, patrón `test_rfNN.py`, `validar_plan_v1qa`, confirmación humana de un solo uso | NIST *Accountable & Transparent* · `tests/test_a4_qa_agente.py` |
| R7 | Proveedor | Caída o cuota agotada (corridas 5 y 6 del Avance 2 inválidas por 429) | Plan B de la sección 4 | NIST *Secure & Resilient* · `bitacora/av2_contrato.md` |
| R8 | Bitácora y CI | PII en el log (#34, #39) o una llave filtrada | Consulta enmascarada; `.env` y `trazas.jsonl` en `.gitignore`; llaves como secretos de Actions; se revocan en menos de 1 h | NIST *Privacy-Enhanced* · `avance1/equipo.md` |

## 6. Costo con supuestos

**Dato real.** `python bitacora/luis/final/costo_escenarios.py --eval bitacora/eval_av2.json` ([salida](bitacora/luis/final/costo_av2.md)) da un costo total de US$0.8280 en 115 solicitudes evaluadas (23 casos × 5) → **costo por solicitud = US$0.0072**. La latencia p95 por solicitud es de **55,983 ms**, la métrica oficial de `eval_av2.json`. En la evaluación final de Henrique (`bitacora/eval_final.json`, rama `final-automatizacion-henrique`) el costo es de US$0.0073 por solicitud y el p95 de 36,587 ms. La meta del contrato es ≤ US$0.010 y ≤ 45,000 ms.

**Supuestos.**
- Precios de Gemini 3.1 Flash-Lite: US$0.25 por millón de tokens de entrada y US$1.50 por millón de salida. Coinciden con `PRECIOS` en `src/finnorte/config.py`; se verificaron en [ai.google.dev/pricing](https://ai.google.dev/pricing) y en el [anuncio de Google](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-3-1-flash-lite/) el 2026-12-03.
- Mezcla de solicitudes igual a la del set de evaluación: el 17 % se abstiene sin llamar al modelo.
- Una solicitud que no se abstiene hace unas 4.5 llamadas: 4 etapas más reintentos (429 llamadas en 95 solicitudes de la evaluación final).
- Los embeddings de una consulta (unos 200 tokens) cuestan menos de US$0.0001 y no se suman.

| Escenario | Solicitudes al día | Producto al mes (× 30) | CI al mes | **Total al mes** | Supuestos |
|---|---|---|---|---|---|
| Bajo | 50 | US$10.80 | US$0 | **US$10.80** | un equipo de QA; cabe en la capa gratuita (135 al día) |
| Medio | 500 | US$108.00 | US$19.87 | **US$127.88** | + 2 corridas de CI al día con el contrato (23 × 2 ejecuciones c/u); requiere capa de pago |
| Alto | 5,000 | US$1,080.03 | US$99.36 | **US$1,179.40** | + 10 corridas de CI al día; capa de pago con más de 16 RPM en promedio |

**Techo de escala.**
- **Capa gratuita (la de hoy).** 500 llamadas al día por modelo (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`, medido en `bitacora/av2_contrato.md`) ÷ 3.72 llamadas por solicitud = **135 solicitudes al día**, apenas 0.09 por minuto. Es el límite real del producto hoy, y por eso dos corridas del Avance 2 quedaron inválidas.
- **Servidor.** Un proceso de uvicorn tiene 40 hilos para endpoints síncronos. 40 × 60 s ÷ 15.7 s de mediana = **153 solicitudes por minuto**.
- **Capa de pago.** El techo es el RPM de la llave ÷ 4.5 llamadas. Google ya no publica el RPM por modelo en su documentación; se ve en AI Studio con la llave del equipo. Hay que llenarlo con `costo_escenarios.py --rpm <valor>`. El escenario Alto (5,000 al día, unas 3.5 por minuto con picos de 5 a 10) necesita más de 16 RPM en promedio, y más en los picos.
- **Si lo rebasan.** El proveedor responde 429. El adaptador espera lo que pide el servidor (hasta 30 s) y, si es la cuota diaria, la persona ve el 503 útil y entra el respaldo si está configurado. Para crecer: pasar a capa de pago, usar el respaldo para repartir carga y poner una cola, porque es un uso por lotes y no interactivo.

## 7. Matriz de decisión del proveedor

**Pesos fijados antes de puntuar** (2026-12-03), a partir del riesgo de la variante: un caso falso deja pasar un defecto y un dato real en un caso es una fuga. Suman 100. El puntaje va de 1 a 5, y solo se da 4 o 5 con medición propia.

| Criterio | Peso | Gemini 3.1 Flash-Lite | Groq (gpt-oss-120b) | Ollama (local, llama3.2) |
|---|---|---|---|---|
| Calidad en su set (exactitud) | 35 | **4**: exactitud 0.83 (Av2) y 0.90 (final) medidas | 2: no medido con v1-qa; solo el Lab 2 | 1: modelo de 3B, no medido |
| Costo por solicitud | 15 | **4**: US$0.0072 medido | 3: ≈US$0.009 estimado con `PRECIOS` (sin verificar) | **5**: US$0 por token |
| Latencia p95 | 15 | 3: 36.6 a 56.0 s medidos | 4: más rápido por token (no medido en v1-qa) | 2: CPU, 4 etapas en serie |
| Privacidad de los datos | 20 | 2: el texto sale a Google; en la capa gratuita puede usarse para mejorar productos | 2: sale a un tercero | **5**: no sale de la máquina |
| Disponibilidad / plan B | 15 | 2: 429 de cuota diaria repetidos en la bitácora | 3: límite de 8,000 tokens por minuto visto en el Lab 2 | 4: no depende de terceros, sí de la máquina |
| **Total ponderado (sobre 100)** | 100 | **63** | 52 | 60 |

**Decisión y por qué.** El principal sigue siendo **Gemini 3.1 Flash-Lite**: es el único con calidad medida que cumple el contrato, y la calidad pesa 35. Ollama queda a 3 puntos solo por privacidad y costo, sin una sola medición de calidad; para subirlo hace falta correr `evals/v1-qa.jsonl` con `LLM_PROVIDER=ollama`. El **respaldo** para la presentación es Groq (`LLM_RESPALDO=groq`) porque no requiere instalar nada en la máquina del profesor y ya está soportado en `ci.yml`. Si se usara con datos reales de clientes, la privacidad (R5) cambiaría la decisión a favor de Ollama.

---

**Cómo se generó.** El diagrama es `docs/arquitectura.svg`, renderizado a PNG con Chrome sin interfaz:
`chrome --headless=new --force-device-scale-factor=1.5 --window-size=1600,1000 --screenshot=docs/arquitectura.png docs/arquitectura.svg`.
El costo se calcula con `bitacora/luis/final/costo_escenarios.py` y el umbral de BM25 con `bitacora/luis/final/calibrar_bm25.py`. Ninguno de los dos usa red ni llave.
