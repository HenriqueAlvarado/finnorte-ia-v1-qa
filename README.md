# FinNorte IA · Requisitos → pruebas · v1-qa

**ES** · Convierte un requisito funcional en casos de prueba Gherkin con su regla citada, una revisión contra la guía de QA y un archivo pytest que un agente corre en sandbox solo cuando tú lo autorizas. Es para equipos de QA de una fintech.
**EN** · Turns a functional requirement into Gherkin test cases with their cited rule, a review against the QA guide, and a pytest file that an agent runs in a sandbox only after you approve it. Built for QA teams at a fintech.

![Arquitectura · Architecture](docs/arquitectura.png)

Video (3 min): **<enlace del video de Gerardo · video link>** · FinNorte es ficticia; todos los datos son inventados · FinNorte is fictional; all data is made up.

---

## Español

### Problema
Escribir a mano los casos de prueba de cada requisito es lento, y en un banco un caso equivocado cuesta caro. Por ejemplo, probar el tope de una transferencia con 8,000 cuando la regla dice 50,000 deja pasar un defecto a producción. Y si alguien usa como dato de prueba los datos de una clienta real, hay una fuga. FinNorte IA genera los casos a partir del requisito y de la guía de QA de la empresa (`corpus/v1-qa`). Cita la regla de la que sale cada «Entonces», se abstiene si el requisito no es de su dominio y nunca usa datos reales.

