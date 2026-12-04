# Costo con supuestos · eval_av2.json

- Ejecuciones evaluadas: 115 (95 llamaron al modelo, 20 se abstuvieron sin llamarlo)
- Costo total: US$0.8280 → **costo por solicitud: US$0.0072** (solo las que llaman al modelo: US$0.0087; máximo US$0.0132)
- Latencia por solicitud: mediana 15.7 s · **p95 50.5 s**
- Precio usado (US$ por 1M tokens, entrada/salida): gemini (0.25, 1.5)
- Llamadas al modelo por solicitud: 4.5 si no se abstiene → 3.72 en promedio

| Escenario | Solicitudes al día | Costo del producto al mes | CI al mes | Total al mes | Supuestos |
|---|---|---|---|---|---|
| Bajo | 50 | US$10.80 | US$0.00 | **US$10.80** | mezcla del set de evaluación; sin CI con modelo |
| Medio | 500 | US$108.00 | US$19.87 | **US$127.88** | + 2 corridas de CI con el contrato al día (23×2 ejecuciones c/u) |
| Alto | 5,000 | US$1,080.03 | US$99.36 | **US$1,179.40** | + 10 corridas de CI al día; requiere capa de pago (ver techo) |

## Techo de escala

- Capa gratuita: 500 llamadas/día ÷ 3.72 llamadas por solicitud = **135 solicitudes al día** (≈0.09 por minuto).
- Servidor (un proceso uvicorn): 40 hilos × 60 s ÷ 15.7 s de mediana = **153 solicitudes por minuto**.
- Límite propio del servicio: 30 solicitudes por minuto **por usuario** (API_LIMITE).
- Proveedor de pago: techo = RPM de la llave ÷ 4.5 (pasar --rpm con el valor que muestra AI Studio).
