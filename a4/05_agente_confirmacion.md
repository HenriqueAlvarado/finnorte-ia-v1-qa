# A4 · Paso 5 · El agente con confirmación humana

Capturas de la interfaz real (servicio en `127.0.0.1:8011`, Gemini real, cuenta de prueba local). Primero se generaron
los casos del RF07 y quedó `test_rf07.py` en el sandbox:

![Casos generados](capturas/01_casos_generados.jpg)

Luego se le pidió al agente "Corre el pytest generado test_rf07.py". El modelo propuso `ejecutar_pytest`; como es
sensible, quedó **pendiente** y la interfaz pide autorizar o rechazar con los datos exactos:

![Acción pendiente](capturas/03_agente_pendiente.jpg)

Al **autorizar**, se ejecutó una sola vez (una segunda confirmación del mismo id da 404). El resultado fue `4 skipped`
y la interfaz avisa que eso no cuenta como aprobado:

![Autorizado con aviso](capturas/04_autorizado_con_aviso.jpg)

Al **rechazar** una nueva solicitud, no se ejecutó nada:

![Rechazado](capturas/05_rechazado.jpg)

Traza de esa última solicitud (la bitácora completa del agente, 11 líneas de las dos rondas y la interfaz, está en `bitacora/luis_a4/traza_agente.jsonl`):

```
{"tipo": "agente_paso", "n": 1, "estado": "pendiente", "herramienta": "ejecutar_pytest", "argumentos": {"archivo": "test_rf07.py"}}
{"tipo": "agente_api", "pasos": 1, "propuestas_sensibles": 1, "pendientes": ["1bf0e98f535d"], "validador": []}
{"tipo": "agente", "estado": "rechazada", "herramienta": "ejecutar_pytest", "argumentos": {"archivo": "test_rf07.py"}}
```

Pruebas de seguridad del agente (`tests/test_a4_qa.py`, sin red): el pytest no sale del sandbox (`../.env`,
`conftest.py`, rutas con `..`), no ve `GEMINI_API_KEY`, se corta a los 30 s, rechazar no ejecuta, autorizar ejecuta
una sola vez, otro usuario no puede autorizar (404), una falla de la herramienta se devuelve con mensaje para escalar,
y el detector de repeticiones corta el bucle. Suite completa: **173 passed, 9 skipped**.

Las 3 pruebas del caso guía que esperaban el agente de tickets (`tests/test_lab_producto.py`) se marcaron como
omitidas con el motivo escrito, porque `/v1/agente` ahora usa el agente de v1-qa, como pide la A4. Lo mismo que
revisaban (rechazo, una sola ejecución y otro usuario) se volvió a probar con `ejecutar_pytest`.
