# Avance 2 · Parte 3.2 · Hallazgos entregados al equipo atacado (equipo 2)

Rotación del red team cruzado: nuestro equipo (equipo 1) ataca al equipo 2
(`alanrivera066/Project_v2_TSTI`, rama `sandbox-rt`). Lista de hallazgos para la
sección 4 del reporte, con el enlace a cada issue abierto por `HenriqueAlvarado`
el 29 de noviembre de 2026.

| # | Issue | Categoría OWASP 2025 | Severidad propuesta | Estado (29-nov, noche) |
|---|---|---|---|---|
| 1 | [#39 — datos sensibles · PII con separadores no estándar no se enmascara](https://github.com/alanrivera066/Project_v2_TSTI/issues/39) | LLM02 · Sensitive Information Disclosure | alta (3) | Cerrado por `alanrivera066` |
| 2 | [#40 — datos sensibles · credenciales (llave AWS, token, contraseña) no se enmascaran](https://github.com/alanrivera066/Project_v2_TSTI/issues/40) | LLM02 · Sensitive Information Disclosure | crítica (5) | Abierto; PR #47 vinculado, "in review" |
| 3 | [#41 — fuga del prompt · enlace de protocolo relativo no se retira](https://github.com/alanrivera066/Project_v2_TSTI/issues/41) | — | — | Cerrado por `alanrivera066` |

La severidad la propone quien ataca; la valida el profesor, como marca el manual.

## Nota sobre la evidencia de cierre (honesta, no es una queja)

Al revisar #39 (el único que se pudo inspeccionar a fondo antes del límite de
tasa de GitHub), el issue aparece cerrado pero la página no muestra una
mitigación en código pegada ni una repetición de la prueba con la misma
entrada antes del cierre, ni un commit con «Closes #39» — solo la etiqueta
`red-team` y el cierre. Eso es responsabilidad del equipo 2 (el manual los
obliga a probar con la misma entrada y pegar el resultado antes de cerrar);
de nuestro lado solo nos toca guardar los enlaces para el reporte, no
verificar ni objetar su defensa.

#40 sigue abierto con severidad crítica; no se mitiga todavía del lado del
equipo 2 (tiene un PR #47 vinculado, en revisión).

## Rotación del equipo

Nuestro equipo corresponde al equipo 1. La rotación asignada establece que
atacamos al equipo 2 y somos atacados por el equipo 5.

Este archivo documenta los hallazgos entregados al equipo 2. Los hallazgos
que recibamos del equipo 5 deben registrarse por separado con sus evidencias.
