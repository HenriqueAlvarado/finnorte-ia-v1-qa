# A3 · Paso 1 · Diseño asistido

Asistente usado: Claude Code (Claude Opus 5.5), 2026-12-04.

## Lo que pidió Luis (palabras originales)

> "creo que quiero algo normal y seguro, rol primero luego algo relacionado y así"
> "espero que esté bien y funcione con mucha gente, compleméntalo"
> (al preguntarle si poner un número de usuarios) "Ponle un número"

Luis definió la estructura del prompt (rol → contexto → tarea) y el requisito de que aguante mucha gente.
La IA redactó el prompt completo y eligió el número (500 usuarios al día, 50 a la vez); Luis lo aprobó.

## Prompt final

> **Rol:** Actúa como ingeniero de software senior especializado en seguridad de APIs.
>
> **Contexto:** Trabajo en FinNorte IA, un proyecto escolar de un banco ficticio. Nuestra variante es v1-qa:
> un servicio en FastAPI que recibe un requisito funcional (por ejemplo, "RF12 · Transferencia SPEI") y genera
> casos de prueba con un modelo de IA (Gemini). El servicio ya existe; falta el módulo de autenticación. Debe
> ser seguro, porque es del sector financiero, y debe funcionar bien con unos 500 usuarios al día y hasta 50
> usándolo al mismo tiempo.
>
> **Tarea:** Propón el diseño del módulo de autenticación con:
> 1. los endpoints (método y ruta);
> 2. las entradas y salidas de cada uno;
> 3. los errores y su formato;
> 4. las medidas de seguridad;
> 5. la arquitectura (qué piezas hay y cómo se conectan con el servicio).
>
> **Formato:** responde con tablas cortas y explica cada decisión de seguridad en una línea.

## Respuesta del asistente

### 1. Endpoints

| Método | Ruta | Para qué | Requiere token |
|---|---|---|---|
| POST | `/auth/register` | Crear cuenta | No |
| POST | `/auth/login` | Obtener tokens | No |
| POST | `/auth/refresh` | Renovar el token de acceso | Refresh token |
| POST | `/auth/logout` | Invalidar el refresh token | Sí |
| GET | `/auth/me` | Datos del usuario actual | Sí |
| POST | `/qa/generate` | Generar casos de prueba (endpoint existente) | Sí |

### 2. Entradas y salidas

| Endpoint | Entrada (JSON) | Salida 2xx |
|---|---|---|
| register | `email`, `password`, `nombre` | 201 `{id, email}` |
| login | `email`, `password` | 200 `{access_token, refresh_token, token_type: "bearer", expires_in: 3600}` |
| refresh | `refresh_token` | 200 `{access_token, expires_in: 3600}` |
| logout | — | 204 |
| me | — | 200 `{id, email, nombre, rol}` |

### 3. Errores

Formato único: `{"error": "<código>", "message": "<texto>"}`.

| Caso | Código HTTP | `error` |
|---|---|---|
| Datos inválidos | 400 | `invalid_input` |
| Correo ya registrado | 409 | `email_taken` |
| Usuario no existe | 404 | `user_not_found` |
| Contraseña incorrecta | 401 | `wrong_password` |
| Token expirado o inválido | 401 | `invalid_token` |
| Demasiados intentos | 429 | `too_many_attempts` |

### 4. Seguridad

| Medida | Por qué |
|---|---|
| Contraseñas con bcrypt (costo 12) | Hash lento con sal incluida; resiste ataques de diccionario. |
| JWT firmado con HS256 | Estándar, sin estado: el servicio no consulta la base en cada solicitud. |
| Access token de 1 hora, refresh de 7 días | Equilibrio entre seguridad y comodidad del usuario. |
| Límite de 5 intentos de login por minuto por IP | Frena la fuerza bruta. |
| Contraseña mínima de 8 caracteres con número | Evita contraseñas triviales. |
| HTTPS obligatorio | Cifra credenciales en tránsito. |
| Registrar cada login (correo, IP, resultado) | Auditoría. |
| Roles `admin` y `analista` en el token | Control de acceso por rol. |

### 5. Arquitectura

```
Cliente (Streamlit) ──HTTPS──> FastAPI
                                ├── router /auth  ──> AuthService ──> UserRepository ──> PostgreSQL
                                ├── dependencia get_current_user (valida el JWT)
                                └── router /qa (protegido) ──> variante.sistema() ──> Gemini
Redis: lista de refresh tokens revocados y contador de intentos por IP
```

Para 500 usuarios al día y 50 simultáneos basta un solo proceso de FastAPI con 2–4 workers de uvicorn; PostgreSQL
y Redis pueden ser servicios gestionados pequeños. El JWT sin estado permite escalar horizontalmente sin sesiones
compartidas.
