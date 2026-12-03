# Historial de cambios

Todos los cambios importantes del proyecto, de la versión más nueva a la más antigua.
El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones siguen [Versionado Semántico](https://semver.org/lang/es/).

## [0.2.0]

Semana 2: conjunto de evaluación y línea base.

### Añadido
- `eval/preguntas.jsonl`: 60 preguntas sobre los 7 datasheets indexados (direcciones I²C, voltajes, registros, pines, tiempos), con respuesta corta y páginas comprobadas contra el PDF; 8 no tienen respuesta en los PDFs.
- `datasheetgpt eval`: recall@1, recall@5 y MRR@10 por modo de búsqueda y por componente; guarda `docs/resultados/semana-2.md`.
- `search(..., mode=)` para comparar búsqueda híbrida, solo BM25 y solo embeddings.
- Prueba en CI que valida el formato del conjunto de evaluación.

### Resultados
- Línea base híbrida: recall@1 35 %, recall@5 62 %, MRR@10 0.46.
- Solo embeddings rinde más que la híbrida (recall@5 75 %); ATmega328P es el componente más débil.

## [0.1.0]

Semana 1: RAG con citas.

### Añadido
- `download`: baja los datasheets desde los sitios oficiales e indica cómo bajar a mano los que fallan.
- `ingest`: extracción por página con PyMuPDF, fragmentos de ~800 caracteres, embeddings locales y BM25.
- `ask`: búsqueda híbrida con Reciprocal Rank Fusion y citas `[archivo p. N]`.
- Proveedores intercambiables: `none`, `ollama` y `gemini`.
- 13 pruebas sin red y GitHub Actions con Python 3.11 y 3.13.

### Límites conocidos
- STM32F103, MPU-6050 y DS18B20 se descargan a mano.
- `ollama` y `gemini` aún no se prueban con un modelo real.
- `ingest` rehace el índice completo (14 min en CPU).
