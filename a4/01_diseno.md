# A4 · Paso 1 · Diseño de la interfaz y del agente

La interfaz (`app/app_variante.py`, Streamlit) no llama funciones locales: todo pasa por el servicio de la A3
(`api/producto.py`), con el mismo token de 15 minutos, el mismo límite de 30 solicitudes por minuto y los mismos
errores `problem+json`. Así lo que se probó en la A3 sigue protegiendo lo que se agrega en la A4.

```
Usuario ──► Streamlit (app_variante.py) ──HTTP + Bearer──► FastAPI (api/producto.py)
                                                             │
           POST /v1/qa ──► variante.sistema(): RAG → 4 etapas (analizar, casos, revisar, pytest)
                           └► validar_qa()  (lógica tradicional, en CADA respuesta)  └► guardar_pytest() al sandbox
           POST /v1/agente ──► ejecutar_agente(): el modelo PROPONE en JSON → el código VALIDA
                           ├► listar_pytest      (lectura, se ejecuta directo)
                           └► ejecutar_pytest    (SENSIBLE → queda PENDIENTE)
           POST /v1/agente/confirmar/{id} ──► Autorizar = corre una sola vez · Rechazar = no corre nada
```

| Bloque | Archivo | Qué hace | Quién decide |
|---|---|---|---|
| Interfaz | `app/app_variante.py` | Entrada del requisito, casos en Gherkin, fuentes, costo, validador, bitácora del agente y botones Autorizar/Rechazar | La persona |
| Servicio | `api/producto.py` | Autenticación, límite, `POST /v1/qa`, `/v1/agente` y `/confirmar` | Código |
| Generador | `src/finnorte/variante.py` | Flujo de 4 etapas del equipo (A2) con RAG | Modelo, validado por etapa |
| Validador | `src/finnorte/qa_herramientas.py` · `validar_qa` | Revisa escenarios obligatorios, que el pytest compile, fuentes y cifras | Código |
| Agente | `src/finnorte/herramientas.py` · `ejecutar_agente` | Bucle de máximo 5 pasos, valida herramienta y argumentos con JSON Schema, detector de repeticiones | Modelo propone, código valida |
| Confirmación | `src/finnorte/agente_servicio.py` | Guarda la acción pendiente (10 min, una sola vez, solo el mismo usuario) | La persona |

Estados que muestra la interfaz: cargando (*spinner* mientras corren las 4 etapas), éxito, abstención, error 401
(sesión vencida), 429 (con los segundos de espera), 503 (modelo no disponible) y error del servicio caído.
