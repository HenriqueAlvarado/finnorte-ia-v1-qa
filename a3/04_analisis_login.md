# A3 · Paso 4 · Análisis del `login()` oficial

```python
def login(user, password):
    if user == "admin":
        if password == "1234":
            return "access granted"
        else:
            return "wrong password"
    return "user not found "
```

## Prompt (misma estructura que el paso 1, elegida por Luis)

> **Rol:** Actúa como revisor de seguridad de código en un banco.
>
> **Contexto:** En FinNorte IA (proyecto escolar de un banco ficticio) tenemos esta función `login()` en Python y
> queremos reemplazarla por una versión segura dentro de un servicio FastAPI.
>
> **Tarea:** Analiza la función y entrega una tabla con las columnas: problema, explicación técnica, impacto real
> y tipo de mejora (seguridad, eficiencia o mantenibilidad).
>
> *(Se pegó la función de arriba.)*

## Respuesta del asistente (Claude Code, 2026-12-04)

| Problema | Explicación técnica | Impacto real | Tipo de mejora |
|---|---|---|---|
| Credenciales escritas en el código | Usuario `admin` y contraseña `1234` están como literales en el código fuente | Cualquiera con acceso al repositorio conoce la contraseña; cambiarla exige un despliegue | Seguridad |
| Contraseña en texto plano | Se compara la contraseña tal cual, sin hash ni sal | Si se filtra el código o la base, la contraseña queda expuesta | Seguridad |
| Contraseña débil | `1234` aparece en cualquier diccionario de contraseñas comunes | Se adivina en el primer intento de fuerza bruta | Seguridad |
| Mensajes distintos para usuario y contraseña | `"wrong password"` vs `"user not found "` | Permite saber qué usuarios existen (enumeración) | Seguridad |
| Comparación con `==` | La comparación de cadenas termina en el primer carácter distinto | Un atacante podría medir tiempos para adivinar la contraseña | Seguridad |
| Sin límite de intentos | Se puede llamar sin restricción | Fuerza bruta ilimitada | Seguridad |
| Un solo usuario fijo | Solo existe `admin` | No sirve para más de una persona | Mantenibilidad |

## Evaluación de Luis

**Faltantes que Luis detectó:**

| Problema que el asistente no mencionó | Explicación técnica | Impacto real | Tipo de mejora |
|---|---|---|---|
| `"user not found "` termina con espacio | La cadena trae un espacio al final | Un `if r == "user not found"` nunca coincide: error silencioso de quien llama a la función | Mantenibilidad |
| No hay bitácora de intentos | No se registra quién intentó entrar ni cuándo | No se puede auditar ni detectar un ataque de fuerza bruta | Seguridad |

Luis descartó correctamente tres opciones falsas que no están en el código: SQL concatenado, MD5 y `random`.

### Revisión de la IA sobre la evaluación de Luis (Luis pidió validar y corregir)

Faltaron tres problemas reales, que Luis aceptó tras la explicación:

| Problema | Explicación técnica | Impacto real | Tipo de mejora |
|---|---|---|---|
| Devuelve textos, no un token ni una excepción | El resultado es `"access granted"` u otra cadena | Quien la llama tiene que comparar textos; no hay sesión ni expiración, y cada solicitud tendría que reenviar la contraseña | Seguridad y mantenibilidad |
| Sin validación de entrada | No revisa tipo ni longitud de `user` y `password` | Un `None` o un texto de megabytes llega directo a la comparación (SEC-04) | Seguridad |
| La tabla no trae ninguna fila de eficiencia | La tarea pedía clasificar por tipo y el asistente solo usó seguridad y mantenibilidad | El análisis no sirve para la versión de eficiencia del paso 5 | Eficiencia (ausente) |

**Veredicto.** Luis lo marcó primero como *suficiente*. Se corrigió a **incompleta**: lo de seguridad es correcto, pero
el propio Luis encontró dos problemas reales que el asistente no mencionó y en la revisión aparecieron tres más. Una
respuesta suficiente no deja fuera un error de lógica (el espacio) ni una categoría entera (eficiencia). El prompt
pedía el rol de *revisor de seguridad*, y eso sesgó el análisis hacia seguridad: es una lección para el prompt.
