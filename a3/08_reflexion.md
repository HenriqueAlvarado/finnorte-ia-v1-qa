# A3 · Paso 8 · Reflexión

En esta actividad usé a Claude Code como asistente para diseñar, programar y probar el módulo de autenticación de
FinNorte. Lo primero que noté fue que la propuesta inicial del asistente se veía completa, pero al compararla con las
reglas del banco no cumplía varias cosas. Por ejemplo, proponía errores en un formato propio en lugar de
`problem+json`, tokens de una hora cuando ing-07 pide quince minutos y mensajes distintos para un usuario que no
existe y una contraseña incorrecta, lo que permite saber qué correos están registrados. Si alguien la hubiera
implementado sin revisarla, el servicio habría quedado funcionando pero inseguro.

También me di cuenta de que yo me equivoqué en algunas partes de la revisión. No vi el problema del token de una
hora, marqué como "suficiente" un análisis del `login()` que en realidad estaba incompleto y pensé que las pruebas
del asistente usaban Gemini cuando no era así. Al pedirle al asistente que validara mis respuestas pude corregirlas,
y lo dejé anotado en cada paso para que se vea qué fue mío y qué fue corrección.

Otro punto importante fue que la forma de preguntar cambia la respuesta. Cuando le pedí el análisis con el rol de
revisor de seguridad, el asistente se fue casi todo a seguridad y no dio ninguna fila de eficiencia. Además, sus
pruebas pasaban, pero una de ellas protegía el error del espacio en el mensaje en lugar de detectarlo, así que una
prueba en verde no siempre significa que el código esté bien.

En conclusión, el asistente me ayudó a avanzar rápido, pero las decisiones importantes salieron de comparar con las
reglas: usar SQLite en lugar de PostgreSQL y Redis para 500 usuarios al día, contar el bloqueo por cuenta y no por
IP, y usar 600,000 iteraciones. Me quedo con que la IA sirve para proponer y revisar, pero quien responde por el
resultado es uno.

> Redacción: la IA escribió este texto con el estilo de Luis a partir de lo que pasó en esta sesión (sus decisiones,
> sus errores y las correcciones); Luis lo revisó. Queda registrado en `ai_log.md`.
