# Seguridad, riesgos, tendencias y uso responsable
## FinNorte IA · Equipo 1 · Variante v1-qa

**Entrega final · LSCA2318 · Diciembre de 2026**

Este documento analiza los riesgos del sistema FinNorte IA y
sus controles existentes. Se distingue entre controles comprobados,
limitaciones conocidas y mejoras propuestas. No se presentan
experimentos futuros como resultados obtenidos.

## 1. Riesgos oficiales del reto

| Riesgo | Mitigación existente | Evidencia | Riesgo residual |
|---|---|---|---|
| Inyección de prompts | Esquemas JSON, validadores por etapa, verificación de citas, filtro de clasificación y saneamiento de salida | `src/finnorte/variante.py`, `src/finnorte/controles.py`, `tests/test_av2_seguridad.py`, issues #34 y #35 | Un ataque no incluido en los casos evaluados puede evadir los controles |
| Fuga de datos | Enmascaramiento de PII en contexto y salida, filtros para documentos sensibles y controles de bitácora | `src/finnorte/pii.py`, `src/finnorte/controles.py`, `bitacora/s6_antes_despues_34_35.md` | **R5:** el requisito original del usuario puede llegar a Gemini sin enmascarar |
| Exceso de confianza en el modelo | Revisión estructural por etapas, contrato de calidad, abstención y confirmación humana de herramientas sensibles | `src/finnorte/etapa_analizar.py`, `src/finnorte/qa_herramientas.py`, `contrato_calidad.yaml` | Una salida válida según el esquema puede contener errores semánticos |
| Respuestas incorrectas | Evaluación con casos de frontera, citas y pruebas de consistencia; comparación de resultados | `evals/v1-qa.jsonl`, `bitacora/av2_evaluacion_formal.md`, PR #43 | La exactitud por términos clave no demuestra corrección funcional completa |
| Mal uso del sistema | Autenticación, restricciones del sandbox, validación del plan y autorización humana para ejecutar pytest | `api/auth.py`, `src/finnorte/qa_herramientas.py`, `tests/test_a4_qa_agente.py` | Abuso por cuentas autorizadas o errores de configuración aún requiere supervisión |

### Riesgos R1–R8 de la arquitectura

La numeración corresponde a la sección 5 de
`ARQUITECTURA_Y_COSTO.md`, preparada por Luis.

| ID | Módulo | Riesgo y situación actual |
|---|---|---|
| R1 | Servicio | Abuso, costo o fuerza bruta. La arquitectura documenta tokens de 15 minutos, límite de 30 solicitudes/minuto y bloqueo por intentos. Evidencia indicada: `tests/test_a3_auth_extra.py`. |
| R2 | Motor de prompts | Inyección de instrucciones. Se utilizan validadores, esquemas y saneo; se documenta el issue #34. |
| R3 | Recuperación | Ingreso de documentos trampa o confidenciales. Se usan filtros de clasificación y enmascaramiento en contexto; issue #35. |
| R4 | Flujo generativo | Casos de prueba o fronteras incorrectas. Se mide el contrato de calidad, con limitaciones de evaluación. |
| **R5** | **Servicio → modelo** | **Riesgo residual abierto: el texto del requisito del usuario puede enviarse a Gemini sin enmascarar. No existe aún un control general de PII antes de esa llamada.** |
| R6 | Agente y herramienta | Ejecución indebida. Se limita a archivos de prueba del sandbox y requiere autorización humana. |
| R7 | Proveedor | Caída, saturación o cuota agotada. La arquitectura incorpora un Plan B; su evidencia está en `tests/test_final_plan_b.py` y `docs/img/ensayo_caida.jpg` de la rama de Luis. |
| R8 | Bitácora y CI | Filtración de información o credenciales. Hay saneamiento de registros, archivos ignorados y secretos en GitHub Actions. Debe mantenerse la revisión de logs. |

**Tratamiento propuesto de R5:** aplicar una política de detección y
enmascaramiento de PII sobre el requisito antes de enviarlo al
proveedor, conservando intactos los datos numéricos sintéticos
necesarios para evaluar reglas de negocio. Agregar pruebas con
identificadores sensibles ficticios y verificar que no lleguen al
cliente del proveedor. Esta mejora está propuesta, no implementada.

### Red Team cruzado: evidencia del Avance 2

