# Historial de cambios

Todos los cambios importantes del proyecto, de la versión más nueva a la más antigua.
El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones siguen [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

## [1.0.0]

Semana 8: versión para el portafolio, sin demo pública.

### Añadido
- Demo grabada en local con Gemini: GIF en el README (`docs/images/demo.gif`) y video (`docs/demo.webm`).
- README final: secciones «Qué aprendí» y «Limitaciones», métricas finales de búsqueda y respuestas.
- La web muestra negritas, código y viñetas del modelo en lugar de los asteriscos.

## [0.9.0]

Semana 5 terminada con Gemini real, agente con herramientas y pruebas con modelo en la web.

### Añadido
- Métricas de respuestas con `gemini-3.1-flash-lite`: 85 % correctas y citadas (44/52), 0 citas inventadas, 8/8 rechazos correctos, 0.9 s por respuesta (`docs/resultados/respuestas.md`).
- `ask --agente` y casilla en la web: el modelo usa `buscar_datasheet`, `comparar`, `decodificar_registro` y `calcular` mediante tool calling (máximo 5 pasos). La web muestra cada herramienta usada y los fragmentos que consultó; las páginas de las tablas de registros cuentan como fuentes.
- `eval-respuestas` guarda las respuestas en `respuestas.jsonl`, reanuda solo las que faltan con el mismo modelo, recalifica las guardadas sin llamar al modelo y se detiene tras 3 errores seguidos (cuota agotada).
- `eval-respuestas --pausa` y reintentos del cliente de Gemini para el nivel gratuito (antes en la rama `feat/pausa-gemini`).
- En la web, las citas dentro de la respuesta también abren su página.

### Cambiado
- La verificación de citas entiende citas agrupadas: `[a.pdf p. 2, p. 10]`, `[a.pdf p. 2, 9]` y `[a.pdf p. 10, b.pdf p. 125]`.
- La heurística de «correcta» acepta `399Fh` = `0x399F`, números en palabras («eight») y la mu griega (`μs`), y trata lo que va entre paréntesis como otra forma del mismo valor.

## [0.8.0]

Semana 7, segunda parte: indexado incremental. Adelanta de la semana 8 la documentación que no depende de publicar.

### Añadido
- Indexado incremental: `data/index/manifest.json` guarda el SHA-256 y el componente de cada PDF. `ingest` solo extrae y calcula embeddings de los PDFs nuevos o cambiados, reutiliza el resto y quita los que salieron de `sources.json`. BM25 se recalcula siempre (segundos).
- `ingest --completo` para rehacer todo; también se rehace si cambian `--size`, `--overlap` o `--quitar-encabezados`, o si falta el manifiesto (por ejemplo, tras una corrida cortada a medias).
- README: diagramas de indexado y de consulta actualizados, tabla de métricas por semana y guía rápida de la interfaz web.
- Plan de OCR documentado en el issue #11 (sin instalar Tesseract todavía: ningún PDF indexado es escaneado).

### Quitado
- `ingest.ingest_all`, reemplazada por `index.update`.

## [0.7.0]

Semana 7, primera parte: robustez de la interfaz web, sin depender del modelo. Indexado incremental, OCR y más datasheets siguen pendientes en el issue #11.

### Añadido
- Límite de consultas por IP (20 por minuto, `WEB_LIMITE_POR_MINUTO`) en `/api/ask` y `/api/comparar`, con 429 y `Retry-After`.
- Caché en memoria de búsquedas (256) y respuestas del modelo (128); las preguntas se comparan con espacios normalizados.
- Protección básica contra inyección de instrucciones: datos entre etiquetas `<excerpts>`/`<question>` que no se pueden cerrar desde el texto, regla en el prompt y detección de frases típicas en inglés y español que evita llamar al modelo (web y `ask`).
- Registro de latencia en `data/logs/latencia.jsonl` (sin guardar la pregunta) y `datasheetgpt latencia` con mediana y p95.

### Cambiado
- El prompt usa etiquetas `<excerpts>` y `<question>` en lugar de texto libre. 66 pruebas.

## [0.6.0]

Semana 6: interfaz web y herramientas sin modelo. Incluye las herramientas de la semana 5, que sigue abierta hasta medir respuestas con un modelo real.

### Añadido
- `datasheetgpt web`: interfaz local con FastAPI en `http://127.0.0.1:8000`. Los fragmentos llegan primero y la respuesta del modelo se transmite en NDJSON conforme se genera; al final marca las citas verificadas y las inventadas. Sin modelo (o sin clave) muestra los fragmentos y un aviso.
- Visor de la página citada: cada cita abre al lado su página renderizada con PyMuPDF (`/pdf/{archivo}/{página}.png`), con página anterior y siguiente. Solo se sirven los PDFs de `sources.json`.
- `comparar`: la misma pregunta en el datasheet de cada componente (2 a 5), con su cita.
- `registro`: decodifica BME280 `0xF2`, `0xF4`, `0xF5` e INA219 `0x00` campo por campo desde `data/registros.json`, con la página de cada tabla.
- `calc ohm | divisor | led`, con sufijos de esquemático (`4.7k`, `20m`) y el valor E12 igual o mayor para el LED.
- `search(components=...)` para limitar la búsqueda a componentes dados.
- Extra opcional `.[web]` (FastAPI y uvicorn). 54 pruebas, todas sin red.
- Verificación (semana 5) de citas: `ask` solo lista como fuentes las citas que corresponden a fragmentos recuperados y avisa si el modelo inventa una.
- `eval-respuestas` (semana 5): mide respuestas correctas (heurística), rechazos correctos en preguntas sin respuesta y citas inventadas. Necesita `LLM_PROVIDER=ollama` o `gemini`; `--limite N` para cuotas pequeñas.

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
