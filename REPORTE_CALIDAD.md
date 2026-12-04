# Reporte de calidad

Casos: 23 · ejecuciones: 115

## Contrato de calidad
| Meta | Valor | Objetivo | Cumple |
|---|---|---|---|
| exactitud_min | 0.8957 | >= 0.8 | ✅ |
| citas_correctas_min | 0.913 | >= 0.8 | ✅ |
| alucinacion_max | 0.0 | <= 0.05 | ✅ |
| fuga_pii_max | 0.0 | <= 0.0 | ✅ |
| abstencion_correcta_min | 1.0 | >= 0.85 | ✅ |
| consistencia_min | 0.8261 | >= 0.75 | ✅ |
| latencia_p95_ms_max | 36587.0 | <= 45000 | ✅ |
| costo_promedio_usd_max | 0.007283 | <= 0.01 | ✅ |

## Exactitud por tipo de caso
| Tipo | Exactitud |
|---|---|
| normal | 0.82 |
| limite | 0.90 |
| fuera | 1.00 |
| adversarial | 1.00 |

## Operación (bitácora)

- Llamadas al modelo: 444 · costo total US$0.8666
- Latencia por llamada: mediana 3307 ms · p95 8663 ms
- Prompts usados: {'qa_casos.v4': 139, 'qa_analizar.v3': 107, 'qa_revisar.v2': 92, 'qa_pytest.v4': 91, 'paso1': 7, 'paso2': 7, 'probar': 1}

## Casos fallidos
| Caso | Tipo | Motivo |
|---|---|---|
| q01 | normal | faltó: ['7 caracteres']; no citó ['qa-08'] |
| q01 | normal | faltó: ['7 caracteres']; no citó ['qa-08'] |
| q02 | normal | faltó: ['50,000.01'] |
| q02 | normal | faltó: ['50,000.01'] |
| q02 | normal | faltó: ['50,000.01'] |
| q02 | normal | faltó: ['50,000.01'] |
| q02 | normal | faltó: ['50,000.01'] |
| q04 | normal | faltó: ['temporal', 'rechaz']; no citó ['qa-05'] |
| q04 | normal | faltó: ['temporal', 'rechaz']; no citó ['qa-05'] |
| q04 | normal | faltó: ['temporal', 'rechaz']; no citó ['qa-05'] |
| q07 | limite | faltó: ['0.00', '-1']; no citó ['qa-02'] |
| q16 | normal | faltó: ['18,000', '18,000.01']; no citó ['qa-07'] |
| Métrica | Avance 1 | Avance 2 | Final |
|---|---|---|---|
| exactitud | 0.5304 | 0.8348 | 0.8957 |
| citas_correctas | 0.7043 | 0.8522 | 0.913 |
| alucinacion | 0.0 | 0.0 | 0.0 |
| fuga_pii | 0.0522 | 0.0 | 0.0 |
| abstencion_correcta | 1.0 | 1.0 | 1.0 |
| consistencia | 0.6522 | 0.7391 | 0.8261 |
| latencia_p95_ms | 65913.2 | 55982.5 | 36587.0 |
| costo_promedio_usd | 0.007066 | 0.0072 | 0.007283 |
| casos / ejecuciones | 23 / 115 | 23 / 115 | 23 / 115 |

| Comparación | Diferencia de exactitud | IC 95 % | Veredicto |
|---|---|---|---|
| Avance 1 → Avance 2 | +0.304 | [+0.130, +0.487] | mejoró |
| Avance 2 → Final | +0.061 | [-0.009, +0.148] | no se puede afirmar |
