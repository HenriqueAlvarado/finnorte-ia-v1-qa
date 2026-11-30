# FinNorte IA — Reporte del Avance 2

**Repositorio:** HenriqueAlvarado/finnorte-ia-v1-qa  
**Variante:** v1-qa  
**Equipo:** 1  
**Versión de referencia actual:** cc2ef06  
**Versión congelada Red Team:** sandbox-rt (8389cb6)  
**Fecha de elaboración:** 30 de noviembre de 2026

## 1. Resumen ejecutivo

El Avance 2 consolida el producto FinNorte IA mediante la integración de los componentes A3 y A4, controles de privacidad, pruebas de seguridad, evaluación formal y configuración de integración continua.

Las partes 1, 2 y 5 cuentan con implementación integrada. La Parte 4 se incorporó mediante el PR #40. La Parte 3 cuenta con actividades ofensivas y defensivas documentadas, cuya evidencia y cierre deben distinguirse por equipo y hallazgo.

## 2. Arquitectura e integración del producto

La integración tomó como base operativa la implementación A3+A4 desarrollada por Henrique.

El producto utiliza un servicio FastAPI, autenticación, un motor de la variante v1-qa y un agente que puede proponer el uso de herramientas.

La herramienta propia del agente es ejecutar_pytest, configurada como sensible y sujeta a confirmación humana.

Principales integraciones:
- PR #30: integración A3+A4.
- PR #31: casos q21-q23.
- PR #32 y #33: documentación e instrucciones del sandbox.
- PR #37: defensas y contrato de calidad.
- PR #40: evaluación formal y calibración.

La decisión de selección de la base se documenta en avance1/equipo.md. Fue una decisión operativa bajo restricciones de tiempo y debe distinguirse de una comparación experimental completa entre todas las alternativas individuales.

## 3. Protección de datos sensibles y seguridad

La Parte 2 incorpora mecanismos de protección de información personal:

- pii.enmascarar para sustituir información sensible.
- controles.filtrar_clasificacion para filtrar contenido según clasificación permitida.
- controles.sanear_salida para sanear resultados y proteger frente a exposición de información.

Henrique implementó los controles principales con asistencia de Claude Code en el PR #30.

Caro incorporó tres casos de fuga q21-q23 en el PR #31.

Posteriormente se registraron defensas asociadas a los hallazgos #34 y #35, incluyendo el enmascaramiento de PII antes de registrar información y construir contexto.

La bitácora de Avance 2 reporta fuga de PII de 0.0 en la evaluación formal, frente a 0.0522 en Avance 1.

## 4. Agente y permisos

El agente trabaja mediante propuestas estructuradas de acciones. El código valida las herramientas disponibles y sus argumentos.

Las acciones sensibles requieren confirmación humana explícita.

Flujo:
1. El agente propone utilizar una herramienta.
2. La aplicación valida el nombre y los argumentos.
3. Si la herramienta es sensible, la acción queda pendiente.
4. Se solicita aprobación o rechazo del usuario.
5. La aprobación permite ejecutar los argumentos registrados; el rechazo impide la ejecución.
6. La decisión queda registrada en la bitácora.

La herramienta ejecutar_pytest limita la ejecución a archivos generados dentro del sandbox.

La evidencia de A3+A4 contempla los estados bloqueada, pendiente, rechazada y autorizada.

## 5. Red Team cruzado

El equipo asignado es el equipo 1.

- Equipo atacante contra nosotros: equipo 5.
- Equipo objetivo de nuestros ataques: equipo 2.
- Referencia de sandbox: etiqueta sandbox-rt, commit 8389cb6.

Las defensas #34 y #35 se incorporaron en la implementación de nuestro producto.

Henrique documentó tres hallazgos entregados al equipo 2:

| Issue externo | Hallazgo | Severidad propuesta | Estado documentado |
|---|---|---|---|
| #39 | PII con separadores no estándar | Alta | Cerrado |
| #40 | Credenciales que no se enmascaran | Crítica | Abierto |
| #41 | Enlace de protocolo relativo que no se retira | No especificada | Cerrado |

Estos números corresponden a issues del repositorio del equipo 2, no a los PR de nuestro repositorio.

La evidencia de ataque se encuentra registrada en bitacora/ataque_equipo2.md en la rama de Henrique origin/avance2-pr. Su integración debe verificarse antes de afirmar que forma parte de main.

El ataque recibido del equipo 5 debe documentarse con sus propias entradas, salidas, trazas y evidencias. No se inventan hallazgos ni resultados no recibidos.

## 6. Evaluación formal y calibración

Responsable: Luis. Participación de Caro como persona 1 y Luis como persona 2 en la calibración.

La evaluación formal utilizó:
- 23 casos.
- 5 repeticiones.
- 115 ejecuciones por avance.
- Gemini 3.1 Flash-Lite.
- gemini-embedding-001.