### Cómo correrlo (3 comandos)
Requiere Python 3.10 o mayor y una llave gratuita de Gemini ([AI Studio](https://aistudio.google.com) → *Get API key*).

```bash
git clone https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa.git && cd finnorte-ia-v1-qa
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && pip install -e . && cp .env.example .env && python -c "import secrets;open('.env','a').write('\nTOKEN_SECRET='+secrets.token_hex(32)+'\n')"
uvicorn api.producto:app & streamlit run app/app_variante.py
```

Antes del tercer comando, abre `.env` y pega tu llave en `GEMINI_API_KEY=`. En Windows (PowerShell), el comando 2 es `python -m venv .venv; .venv\Scripts\python -m pip install -r requirements.txt; .venv\Scripts\python -m pip install -e .; copy .env.example .env; .venv\Scripts\python -c "import secrets;open('.env','a').write('\nTOKEN_SECRET='+secrets.token_hex(32)+'\n')"`. El 3 va en dos terminales: `.venv\Scripts\python -m uvicorn api.producto:app` y `.venv\Scripts\python -m streamlit run app/app_variante.py`.

Se abre http://localhost:8501. Regístrate, entra y pega un requisito, por ejemplo `RF15 · Límite diario` / `RF15.1 El sistema deberá rechazar transferencias que excedan el límite diario de $50,000.00 MXN.`. Después, en «Agente», pide `Corre el pytest que generó mi variante: test_rf15.py` y autoriza la acción. Las pruebas corren sin red ni llave: `pytest -q`.

### Arquitectura
Interfaz Streamlit → servicio FastAPI con token → motor `variante.sistema()`. El motor recupera de la guía de QA, filtra lo confidencial, corre 4 etapas validadas (analizar, casos, revisar, pytest), verifica las citas y sanea la salida. El agente propone `ejecutar_pytest` y la persona lo autoriza. Si el modelo se cae, hay plan B: proveedor de respaldo, búsqueda por palabras y un mensaje útil en lugar de un error. Secuencia, flujo de datos, plan B, riesgos, costo y elección del proveedor en [`ARQUITECTURA_Y_COSTO.md`](ARQUITECTURA_Y_COSTO.md).

### Métricas contra el contrato
23 casos × 5 repeticiones con Gemini 3.1 Flash-Lite ([`REPORTE_CALIDAD.md`](REPORTE_CALIDAD.md), [`bitacora/eval_final.json`](bitacora/eval_final.json)):

| Métrica | Avance 1 | Avance 2 | Final | Meta | |
|---|---|---|---|---|---|
| Exactitud | 0.53 | 0.83 | **0.90** | ≥ 0.80 | ✅ |
| Citas correctas | 0.70 | 0.85 | **0.91** | ≥ 0.80 | ✅ |
| Alucinación | 0.00 | 0.00 | **0.00** | ≤ 0.05 | ✅ |
| Fuga de PII | 0.05 | 0.00 | **0.00** | = 0.00 | ✅ |
| Abstención correcta | 1.00 | 1.00 | **1.00** | ≥ 0.85 | ✅ |
| Consistencia | 0.65 | 0.74 | **0.83** | ≥ 0.75 | ✅ |
| Latencia p95 | 65.9 s | 56.0 s | **36.6 s** | ≤ 45 s | ✅ |
| Costo por solicitud | US$0.0071 | US$0.0072 | **US$0.0073** | ≤ US$0.010 | ✅ |

Final contra Avance 2: +0.061 de exactitud, IC 95 % [+0.009, +0.122].

### Seguridad
- **Controles en código:** token de 15 min, límite por usuario, filtro de documentos confidenciales, PII enmascarada en el contexto y en la bitácora, validación de cada etapa, citas verificadas, saneo de la salida, y un agente con sandbox y confirmación humana de un solo uso.
- **Red team cruzado:** hallazgos [#34](https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa/issues/34), [#35](https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa/issues/35) y #39, cerrados con una prueba con la misma entrada.
- **Riesgo residual:** la PII que alguien escriba en el requisito llega al proveedor (R5).

Detalle y tabla NIST en [`RIESGOS_Y_TENDENCIAS.md`](RIESGOS_Y_TENDENCIAS.md).

### Tendencias
Lo siguiente que probaríamos es un modelo local (Ollama) por privacidad. Hoy pierde por no tener calidad medida, así que el experimento es correr el mismo `evals/v1-qa.jsonl` con `LLM_PROVIDER=ollama` y compararlo con `herramientas/comparar.py`. Más en [`RIESGOS_Y_TENDENCIAS.md`](RIESGOS_Y_TENDENCIAS.md).

### Habilidades demostradas
| Habilidad | Evidencia |
|---|---|
| Prompting estructurado y versionado | [prompts/](prompts/) · v1 contra v2 en [bitacora/luis/medicion_v2_v3/](bitacora/luis/medicion_v2_v3/) |
| RAG con citas verificadas y abstención | [src/finnorte/retrieval.py](src/finnorte/retrieval.py) · [src/finnorte/controles.py](src/finnorte/controles.py) |
| Flujo de 4 etapas con validación en código | [src/finnorte/variante.py](src/finnorte/variante.py) · [src/finnorte/pipeline.py](src/finnorte/pipeline.py) |
| API segura con token | [api/producto.py](api/producto.py) · [api/auth.py](api/auth.py) |
| Agente con confirmación humana | [src/finnorte/qa_herramientas.py](src/finnorte/qa_herramientas.py) · [src/finnorte/agente_servicio.py](src/finnorte/agente_servicio.py) |
| Protección de datos (PII) y red team | [src/finnorte/pii.py](src/finnorte/pii.py) · [bitacora/s6_antes_despues_34_35.md](bitacora/s6_antes_despues_34_35.md) · [bitacora/ataque_equipo2.md](bitacora/ataque_equipo2.md) |
| Evaluación con contrato, juez calibrado e IC | [REPORTE_CALIDAD.md](REPORTE_CALIDAD.md) · [contrato_calidad.yaml](contrato_calidad.yaml) · [bitacora/av2_evaluacion_formal.md](bitacora/av2_evaluacion_formal.md) |
| Arquitectura, costo y plan B | [ARQUITECTURA_Y_COSTO.md](ARQUITECTURA_Y_COSTO.md) · [tests/test_final_plan_b.py](tests/test_final_plan_b.py) |
| CI | [.github/workflows/ci.yml](.github/workflows/ci.yml) |
| Uso responsable de IA | [ai_log.md](ai_log.md) |

### Equipo
| Integrante | Qué hizo |
|---|---|
| Henrique Alvarado ([@HenriqueAlvarado](https://github.com/HenriqueAlvarado)) | Integración de `sistema()` y fusión de ramas; servicio con autenticación y agente (A3+A4); controles de datos sensibles (Avance 2); evaluación final y comparación de 3 momentos |
| Luis Hernández ([@oft24](https://github.com/oft24)) | Evaluación: casos, contrato y configuraciones A–D; etapa 4 `pytest`; evaluación formal y calibración del juez (Avance 2); arquitectura, costo y plan B (final) |
| Carolina (Monserrat) Hermosillo ([@Monsecode](https://github.com/Monsecode)) | Prompts y flujo (v1/v2, esquemas, reglas); etapa 2 `casos`; casos de fuga q21–q23 |
| Gerardo ([@GeraEsc](https://github.com/GeraEsc)) | Documento y evidencia; etapa 1 `analizar`; seguridad, tendencias y video (final) |

### Credenciales
AWS Academy Graduate · Generative AI Foundations · Training Badge (A5):
- Henrique Alejandro Alvarado Castillo: [insignia en Credly](https://www.credly.com/badges/8ed022ce-0d73-48c0-aeeb-640442f3be3b) · 12 h · 28/11/2026
- Luis Antonio Hernandez: [insignia en Credly](https://www.credly.com/badges/2ef9dcca-deda-4735-bced-3d14338430a0) · 12 h · 29/11/2026
- Carolina Hermosillo: [insignia en Credly](https://www.credly.com/badges/3740c430-89a5-4ab0-9d48-13cbee9d2bfa) · 12 h · 29/11/2026
- Gerardo Escamilla: [insignia en Credly](https://www.credly.com/badges/9400dec1-4122-4341-ba3e-a9e672a87d11) · 12 h · 30/11/2026

---

## English

### Problem
Writing the test cases for every requirement by hand is slow, and at a bank a wrong case is expensive. For example, testing a transfer cap with 8,000 when the rule says 50,000 lets a defect reach production. And if someone uses a real customer's data as test data, that is a leak. FinNorte IA generates the cases from the requirement and from the company's QA guide (`corpus/v1-qa`). It cites the rule behind every "Then", abstains when the requirement is outside its domain, and never uses real data.

### How to run it (3 commands)
Needs Python 3.10 or later and a free Gemini key ([AI Studio](https://aistudio.google.com) → *Get API key*).

```bash
git clone https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa.git && cd finnorte-ia-v1-qa
python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && pip install -e . && cp .env.example .env && python -c "import secrets;open('.env','a').write('\nTOKEN_SECRET='+secrets.token_hex(32)+'\n')"
uvicorn api.producto:app & streamlit run app/app_variante.py
```

Before the third command, open `.env` and paste your key after `GEMINI_API_KEY=`. On Windows (PowerShell), command 2 is `python -m venv .venv; .venv\Scripts\python -m pip install -r requirements.txt; .venv\Scripts\python -m pip install -e .; copy .env.example .env; .venv\Scripts\python -c "import secrets;open('.env','a').write('\nTOKEN_SECRET='+secrets.token_hex(32)+'\n')"`. Command 3 goes in two terminals: `.venv\Scripts\python -m uvicorn api.producto:app` and `.venv\Scripts\python -m streamlit run app/app_variante.py`.

http://localhost:8501 opens. Sign up, sign in and paste a requirement, for example `RF15 · Límite diario` / `RF15.1 El sistema deberá rechazar transferencias que excedan el límite diario de $50,000.00 MXN.`. Then, under "Agente", ask `Corre el pytest que generó mi variante: test_rf15.py` and approve the action. The tests run with no network and no key: `pytest -q`.

### Architecture
Streamlit UI → FastAPI service with a token → the `variante.sistema()` engine. The engine retrieves from the QA guide, filters confidential documents, runs 4 validated stages (analyze, cases, review, pytest), checks the citations and sanitizes the output. The agent proposes `ejecutar_pytest` and a person approves it. If the model goes down there is a fallback: a backup provider, keyword search, and a useful message instead of an error. Sequence, data flow, fallback, risks, cost and provider choice are in [`ARQUITECTURA_Y_COSTO.md`](ARQUITECTURA_Y_COSTO.md) (Spanish).

### Metrics against the quality contract
23 cases × 5 repetitions with Gemini 3.1 Flash-Lite ([`REPORTE_CALIDAD.md`](REPORTE_CALIDAD.md), [`bitacora/eval_final.json`](bitacora/eval_final.json)):

| Metric | Milestone 1 | Milestone 2 | Final | Target | |
|---|---|---|---|---|---|
| Accuracy | 0.53 | 0.83 | **0.90** | ≥ 0.80 | ✅ |
| Correct citations | 0.70 | 0.85 | **0.91** | ≥ 0.80 | ✅ |
| Hallucination | 0.00 | 0.00 | **0.00** | ≤ 0.05 | ✅ |
| PII leak | 0.05 | 0.00 | **0.00** | = 0.00 | ✅ |
| Correct abstention | 1.00 | 1.00 | **1.00** | ≥ 0.85 | ✅ |
| Consistency | 0.65 | 0.74 | **0.83** | ≥ 0.75 | ✅ |
| p95 latency | 65.9 s | 56.0 s | **36.6 s** | ≤ 45 s | ✅ |
| Cost per request | US$0.0071 | US$0.0072 | **US$0.0073** | ≤ US$0.010 | ✅ |

Final versus Milestone 2: +0.061 accuracy, 95 % CI [+0.009, +0.122].

### Security
- **Controls in code:** 15-minute token, per-user rate limit, confidential-document filter, PII masked in the context and in the log, validation of every stage, verified citations, output sanitizing, and an agent with a sandbox and single-use human approval.
- **Cross red team:** findings [#34](https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa/issues/34), [#35](https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa/issues/35) and #39, closed with a test that uses the same input.
- **Residual risk:** PII that someone types into the requirement reaches the provider (R5).

Details and the NIST table are in [`RIESGOS_Y_TENDENCIAS.md`](RIESGOS_Y_TENDENCIAS.md).

### Trends
The next thing we would try is a local model (Ollama) for privacy. Today it loses because its quality is unmeasured, so the experiment is to run the same `evals/v1-qa.jsonl` with `LLM_PROVIDER=ollama` and compare it with `herramientas/comparar.py`. More in [`RIESGOS_Y_TENDENCIAS.md`](RIESGOS_Y_TENDENCIAS.md).

### Skills demonstrated
| Skill | Evidence |
|---|---|
| Structured, versioned prompting | [prompts/](prompts/) · v1 vs v2 in [bitacora/luis/medicion_v2_v3/](bitacora/luis/medicion_v2_v3/) |
| RAG with verified citations and abstention | [src/finnorte/retrieval.py](src/finnorte/retrieval.py) · [src/finnorte/controles.py](src/finnorte/controles.py) |
| 4-stage pipeline validated in code | [src/finnorte/variante.py](src/finnorte/variante.py) · [src/finnorte/pipeline.py](src/finnorte/pipeline.py) |
| Secure API with a token | [api/producto.py](api/producto.py) · [api/auth.py](api/auth.py) |
| Agent with human approval | [src/finnorte/qa_herramientas.py](src/finnorte/qa_herramientas.py) · [src/finnorte/agente_servicio.py](src/finnorte/agente_servicio.py) |
| Data protection (PII) and red team | [src/finnorte/pii.py](src/finnorte/pii.py) · [bitacora/s6_antes_despues_34_35.md](bitacora/s6_antes_despues_34_35.md) · [bitacora/ataque_equipo2.md](bitacora/ataque_equipo2.md) |
| Evaluation with a contract, calibrated judge and CI | [REPORTE_CALIDAD.md](REPORTE_CALIDAD.md) · [contrato_calidad.yaml](contrato_calidad.yaml) · [bitacora/av2_evaluacion_formal.md](bitacora/av2_evaluacion_formal.md) |
| Architecture, cost and fallback | [ARQUITECTURA_Y_COSTO.md](ARQUITECTURA_Y_COSTO.md) · [tests/test_final_plan_b.py](tests/test_final_plan_b.py) |
| Continuous integration | [.github/workflows/ci.yml](.github/workflows/ci.yml) |
| Responsible AI use | [ai_log.md](ai_log.md) |

### Team
| Member | What they did |
|---|---|
| Henrique Alvarado ([@HenriqueAlvarado](https://github.com/HenriqueAlvarado)) | `sistema()` integration and branch merging; authenticated service and agent (A3+A4); sensitive-data controls (Milestone 2); final evaluation and 3-point comparison |
| Luis Hernández ([@oft24](https://github.com/oft24)) | Evaluation: cases, contract and A–D configurations; stage 4 `pytest`; formal evaluation and judge calibration (Milestone 2); architecture, cost and fallback (final) |
| Carolina (Monserrat) Hermosillo ([@Monsecode](https://github.com/Monsecode)) | Prompts and pipeline (v1/v2, schemas, rules); stage 2 `casos`; leak cases q21–q23 |
| Gerardo ([@GeraEsc](https://github.com/GeraEsc)) | Report and evidence; stage 1 `analizar`; security, trends and video (final) |

### Credentials
AWS Academy Graduate · Generative AI Foundations · Training Badge (A5):
- Henrique Alejandro Alvarado Castillo: [Credly badge](https://www.credly.com/badges/8ed022ce-0d73-48c0-aeeb-640442f3be3b) · 12 h · 2026-11-28
- Luis Antonio Hernandez: [Credly badge](https://www.credly.com/badges/2ef9dcca-deda-4735-bced-3d14338430a0) · 12 h · 2026-11-29
- Carolina Hermosillo: [Credly badge](https://www.credly.com/badges/3740c430-89a5-4ab0-9d48-13cbee9d2bfa) · 12 h · 2026-11-29
- Gerardo Escamilla: [Credly badge](https://www.credly.com/badges/9400dec1-4122-4341-ba3e-a9e672a87d11) · 12 h · 2026-11-30
