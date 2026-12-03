# Seguridad

Si encuentras una vulnerabilidad, no abras un issue público: repórtala de forma privada desde **Security → Report a vulnerability** en este repositorio.

## Medidas

- **Interfaz web solo local**: escucha en `127.0.0.1` y rechaza peticiones con otro `Host` (protección contra DNS rebinding).
- **Cabeceras de seguridad**: CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options`, `Referrer-Policy` y `Permissions-Policy`.
- **Entradas acotadas**: peticiones de máximo 16 KB y validación con Pydantic (pregunta de 3 a 500 caracteres, `k` ≤ 10, de 2 a 5 componentes, cálculos en lista blanca).
- **PDFs**: solo se sirven los archivos de `data/sources.json` que existen en `data/pdfs`; no se aceptan rutas.
- **Errores**: la API responde mensajes genéricos, sin trazas internas.
- **Límite de consultas** por IP y **protección básica contra inyección de instrucciones** antes de llamar al modelo.
- **Secretos**: la clave del modelo solo vive en `.env`, que está en `.gitignore`.
- **Dependencias**: versiones acotadas en `pyproject.toml`, `pip-audit` y CodeQL en CI, y Dependabot semanal.