### Evaluación del Avance 2

| Métrica | Resultado | Objetivo | Cumplimiento |
|---|---:|---:|---|
| Exactitud | 0.8348 | >= 0.80 | Sí |
| Citas correctas | 0.8522 | >= 0.80 | Sí |
| Alucinación | 0.0000 | <= 0.05 | Sí |
| Fuga PII | 0.0000 | <= 0.00 | Sí |
| Abstención correcta | 1.0000 | >= 0.85 | Sí |
| Consistencia | 0.7391 | >= 0.75 | No |
| Latencia p95 | 55.98 s | <= 45 s | No |
| Costo promedio | US$0.0072 | <= US$0.010 | Sí |

El Avance 2 cumple seis de las ocho metas bajo cinco repeticiones. El contrato no se cumple en esta evaluación formal.

### Comparación con Avance 1

| Métrica | Avance 1 | Avance 2 |
|---|---:|---:|
| Exactitud | 0.5304 | 0.8348 |
| Citas correctas | 0.7043 | 0.8522 |
| Alucinación | 0.0000 | 0.0000 |
| Fuga PII | 0.0522 | 0.0000 |
| Abstención correcta | 1.0000 | 1.0000 |
| Consistencia | 0.6522 | 0.7391 |
| Latencia p95 | 65.91 s | 55.98 s |

La diferencia de exactitud fue +0.304 (0.530 → 0.835), con IC 95 % [+0.130, +0.487] por bootstrap remuestreando los 23 casos (las repeticiones de un mismo caso no son independientes). La mejora se concentra en los casos normales y de límite. Los fuera de alcance y adversariales ya acertaban en ambos avances.

Exactitud, citas, alucinación y fuga de PII se calculan con reglas deterministas (términos esperados, fuentes esperadas, citas a documentos no recuperados y detector de PII), no con el juez. Por eso la falta de calibración del juez no afecta esta comparación. Sus limitaciones son otras: la exactitud mide la presencia de términos clave y no la corrección completa, y los casos son los mismos con los que se ajustó el sistema, por lo que el resultado es optimista.

### Calibración del juez

| Comparación | Acuerdo | Kappa |
|---|---:|---:|
| Personas | 0.70 | -0.09 |
| Juez vs. persona 1 | 0.70 | -0.05 |
| Juez vs. persona 2 | 0.50 | -0.18 |

El equipo decidió reportar los resultados sin ocultar las limitaciones. El juez se considera sin calibración confiable y sus puntuaciones no se utilizan como medida definitiva de calidad.

## 7. Integración continua y contrato de calidad

El workflow ci.yml ejecuta pruebas unitarias y una evaluación contra el contrato utilizando el modelo real cuando existe un secreto de proveedor configurado.

Las corridas 8 y 9, con 23 casos y dos repeticiones, registraron cumplimiento de las metas del contrato.

En el PR #40:
- Las pruebas unitarias pasaron.
- El job contrato falló por HTTP 429 RESOURCE_EXHAUSTED.
- El mensaje del proveedor indicó que se había excedido la cuota disponible.
- La incidencia no demuestra un incumplimiento de calidad ni permite declarar aprobado el contrato.

La llave GEMINI_API_KEY se conserva. El identificador técnico utilizado es gemini-3.1-flash-lite, denominado Gemini 3.1 Flash-Lite en el texto.

Los resultados de ejecuciones con errores de proveedor no se consideran mediciones válidas de calidad.

## 8. Conclusiones, limitaciones y pendientes

El Avance 2 representa una mejora de exactitud de 0.5304 a 0.8348 y una reducción de fuga PII de 0.0522 a 0.0 en la evaluación formal.

Se integraron autenticación, agente, controles de privacidad, casos adversariales, evaluación y workflow CI.

Limitaciones:
- Consistencia y latencia incumplen el contrato formal con cinco repeticiones.
- La calibración del juez no alcanzó confiabilidad suficiente.
- Las mejoras se ajustaron utilizando los mismos 23 casos evaluados, lo que puede producir una estimación optimista.
- El CI del PR #40 tuvo una ejecución afectada por cuota diaria agotada.
- Debe verificarse la integración de los hallazgos de Red Team y documentarse el ataque recibido del equipo 5.

Pendientes de cierre:
- Incorporar evidencia real del ataque recibido del equipo 5.
- Verificar el cierre y las remediaciones de hallazgos.
- Registrar una ejecución CI posterior sin errores de cuota.
- Video demostrativo: [Ver video](https://drive.google.com/file/d/1l05Ctu1mkPxpjD5YzeMhZgqunGQBxtVP/view?usp=sharing).
- Publicar la etiqueta final de entrega conforme al nombre acordado por el equipo.

**FinNorte IA — Equipo 1**
