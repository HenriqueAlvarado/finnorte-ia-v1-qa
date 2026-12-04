# A4 · Paso 6 · Matriz de trazabilidad

| Requisito de la A4 | Dónde está | Cómo se prueba | Evidencia |
|---|---|---|---|
| Interfaz sobre el servicio, no funciones locales | `app/app_variante.py` (solo `requests` al API) | Corrida real con Gemini | Capturas 01 a 05 |
| Estados de carga y error | `mostrar_error`, `st.spinner` | 401, 429, 503 y servicio caído en el código; 422 visto en la corrida | `01_diseno.md` |
| Herramienta de la variante | `qa_herramientas.ejecutar_pytest` y `listar_pytest` | `test_ejecutar_pytest_corre_el_archivo_generado` | `02_catalogo.md` |
| Acción sensible con confirmación | `agente_servicio` + `ejecutar_agente` | `test_api_autorizado_corre_una_sola_vez`, `test_api_confirmacion_rechazada_y_falla_escalada` | Capturas 03, 04 y 05; `bitacora/luis_a4/traza_agente.jsonl` |
| Otro usuario no puede autorizar | `agente_servicio.resolver` | `test_api_otro_usuario_no_puede_autorizar` | Pruebas |
| Límites de seguridad de la herramienta | Sandbox, patrón del nombre, sin secretos, 30 s | `test_ejecutar_pytest_no_sale_del_sandbox`, `test_el_pytest_no_ve_los_secretos`, `test_tope_de_30_segundos` | Pruebas |
| Límite de pasos y repeticiones | `ejecutar_agente(max_pasos=5)` | `test_detector_de_repeticiones` | Pruebas |
| Validador con lógica tradicional en cada respuesta | `qa_herramientas.validar_qa` en `POST /v1/qa` | 7 pruebas del validador | `03_validador.md`, captura 02 |
| Ejecución real, errores clasificados y 2 mejoras | `prompts/qa_analizar.v3.md`, `variante.py` | Mismas 5 entradas antes y después | `ronda1.json`, `ronda2.json`, `04_errores_y_refinamiento.md` |
| Registro del uso de IA | `ai_log.md` | — | Sección A4 |
| Video de 2 minutos | YouTube | — | https://youtu.be/4sW_4NycNiE |

**Demo en video (2 minutos):** https://youtu.be/4sW_4NycNiE
