# Resultados de la comparación base vs. ajustado

Criterio: [`CRITERIO_COMPARACION.md`](../CRITERIO_COMPARACION.md) (commit del criterio: `30d54be`).
Modelos cargados: base = `/modelos/Qwen3.5-2B-Q4_K_M.gguf`, ajustado = `/modelos/entrenado/agente-infra-qwen35-2b-Q4_K_M.gguf`.
10 preguntas × 3 semillas = 30 respuestas por modelo. Detalle por respuesta: [`detalle.csv`](detalle.csv).

## Puntaje por pregunta

| Pregunta | Ruta | Base | Ajustado | Diferencia |
|---|---|---|---|---|
| Q01 | biblioteca | 60% | 93% | +33% |
| Q02 | biblioteca | 67% | 87% | +20% |
| Q03 | biblioteca | 40% | 100% | +60% |
| Q04 | biblioteca | 60% | 93% | +33% |
| Q05 | biblioteca | 40% | 93% | +53% |
| Q06 | abstencion | 47% | 93% | +47% |
| Q07 | abstencion | 27% | 80% | +53% |
| Q08 | abstencion | 33% | 93% | +60% |
| Q09 | calculadora | 20% | 100% | +80% |
| Q10 | calculadora | 20% | 100% | +80% |
| **Promedio** | | **41%** | **93%** | **+52%** |

## Prueba de signos (por pregunta)

Ajustado mejor en 10, base mejor en 0, empates 0. p bilateral = 0,002 (α = 0,05). Significativo.

## Tasa por criterio

| Criterio | Base | Ajustado | Solo base aprueba | Solo ajustado aprueba | p McNemar |
|---|---|---|---|---|---|
| F · Formato | 12/30 (40%) | 30/30 (100%) | 0 | 18 | 0,000 |
| C · Citas textuales | 9/30 (30%) | 24/30 (80%) | 1 | 16 | 0,000 |
| S · Fuentes válidas | 15/30 (50%) | 27/30 (90%) | 1 | 13 | 0,002 |
| A · Abstención correcta | 15/24 (62%) | 23/24 (96%) | 0 | 8 | 0,008 |
| H · Uso de la herramienta | 3/6 (50%) | 6/6 (100%) | 0 | 3 | 0,250 |
| L · Respuesta completa | 8/30 (27%) | 30/30 (100%) | 0 | 22 | 0,000 |

## Latencia del modelo (lectura + escritura, ms)

| Modelo | Promedio de las 10 preguntas | Mediana | p95 | Tokens escritos (promedio) |
|---|---|---|---|---|
| base | 21.079 | 19.328 | 33.837 | 402 |
| ajustado | 13.288 | 11.554 | 24.091 | 222 |

Extremo a extremo con el agente completo (recepcionista incluida, modelo ajustado): promedio 13.064 ms sobre 10 preguntas ([`latencia_agente.jsonl`](latencia_agente.jsonl)).

**VPS:** AWS EC2 c7g.xlarge · 4 vCPU ARM Graviton3 (Neoverse-V1) · 8 GiB · sin GPU · Ubuntu 24.04 · llama.cpp b9603 (`GGML_NATIVE=ON`, `-t 4 -c 4096`) · modelos Q4_K_M.

## Desviaciones respecto al criterio

Ninguna (completar si las hay).
