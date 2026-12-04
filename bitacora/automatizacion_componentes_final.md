# Automatización y componentes asistidos por IA · Entrega Final

> Cubre las secciones oficiales 3 ("Componentes asistidos por IA"), 4 ("Pseudocódigo, documentación técnica y evidencia de diseño"), 5 ("Prototipo") y 6 ("Evidencia de la automatización") del reporte final. Continúa directamente el trabajo de A3/A4 (Avance 2): mismo servicio, misma autenticación, misma herramienta y mismo validador, ahora con evidencia fresca corrida en vivo contra la API real desplegada en EC2.

## 1. Resumen

La variante v1-qa expone un agente (`POST /v1/agente`) que puede proponer acciones sobre el sistema. Cuando la acción es "sensible" (por ejemplo, ejecutar un archivo de pruebas), el agente **nunca la ejecuta directamente**: la dejada pendiente y pide confirmación humana explícita (`POST /v1/agente/confirmar/{id}`). Antes incluso de llegar a ese punto, un validador de reglas de negocio puede bloquear la propuesta si no se cumplen las condiciones (por ejemplo, si el archivo que se quiere ejecutar aún no existe).

Este documento describe los cuatro componentes involucrados, qué se aceptó/modificó/rechazó del andamio original, y presenta evidencia reproducible de las cuatro fases exigidas por la actividad A4: **bloqueo → pendiente → rechazada → autorizada**.

## 2. Demo reproducible con un comando

```bash
cd finnorte-ia-v1-qa
source .venv/bin/activate
# requiere la API corriendo en http://127.0.0.1:8000 (uvicorn api.producto:app)
PYTHONPATH=src python bitacora/demo_automatizacion.py
```

El script (`bitacora/demo_automatizacion.py`) ejecuta las 7 llamadas HTTP de punta a punta contra la API real (login, intento bloqueado, generación del pytest, propuesta, rechazo, nueva propuesta, aprobación) y guarda el resultado completo en `bitacora/demo_agente_confirmacion.json`.

> Nota: la primera vez que se corre, el paso 2 bloquea de verdad porque `test_rf08.py` no existe aún en el sandbox. Si se vuelve a correr el script después, ese archivo ya existirá y el paso 2 ya no bloqueará — para repetir el bloqueo desde cero hay que borrar `bitacora/pytest_sandbox/test_rf08.py` o usar un número de requisito distinto en el script.

## 3. Componentes asistidos por IA: qué se aceptó, modificó o rechazó

| Componente | Archivo | Rol | Decisión |
|---|---|---|---|
| Servicio | `api/producto.py` | Expone `/auth/*`, `/v1/preguntas`, `/v1/variante`, `/v1/qa`, `/v1/agente`, `/v1/agente/confirmar/{id}` | Aceptado del andamio del Avance 2 sin cambios de forma; se mantiene la separación entre `/v1/variante` (no persiste artefactos) y `/v1/qa` (sí persiste el pytest generado en el sandbox) |
| Autenticación | `api/auth.py` | Firma y valida JWT a partir de `TOKEN_SECRET` | **Bug encontrado y corregido** en este cierre: `.env.example` nunca documentó `TOKEN_SECRET`, así que cualquier despliegue nuevo fallaba al hacer login/registro con `JSONDecodeError`. Se generó un secreto de 64 caracteres y se agregó al `.env` del despliegue |
| Herramienta | `src/finnorte/qa_herramientas.py` (`ejecutar_pytest`, `sensible=True`) | Corre pytest sólo sobre archivos dentro de `bitacora/pytest_sandbox/`, validando el nombre contra `^test_rf\d+\.py$` | Aceptado sin cambios; es la única herramienta marcada `sensible=True` en la variante, por eso es la que ejercita el flujo de confirmación |
| Validador | `validar_plan_v1qa` en `src/finnorte/qa_herramientas.py` | Corre **antes** de ofrecer el "pendiente"; bloquea la propuesta si el archivo objetivo no existe todavía en el sandbox | Aceptado sin cambios; es el responsable del estado "bloqueo" documentado abajo |

Historial completo de decisiones de aceptar/modificar/rechazar contenido del andamio: ver `ai_log.md`.

## 4. Pseudocódigo por componente

