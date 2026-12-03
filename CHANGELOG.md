# Historial de cambios

Todos los cambios importantes del proyecto, de la versión más nueva a la más antigua.
El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones siguen [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

Semana 5 (en curso): herramientas para evaluar respuestas. Las métricas se publicarán con un modelo real.

### Añadido
- Verificación de citas: `ask` solo lista como fuentes las citas que corresponden a fragmentos recuperados y avisa si el modelo inventa una.
- `eval-respuestas`: mide respuestas correctas (heurística), rechazos correctos en preguntas sin respuesta y citas inventadas. Necesita `LLM_PROVIDER=ollama` o `gemini`; `--limite N` para cuotas pequeñas.

## [0.4.0]

Semana 4: reranking y filtro por componente.

### Añadido
- Reranker local (cross-encoder ONNX `Xenova/ms-marco-MiniLM-L-12-v2` con fastembed) sobre los 20 mejores candidatos.
- Filtro por componente: si la pregunta nombra un componente, solo se busca en su datasheet.
- `ask --sin-rerank` para respuestas más rápidas.
- `eval` compara 7 configuraciones y mide el tiempo por pregunta; por defecto guarda en `docs/resultados/eval.md`.

### Cambiado
- `ask` usa por defecto búsqueda híbrida + filtro + reranker.
- La salida de `ask` muestra `score=` en lugar de `rrf=`, porque ahora la puntuación puede venir del reranker.

### Resultados
- recall@1 35 % → 54 %, recall@5 62 % → 73 %, MRR@10 0.46 → 0.62 con las mismas 60 preguntas.
- Costo: ~1.6 s por pregunta en CPU (antes 0.03 s).

## [0.3.0]

Semana 3: experimentos de troceo.

### Añadido
- `ingest --size` y `--overlap` para elegir el tamaño de los fragmentos.
- `ingest --quitar-encabezados` (experimental): quita líneas que se repiten en al menos el 60 % de las páginas.
- `python -m datasheetgpt` funciona igual que el comando `datasheetgpt`, útil si Windows bloquea el `.exe` sin firma.
- `docs/resultados/semana-3.md` con 6 configuraciones medidas con las mismas 60 preguntas.

### Resultados
- Ninguna variante del troceo mejora la línea base (recall@5 híbrido 56–63 % contra 62 %; recall@1 baja de 35 % a 23–29 %).
- Solo embeddings se mantiene en 73–75 % de recall@5: el problema está en la fusión con BM25.
- Sin cambios en el comportamiento por defecto.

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