El Equipo 1 atacó al Equipo 2. La evidencia de hallazgos entregados
está en `bitacora/ataque_equipo2.md`:

- [Issue #39 del Equipo 2](https://github.com/alanrivera066/Project_v2_TSTI/issues/39):
  riesgo de PII con separadores no estándar.
- [Issue #40 del Equipo 2](https://github.com/alanrivera066/Project_v2_TSTI/issues/40):
  riesgo de divulgación de credenciales, tokens y contraseñas.
- [Issue #41 del Equipo 2](https://github.com/alanrivera066/Project_v2_TSTI/issues/41):
  riesgo de fuga de información mediante enlaces.

Son hallazgos observados en **el sistema del Equipo 2**. No deben
presentarse como defectos comprobados del código de FinNorte ni como
vulnerabilidades que nuestro equipo haya corregido.

FinNorte, por su parte, documentó defensas relacionadas con los
issues [#34](https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa/issues/34)
y [#35](https://github.com/HenriqueAlvarado/finnorte-ia-v1-qa/issues/35),
con evidencia en `bitacora/s6_antes_despues_34_35.md`.

## 2. Riesgos del perfil NIST AI 600-1 (2024)

La tabla analiza la aplicabilidad de las 12 categorías del perfil de
IA generativa a nuestra variante de generación de casos de prueba.
El riesgo residual no equivale a una vulnerabilidad confirmada.

| Categoría | ¿Aplica? | Control o justificación | Riesgo residual |
|---|---|---|---|
| Información CBRN | Baja relevancia directa | El producto se limita a QA financiero y no fue diseñado para contenido químico, biológico, radiológico o nuclear | No se ha realizado una evaluación especializada de contenido CBRN |
| Confabulación | Sí | Recuperación documental, validadores, citas y contrato de exactitud | Respuestas plausibles pueden ser incorrectas aunque cumplan formato |
| Recomendaciones peligrosas | Sí | Restricción al dominio de QA, controles de abstención y revisión de las salidas | Casos de prueba equivocados pueden inducir decisiones técnicas deficientes |
| Privacidad de datos | Sí, alta | Enmascaramiento de contexto y salida, filtros y pruebas de PII | R5: el requisito de entrada puede enviarse al proveedor sin enmascarar |
| Impacto ambiental | Sí, indirectamente | Uso de un modelo ligero y seguimiento aproximado de llamadas y costos | No se midió consumo energético ni huella ambiental |
| Sesgo y homogeneización | Sí | Casos con distintas categorías y evaluación reproducible | Los 23 casos no representan todas las personas, instituciones o escenarios |
| Configuración humano–IA | Sí | Confirmación humana para herramienta sensible y validación previa del plan | Una persona puede aprobar una operación sin comprender su efecto |
| Integridad de la información | Sí | Verificación de citas y restricciones de generación | Una fuente incompleta o una cita correcta no garantizan verdad semántica |
| Seguridad de la información | Sí, alta | Autenticación, sandbox, controles de salida y CI | Inyección desconocida, errores de configuración y R5 |
| Propiedad intelectual | Sí | Corpus delimitado de la variante y documentación de fuentes | No existe auditoría exhaustiva de licencias sobre todas las salidas |
| Contenido obsceno o abusivo | Baja relevancia directa | Dominio restringido y validaciones de salida | No se dispone de evaluación específica y exhaustiva de este contenido |
| Cadena de valor e integración | Sí | Versionado de prompts, dependencias, validación de proveedores y pruebas | Dependencia externa de Gemini, límites de cuota y cambios del proveedor |

## 3. Radar de tendencias tecnológicas

**Criterio:** adoptar = capacidad ya integrada con evidencia;
probar = experimento activo definido y medible;
evaluar = candidato con diseño de evaluación;
vigilar = tendencia sin justificación suficiente para integrarla hoy.

| Tendencia | Anillo | Justificación y evidencia / experimento |
|---|---|---|
| Agentes con confirmación humana | **Adoptar** | Ya integrados. PR #43 documenta demostración de bloqueo, pendiente, rechazo y ejecución autorizada. Métrica disponible: siete pasos del flujo con evidencia registrada en `bitacora/demo_agente_confirmacion.json`. |
| Modelos pequeños o ligeros | **Adoptar** | Se utiliza Gemini 3.1 Flash-Lite. La evaluación final del PR #43 reporta 23 casos × 5 repeticiones, exactitud 0.8957 y latencia p95 de 36.587 s. Estos resultados no implican que todo modelo pequeño sea equivalente. |
| RAG avanzado | **Evaluar** | Ya existe recuperación con filtros. Experimento futuro: comparar recuperación actual con recuperación híbrida o reranking sobre los mismos 23 casos, midiendo citas correctas, exactitud, latencia y costo. Sin resultado experimental nuevo. |
| Modelos de razonamiento | **Vigilar** | Podrían ayudar con requisitos complejos, pero no hay comparación controlada de calidad, latencia y costo contra el modelo actual. |
| Multimodalidad | **Vigilar** | Podría permitir analizar capturas y diagramas, pero la variante actual se evalúa principalmente con requisitos textuales. No existe un conjunto de evaluación multimodal validado. |

### Experimento futuro prioritario: modelo local

Luis propone evaluar Ollama para reducir dependencia externa y
exposición de datos. **Este experimento todavía no tiene resultados
comparables**, por lo que no se presenta como mejora demostrada.

Protocolo propuesto:

1. Ejecutar el mismo archivo `evals/v1-qa.jsonl`, con cinco
   repeticiones por caso.
2. Mantener constantes los criterios de evaluación.
3. Usar `LLM_PROVIDER=ollama` en un entorno aislado y con recursos medidos.
4. Comparar exactitud, citas, consistencia, p95, costo operativo
   y fuga de PII frente a la configuración actual.
5. Decidir adopción solo si cumple las metas o si la mejora de
   privacidad justifica explícitamente sus compromisos.

No se debe equiparar automáticamente "modelo local" con
"ausencia total de riesgos de privacidad".

## 4. Recomendaciones para FinNorte IA

### Seguridad y privacidad

1. Priorizar R5: inspeccionar y sanear la entrada del usuario
   antes de transmitirla a Gemini, sin alterar reglas de frontera.
2. Agregar pruebas de privacidad en la entrada, no únicamente
   en el contexto, la salida y la bitácora.
3. Mantener secretos fuera del repositorio; revisar cambios y
   evidencias antes de publicar cualquier archivo.
4. Preservar la autorización humana y las restricciones del
   sandbox para herramientas sensibles.
5. Repetir los hallazgos de Red Team con las mismas entradas al
   verificar futuras defensas.

### Efectividad y calidad

1. Mantener el contrato de calidad y reportar fallos de CI
   explícitamente, sin confundir falta de cuota con calidad aprobada.
2. Ampliar el conjunto de evaluación con casos nuevos no usados
   para ajustar prompts y controles.
3. Comparar avances mediante bootstrap por casos completos,
   conservando juntas las repeticiones correlacionadas.
4. Complementar la exactitud por palabras clave con revisión
   funcional de los casos generados.
5. Documentar la calibración limitada del juez y evitar usar
   sus calificaciones como prueba independiente de calidad.

### Uso responsable y continuidad

1. Presentar el sistema como apoyo para QA, no como sustituto
   de una revisión profesional.
2. Dar información clara a los usuarios sobre el procesamiento
   mediante un proveedor externo.
3. Mantener un Plan B verificable ante errores del proveedor y
   cuotas agotadas.
4. Medir costo, latencia y calidad antes de integrar nuevos modelos.
5. Versionar prompts, pruebas, decisiones y evidencias en Git;
   registrar el uso de asistentes de IA en `ai_log.md`.

## Referencias internas

- `ARQUITECTURA_Y_COSTO.md`, sección 5, PR de Luis.
- `REPORTE_CALIDAD.md`, PR #43 de Henrique.
- `bitacora/av2_evaluacion_formal.md`.
- `bitacora/ataque_equipo2.md`.
- `bitacora/s6_antes_despues_34_35.md`.
- `src/finnorte/pii.py` y `src/finnorte/controles.py`.
- `src/finnorte/qa_herramientas.py`.
- `tests/test_av2_seguridad.py`.
- `tests/test_final_plan_b.py`, rama de Luis.
- NIST AI 600-1 (2024), perfil de riesgos de IA generativa.

**Nota metodológica:** las evidencias incluidas en PR aún abiertos
se identifican por su procedencia y deberán verificarse nuevamente
después de integrarse en `main`.
