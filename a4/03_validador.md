# A4 · Paso 3 · Validador con lógica tradicional

`validar_qa(salida, requisito)` corre en **cada** respuesta de `POST /v1/qa` y su reporte se muestra en la interfaz.
Decisión de Luis: el validador **muestra y marca**, no bloquea; la persona de QA ve qué falló y decide. Las reglas son
código normal (expresiones regulares, `compile()` y comparación de conjuntos), sin llamar al modelo.

| Regla | Cómo se revisa |
|---|---|
| Escenarios obligatorios del requisito de registro: registro exitoso, correo duplicado, contraseña de menos de 8 caracteres y mensaje de confirmación | Si el requisito habla de registro, busca cada escenario en título, dado, cuando y entonces de los casos |
| El pytest generado compila | `compile()` del código; si no hay código, falla |
| Sin información externa: fuentes | Cada fuente citada debe estar entre las recuperadas por el RAG |
| Sin información externa: cifras | Cada cifra de los casos debe salir del requisito o del corpus (`v1-qa` y `comun`) |

Para "sin información externa" Luis eligió revisar fuentes **y** cifras. Después de las rondas se ajustó la regla de
cifras (paso 4): se comparan por valor (`8,000` = `8000.00`) y se aceptan los valores frontera que pide qa-08
(monto cero, un centavo arriba o abajo de un monto y una unidad arriba o abajo de un límite entero).

```python
permitidas = _cifras(requisito) | _cifras(_texto_corpus())
permitidas |= {"0"} | {_canon(Decimal(c) + d) for c in list(permitidas)
                       for d in (Decimal("0.01"), Decimal("-0.01"), 1, -1)}
inventadas = sorted(_cifras(texto_casos) - permitidas, key=lambda x: (len(x), x))
```

En la captura se ve el reporte del validador con Gemini real para el requisito de registro (RF07). Detecta que los
casos no incluyen la contraseña de menos de 8 caracteres ni el mensaje de confirmación, aunque las etapas del flujo
dijeron que cumplía qa-08. El modelo generó un caso de 8 caracteres (que sí pasa) pero no el de 7 (que se rechaza).

![Validador en la interfaz](capturas/02_validador.jpg)

Pruebas: `tests/test_a4_qa.py` revisa que acepte un registro completo, que detecte escenarios faltantes, un pytest
que no compila, una fuente no recuperada, una cifra inventada (987,654.32), y que acepte valores frontera y cifras
escritas en otro formato.