**Servicio (`/v1/agente`)**
```
recibir tarea en lenguaje natural
ejecutar_agente(tarea, herramientas_disponibles)
  el LLM elige una herramienta y argumentos
  si la herramienta es sensible:
      validar_plan_v1qa(herramienta, argumentos)
      si el validador encuentra un hallazgo -> devolver {hallazgos: [...]}, sin pendiente
      si no -> guardar Pendiente(id, herramienta, argumentos), devolver {pendientes: [...]}
  si no es sensible -> ejecutar directamente y devolver el resultado
```

**Autenticación (`api/auth.py`)**
```
_secreto() -> leer TOKEN_SECRET de entorno
  si no existe o longitud < 32 -> lanzar RuntimeError (falla rápido y explícito)
login(credenciales)
  verificar contraseña contra el hash almacenado
  firmar JWT con _secreto(), expiración configurada
  devolver token
```

**Herramienta (`ejecutar_pytest`)**
```
ejecutar_pytest(archivo)
  ruta = _ruta_en_sandbox(archivo)          # valida patrón + que esté dentro del sandbox
  correr `pytest ruta -q` en subproceso
  devolver {ok, codigo_salida, salida}
```

**Validador (`validar_plan_v1qa`)**
```
validar_plan_v1qa(herramienta, argumentos)
  si herramienta == "ejecutar_pytest":
      si NO existe bitacora/pytest_sandbox/{archivo} -> hallazgo: "el archivo aún no fue generado"
  devolver {ok: hallazgos vacíos?, hallazgos}
```

## 5. Evidencia del prototipo (interfaz con agente y confirmación humana)

Las 7 fases quedan guardadas en `bitacora/demo_agente_confirmacion.json`, generado por el script de la sección 2 corriendo contra la API real desplegada en `http://54.172.156.179:8000` (misma instancia EC2 que sirve la interfaz Streamlit del equipo):

| # | Fase | Qué demuestra |
|---|---|---|
| 1 | `login` | Autenticación JWT funcionando end-to-end tras corregir `TOKEN_SECRET` |
| 2 | `agente_bloqueo_archivo_inexistente` | El validador bloquea la propuesta **antes** de llegar a pendiente, porque el pytest todavía no existe |
| 3 | `qa_genera_pytest_en_sandbox` | `/v1/qa` genera el pytest a partir del requisito y lo persiste en el sandbox |
| 4 | `agente_propone_pendiente` | Con el archivo ya existente, el mismo plan ahora sí se ofrece como `pendiente`, con `id` y mensaje de confirmación explícito |
| 5 | `confirmar_rechazada` | Se rechaza (`aprobar: false`) -> estado `rechazada`, **nada se ejecuta** |
| 6 | `agente_propone_pendiente_otra_vez` | El agente puede volver a proponer la misma acción tras un rechazo, con un `id` nuevo |
| 7 | `confirmar_autorizada_ejecutada` | Se aprueba (`aprobar: true`) -> estado `ejecutada`, con la salida real de pytest corriendo dentro del sandbox |

## 6. Bugs reales encontrados y corregidos durante este cierre

1. **`TOKEN_SECRET` ausente de `.env.example`**: bloqueaba login/registro en cualquier despliegue nuevo con un error confuso de "servicio no disponible". Corregido generando y agregando el secreto al `.env` del despliegue.
2. **Modelo por defecto `gemini-2.5-flash` devuelve 404 en cuentas nuevas/gratuitas** (`MODELOS_POR_DEFECTO` en `src/finnorte/config.py`). El propio `ci.yml` del equipo ya trae el workaround (`LLM_MODEL=gemini-3.1-flash-lite`) pero `.env.example` nunca lo documentó, así que el despliegue en vivo estuvo sirviendo con el modelo roto hasta este cierre. Corregido agregando `LLM_MODEL=gemini-3.1-flash-lite` al `.env` del despliegue, igual que mide la medición formal del contrato.

## 7. Pendientes / notas para el equipo

- Queda pendiente que el equipo confirme en `equipo.md` (sección "Fusión del Avance 2") la decisión, ya documentada en `ai_log.md`, de usar esta A3/A4 como base de la integración.
- Se recomienda agregar `TOKEN_SECRET=` y `LLM_MODEL=gemini-3.1-flash-lite` a `.env.example` para que futuros despliegues no repitan ambos bugs.
