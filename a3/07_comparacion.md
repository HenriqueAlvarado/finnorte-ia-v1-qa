# A3 · Paso 7 · Comparación de las 4 versiones

> Redacción: la IA armó esta tabla a partir del código y las pruebas de `a3/` y de `tests/test_a3_*.py`;
> Luis la revisó. Las decisiones de la segunda tabla sí son de Luis (pasos 2 a 6).

Escala: 1 (malo) a 5 (muy bueno).

| Criterio | Original | Seguridad | Eficiencia | Mantenible |
|---|---|---|---|---|
| **Seguridad** | 1 · credenciales en el código, texto plano, `==`, mensajes que delatan usuarios | **5** · PBKDF2 con sal, `compare_digest`, mismo mensaje, bloqueo, bitácora sin contraseña | 4 · hash y tiempo constante, pero sin bloqueo ni bitácora | 3 · hash y mismo motivo, pero un usuario inexistente responde más rápido (no usa hash falso) y no bloquea |
| **Claridad** | 3 · corto, pero devuelve textos ambiguos con un espacio de más | 3 · hace muchas cosas en una función | 3 · clase con dos formas de cargar usuarios | **5** · tipos, `Enum`, `Sesion`, docstrings; se lee qué devuelve |
| **Eficiencia** | 5 en tiempo (no hay hash), pero no es comparable: no protege nada | 3 · busca en `dict` O(1), calcula el hash en cada login | **5** · `dict` O(1) y hashes precalculados al cargar | 3 · igual que seguridad |
| **Escalabilidad** | 1 · un `if` por usuario | 3 · O(1), pero el diccionario vive en memoria | 4 · O(1) con 10,000 usuarios probado | **5** · el repositorio se inyecta: se cambia a SQLite o PostgreSQL sin tocar `login()` |
| **Facilidad de prueba** | 2 · fácil de llamar, pero las pruebas terminan comparando textos | 4 · fallos y bitácora entran como parámetros | 4 · se construye con usuarios de prueba | **5** · se le inyecta un repositorio falso (`test_repositorio_inyectado`) |

**Lectura:** ninguna versión gana en todo. La versión de `api/auth.py` del servicio junta lo mejor: la seguridad de
la versión 1 (más el hash falso que le falta a la mantenible) y el almacenamiento en una base SQLite separado de la
lógica, como en la versión 3.

## Recomendaciones de la IA: aceptadas, modificadas y descartadas

| Recomendación del asistente | Decisión de Luis | Criterio técnico |
|---|---|---|
| bcrypt con costo 12 (paso 1) | **Modificada** → PBKDF2-SHA256 con 600,000 iteraciones | SEC-06 permite ambos; PBKDF2 viene en la biblioteca estándar (sin dependencias) y 600,000 es lo que recomienda OWASP |
| JWT de 1 hora + refresh de 7 días | **Descartada** → token de 15 min sin refresh | ing-07 fija 15 minutos |
| Errores `{"error", "message"}` | **Descartada** → `problem+json` con `trace_id` | ing-07 |
| 404 `user_not_found` y 401 `wrong_password` | **Descartada** → un solo 401 "Correo o contraseña incorrectos" | Requisito A3; evita enumerar usuarios |
| Log con correo e IP de cada login | **Modificada** → tabla `intentos (email, ts, ok)` local, sin contraseña ni IP | SEC-03 |
| 5 intentos por minuto por IP | **Modificada** → 5 fallos en 15 min por cuenta, con `Retry-After` | Por IP se evade; ing-07 pide `Retry-After` |
| PostgreSQL + Redis | **Descartada** → SQLite | 500 usuarios al día no lo justifican |
| Roles `admin`/`analista` en el token | **Descartada** | v1-qa no tiene acciones distintas por rol; sería código sin uso |
| HTTPS obligatorio | **Aceptada** | Credenciales cifradas en tránsito |
| Contraseña mínima de 8 caracteres | **Aceptada** | Ya la valida `registrar()` |
| Cachear logins exitosos / bajar iteraciones (opciones del paso 5) | **Descartadas** | Un caché de credenciales es otro secreto; lo lento del hash es la defensa |
| Pruebas generadas por el asistente (paso 6) | **Modificadas** | Protegían el bug del espacio, no revisaban el mensaje ni el bloqueo y no probaban el servicio |
