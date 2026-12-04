# A3 · Paso 3 · Implementación

Partí del `api/auth.py` original del kit del laboratorio (5 funciones con `NotImplementedError`). La IA escribió el
código; las decisiones de diseño fueron mías y salen del paso 2.

## Mis decisiones

| Decisión | Elegí | Por qué |
|---|---|---|
| Iteraciones de PBKDF2-SHA256 | 600,000 (el kit sugería 200,000) | Es la recomendación de OWASP; cada login tarda ~0.5 s en mi computadora, aceptable para 500 usuarios al día |
| Correo que no existe | Se verifica contra un hash falso | Así tarda lo mismo que un correo real y el tiempo no delata qué cuentas existen |
| Bloqueo | 5 fallos en 15 min, contados **por correo** | Por IP se evade cambiando de IP (paso 2) |
| 429 del bloqueo y del límite general | Con `Retry-After` | ing-07 lo pide |
| Entrada de `POST /v1/qa` | Solo `requisito`: 10–4000 caracteres, debe empezar con `RF` y un número | SEC-04: tipo, longitud y formato antes de usarlo |
| Falla de Gemini | 503 `problem+json` con `Retry-After: 60`, sin el texto del proveedor | SEC-05 e ing-07 |
| Límite de `/v1/qa` | El general de 30 por minuto por usuario | ing-07 permite 100, pero cada solicitud gasta ~4.5 llamadas a Gemini |

## Los 6 requisitos mínimos de la A3

| Requisito | Dónde |
|---|---|
| Hash con sal (PBKDF2) | `hash_contrasena`: `os.urandom(16)` + `pbkdf2_hmac("sha256", …, 600_000)` |
| Token de 15 minutos o menos | `emitir_token`: `exp = iat + VIGENCIA_S` (900 s) |
| Mismo mensaje para usuario inexistente y contraseña incorrecta | `login`: siempre `MENSAJE_CREDENCIALES` con 401 |
| Comparación en tiempo constante | `verificar_contrasena` y `validar_token`: `hmac.compare_digest` |
| Bloqueo tras intentos fallidos | `login`: 5 fallos en 15 min → 429 con `Retry-After` |
| La bitácora no guarda la contraseña | tabla `intentos (email, ts, ok)` |

## Hallazgo extra al integrar

`variante.leer_entrada()` acepta un campo `"archivo"` y lee esa ruta del disco. El `POST /v1/variante` del kit
recibe un `dict` libre, así que un usuario con token podría pedir `{"archivo": "../.env"}`. Mi `POST /v1/qa` solo le
pasa `{"requisito": …}` a `sistema()`, así que no tiene ese problema. Queda anotado como riesgo del endpoint del kit.
