# A4 · Paso 2 · Catálogo de herramientas

| Herramienta | Descripción | Tipo | Control | Límite |
|---|---|---|---|---|
| `listar_pytest` | Lista los pytest generados en `bitacora/pytest_sandbox/` | Lectura | Solo lee esa carpeta | — |
| `ejecutar_pytest` | Corre **un** pytest generado y devuelve el resumen | **Sensible** | Confirmación humana; nombre `test_rfNN.py` (JSON Schema y regex); la ruta no puede salir del sandbox; el proceso hijo no recibe variables con `KEY`, `SECRET`, `TOKEN` o `PASS`; si todas las pruebas se saltan no cuenta como aprobado | 30 s |

Decisiones de Luis: agregar `listar_pytest` como herramienta de solo lectura para que el agente pueda revisar qué
archivos hay antes de proponer correr uno; máximo 5 pasos por tarea; y cortar si el modelo repite la misma acción
válida dos veces seguidas. Correr código es sensible porque el pytest lo escribió un modelo: por eso corre en un
proceso aparte, sin secretos en el entorno y con tope de tiempo.

Antes de ofrecer la confirmación, `validar_plan_v1qa` revisa que el archivo exista. Si no existe, la acción se
bloquea y no aparece el botón de autorizar (esto pasó de verdad en la ronda 1, ver el paso 4).

Cómo responde el agente ante cada caso:

| Situación | Estado en la bitácora | Qué pasa después |
|---|---|---|
| Herramienta que no existe o argumentos inválidos | `invalida` | Se le regresa el error al modelo y sigue |
| Misma acción válida dos veces seguidas | `repetida` | Se detiene |
| Acción sensible | `pendiente` | Espera a la persona; no corre nada |
| La persona rechaza | `rechazada` | No corre; se registra en `bitacora/trazas.jsonl` |
| Falla la herramienta (por ejemplo, el archivo se borró antes de autorizar) | `falla` | Devuelve el error y un mensaje para escalar |
