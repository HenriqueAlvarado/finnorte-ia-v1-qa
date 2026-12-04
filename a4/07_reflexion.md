# A4 · Paso 7 · Reflexión

En esta actividad conectamos el generador de casos de prueba de nuestra variante a una interfaz y le dimos al agente
una herramienta real: correr el pytest que el mismo sistema genera. Lo más importante que aprendí fue que el modelo
puede proponer lo que quiera, pero quien decide si algo se ejecuta es el código y, en lo sensible, la persona. Por eso
correr un pytest quedó como acción que necesita autorización, dentro de una carpeta aislada, sin llaves en el entorno
y con un tope de 30 segundos.

La primera ejecución con Gemini real salió peor de lo que esperaba. De cinco entradas, tres no generaron casos. Al
revisar las trazas vimos que no era que el modelo "no supiera", sino que chocaba con reglas que no le habíamos
explicado: escribía correos como datos de prueba y el control del equipo los rechazaba, o contaba mal sus propios
casos. En lugar de quitar los controles, cambiamos el prompt para que use marcadores y le dimos un intento más a la
etapa de revisión. En la segunda ronda las tres entradas ya generaron casos y pytest.

También me di cuenta de que el validador que yo pedí tenía sus propios errores. Marcaba como inventado un 8000.00
que en el corpus aparece como 8,000, y los valores frontera que pide qa-08. Si no lo ajustábamos, iba a esconder
los errores reales entre puros falsos positivos. Además, al autorizar el pytest en la interfaz salió "4 skipped" y
el sistema lo daba por bueno, cuando en realidad no se probó nada.

Lo que más me sirvió del validador es que encontró algo que las etapas del modelo no vieron: el caso de la
contraseña de menos de 8 caracteres no aparece, aunque la revisión del propio flujo decía que cumplía. Por eso
decidimos que el validador muestre y marque, no que bloquee, para que la persona de QA vea qué falta y decida.

> Redacción: la IA escribió este texto con el estilo de Luis a partir de lo que pasó en esta sesión (sus decisiones
> del catálogo y del validador, las dos rondas y los errores encontrados). Pendiente: Luis lo revisa y lo ajusta
> antes de entregar. Queda registrado en `ai_log.md`.
