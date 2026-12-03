# Historial de cambios

Todos los cambios importantes del proyecto, de la versión más nueva a la más antigua.
El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones siguen [Versionado Semántico](https://semver.org/lang/es/).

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
