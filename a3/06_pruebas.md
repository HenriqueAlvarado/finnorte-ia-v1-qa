# A3 · Paso 6 · Pruebas

## 1. Pruebas que generó el asistente

8 pruebas en `tests/test_a3_login_versiones.py` (primera versión): las 3 mínimas del texto oficial sobre el
`login()` original (exitoso, contraseña incorrecta, usuario inexistente) y las mismas 3 sobre cada versión.
Todas pasaban.

## 2. Revisión de Luis: ¿prueban algo de verdad?

| Problema que Luis encontró | Por qué importa |
|---|---|
| **Consagran el bug.** `test_original_usuario_inexistente` exigía `"user not found "` con el espacio | La prueba protegía el error en lugar de detectarlo. Ahora documenta el defecto: `r.strip() == "user not found" and r != "user not found"` |
| **No revisan el mensaje.** Solo verificaban que se lanzara la excepción | Una versión con mensajes distintos para usuario y contraseña habría pasado. Se agregó `test_mismo_mensaje_usuario_y_contrasena` |
| **El bloqueo no se prueba** | La versión de seguridad dice bloquear tras 5 fallos y nada lo comprobaba. Se agregó `test_bloqueo_tras_5_fallos` |

### Revisión de la IA sobre la crítica de Luis (Luis pidió validar y corregir)

- **"Llaman a Gemini": incorrecto.** Las pruebas solo llaman funciones de `a3/` que no usan el modelo; corren sin
  red y en ~1 s. Luis lo marcó como problema y se descartó.
- **Faltó: "el servicio no se prueba".** Las 8 pruebas eran de funciones sueltas; ninguna tocaba `api/auth.py` ni
  `POST /v1/qa` (token, 401, 429, 422). Es la falta más grande, porque lo que se califica es el componente integrado.
  Luis aceptó la corrección.
- Las matrices de las 3 versiones citaban pruebas que no existían; se agregaron para que cada fila tenga evidencia.

## 3. Casos propios de Luis (`tests/test_a3_auth.py`)

| Caso | Prueba | Elegido por |
|---|---|---|
| Token expirado (16 min después) → 401 | `test_token_expirado_da_401` | Luis |
| Token con la firma alterada → 401 `problem+json` | `test_token_alterado_da_401` | Luis |
| 5 fallos → 429 con `Retry-After`; la bitácora no tiene la contraseña | `test_bloqueo_con_retry_after_y_bitacora_sin_contrasena` | Luis |
| Entrada inválida en `/v1/qa` (sin `RF` o de más de 4000 caracteres) → 422 | `test_entrada_invalida_da_422` | Revisión de la IA (Luis no lo marcó) |
| Mismo mensaje por API para usuario inexistente y contraseña incorrecta | `test_mismo_mensaje_para_usuario_y_contrasena` | Revisión de la IA |
| `/v1/qa` sin token → 401 | `test_v1_qa_sin_token_da_401` | Revisión de la IA |

En las pruebas, PBKDF2 baja a 1,000 iteraciones para que corran rápido; el servicio real usa 600,000.

## Resultado

`pytest tests/test_a3_login_versiones.py tests/test_a3_auth.py` → **24 passed**. La suite completa del repositorio:
149 passed, 9 skipped.
