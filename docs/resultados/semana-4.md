# Resultados de la semana 4: reranking y filtro por componente

Fecha: 2026-12-02 · mismas 60 preguntas de las semanas 2 y 3 (52 con respuesta) · sin LLM · índice por defecto (800/150, sin quitar encabezados) · CPU de laptop.

## Qué se agregó

- **Filtro por componente**: si la pregunta nombra un componente («BME280», «neo 6m», «NEO-6», «ATmega328»), BM25 y los embeddings solo buscan en los fragmentos de ese datasheet.
- **Reranker**: un cross-encoder ONNX local (fastembed) lee juntos la pregunta y cada uno de los mejores candidatos de la búsqueda, y los reordena por relevancia. Es más lento que los embeddings, pero suele ser más preciso.

## Configuraciones

Salida completa de `python -m datasheetgpt eval` en [semana-4-eval.md](semana-4-eval.md).

| Configuración | recall@1 | recall@5 | MRR@10 | s/pregunta |
|---|:---:|:---:|:---:|:---:|
| Línea base: híbrida | 35 % | 62 % | 0.46 | 0.03 |
| Solo BM25 | 23 % | 50 % | 0.33 | 0.02 |
| Solo embeddings | 33 % | 75 % | 0.50 | 0.01 |
| Híbrida + filtro | 33 % | 63 % | 0.45 | 0.03 |
| Solo embeddings + filtro | 37 % | 77 % | 0.52 | 0.01 |
| **Híbrida + filtro + reranker (nuevo valor por defecto)** | **54 %** | **73 %** | **0.62** | 1.57 |
| Solo embeddings + filtro + reranker | 50 % | 77 % | 0.61 | 1.96 |

## Modelo del reranker

Filtro activado; «candidatos» es cuántos fragmentos se le pasan al reranker. Medido con un script aparte antes de fijar el modelo.

| Modelo | Búsqueda | Candidatos | recall@1 | recall@5 | MRR@10 | s/pregunta |
|---|---|:---:|:---:|:---:|:---:|:---:|
| ms-marco-MiniLM-L-6-v2 (80 MB) | híbrida | 20 | 46 % | 71 % | 0.58 | 1.02 |
| ms-marco-MiniLM-L-6-v2 | híbrida | 50 | 44 % | 77 % | 0.57 | 3.01 |
| ms-marco-MiniLM-L-6-v2 | embeddings | 20 | 44 % | 77 % | 0.57 | 1.27 |
| ms-marco-MiniLM-L-6-v2 | embeddings | 50 | 42 % | 75 % | 0.55 | 3.11 |
| **ms-marco-MiniLM-L-12-v2 (120 MB)** | **híbrida** | **20** | **54 %** | **73 %** | **0.62** | **1.60** |
| ms-marco-MiniLM-L-12-v2 | híbrida | 50 | 54 % | 77 % | 0.63 | 5.94 |
| ms-marco-MiniLM-L-12-v2 | embeddings | 20 | 50 % | 77 % | 0.61 | 2.17 |
| ms-marco-MiniLM-L-12-v2 | embeddings | 50 | 54 % | 75 % | 0.62 | 6.32 |
| bge-reranker-base (1 GB) | híbrida | 20 | 50 % | 71 % | 0.59 | 4.97 |
| bge-reranker-base | híbrida | 50 | 48 % | 79 % | 0.61 | 13.38 |
| bge-reranker-base | embeddings | 20 | 48 % | 81 % | 0.60 | 5.03 |

La combinación bge-reranker-base + embeddings + 50 candidatos no se terminó de medir: con los otros resultados ya se veía que no compensaba su lentitud.

**Elección**: MiniLM-L-12 con búsqueda híbrida y 20 candidatos. Tiene casi el mejor MRR (0.62 contra 0.63 con 50 candidatos), pero es casi 4 veces más rápido. bge-reranker-base no mejora el MRR y es 3 a 8 veces más lento.

## Por componente (nuevo valor por defecto, recall@5)

| Componente | Línea base | Semana 4 |
|---|:---:|:---:|
| ATmega328P | 14 % | 14 % |
| BME280 | 62 % | 88 % |
| ESP32-S3 | 88 % | 88 % |
| INA219 | 71 % | 86 % |
| NEO-6M | 86 % | 100 % |
| RP2040 | 50 % | 75 % |
| SX1276 | 57 % | 57 % |

## Observaciones

- **El filtro casi no cambia nada por sí solo**, porque la búsqueda ya solía quedarse en el datasheet correcto. Igual se deja porque es barato y evita mezclar componentes.
- **El reranker es lo que mueve los números**: recall@1 sube 19 puntos.
- **ATmega328P sigue en 14 %.** Sus datos clave están en la portada, una lista de características compartida con ATmega48/88/168, y el reranker tampoco la sube. Va al issue #15 (tablas y estructura).
- **Costo**: unos 1.6 s por pregunta en CPU, más una descarga única de ~120 MB del modelo. `ask --sin-rerank` vuelve a la búsqueda rápida.
- En la pregunta de la semana 1 (dirección I²C del BME280 con SDO a GND), la página con `0x76` pasa del puesto 4 al 3.
