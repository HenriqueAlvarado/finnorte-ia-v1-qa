# A3 · Paso 2 · Evaluación de la propuesta del asistente

Evaluación de Luis sobre la propuesta de `01_diseno_asistido.md`, contra las reglas del corpus de FinNorte
(`corpus/comun/ing-07-estandares-api.md`, `corpus/v2-revisor/sec-03-logs-sin-pii.md`,
`corpus/v2-revisor/sec-06-criptografia.md`) y los requisitos mínimos de la A3.

Método: la IA puso cada punto de la propuesta como opción (mezclando puntos que cumplen y que no cumplen) y Luis
marcó cuáles fallan. Primero respondió en texto libre ("algunas", "schemas idk", "mirar físicamente"); como no
alcanzaba para evaluar, se pasó a opciones.

## Fallas que Luis identificó

| Parte de la propuesta | Regla que rompe | Por qué importa |
|---|---|---|
| Errores como `{"error", "message"}` | ing-07: errores en `application/problem+json` con `type`, `title`, `status`, `detail` y `trace_id` | Sin `trace_id` no se puede rastrear un error en la bitácora; el cliente no recibe un formato estándar |
| Rutas `/auth/login` y `/qa/generate` sin versión | ing-07: la versión mayor va en la ruta (`/v1/`) | Un cambio incompatible rompería a todos los clientes a la vez |
| `404 user_not_found` y `401 wrong_password` | Requisito A3: mismo mensaje para usuario inexistente y contraseña incorrecta | Permite enumerar qué correos existen |
| Registrar cada login con correo e IP | SEC-03: los logs no incluyen correo completo ni tokens | La bitácora se vuelve una lista de clientes |
| Access token de 1 hora y refresh de 7 días | ing-07: tokens de acceso de 15 minutos | Un token robado sirve 4 veces más tiempo, y el refresh lo extiende una semana. **Luis no lo marcó al principio; lo agregó tras la revisión de la IA** |


### Revisión de la IA sobre las respuestas de Luis

Luis pidió validar sus respuestas y corregir las equivocadas con su explicación.

- Las 4 fallas que marcó son correctas, y también lo es no marcar HTTPS, bcrypt ni el secreto en `.env`.
- **Faltó el token de 1 hora** (arriba): ing-07 fija 15 minutos sin excepción, y la propuesta además agrega un refresh
  de 7 días que la regla no contempla. Luis aceptó la corrección.
- Matiz sobre el log: SEC-03 prohíbe el correo completo; la IP no está en la lista, pero tampoco aporta para auditar
  si ya hay `trace_id` e identificador interno.
- Observación extra de la IA, aceptada por Luis: el bloqueo de 5 intentos **por IP** se evade cambiando de IP; el
  requisito de la A3 es bloquear tras intentos fallidos, y conviene contarlos **por cuenta** (correo).

Puntos que Luis consideró correctos: HTTPS obligatorio, bcrypt con costo 12 (SEC-06 lo permite) y leer el secreto
del JWT de una variable de entorno (SEC-01).

## ¿Se puede implementar así?

No tal cual. Para unos 500 usuarios al día y 50 a la vez, PostgreSQL y Redis son más de lo necesario: **basta
SQLite**, y el conteo de intentos fallidos se guarda en la misma base, sin Redis.

Justificación (la IA la explicó y Luis la aceptó): 500 logins al día son menos de uno por minuto; SQLite maneja
miles de lecturas por segundo y escribe un intento por login, así que no hay cuello de botella. Su límite real es que
vive en un solo servidor: si el servicio se reparte en varias máquinas, ahí sí se necesita PostgreSQL (y Redis para
el conteo compartido). El refresh token y la lista de revocados también se quitan: con tokens de 15 minutos el
usuario vuelve a iniciar sesión.

## Riesgo sin validación humana

El más grave, según Luis: **enumeración de usuarios**. Con respuestas distintas (404 vs 401), un atacante prueba
correos hasta saber cuáles existen y después concentra la fuerza bruta en esas cuentas.
