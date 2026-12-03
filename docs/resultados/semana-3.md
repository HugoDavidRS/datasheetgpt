# Resultados de la semana 3: troceo

Fecha: 2026-12-02 · mismas 60 preguntas de la semana 2 (52 con respuesta) · sin LLM · `python -m datasheetgpt eval` después de reindexar con cada configuración.

## Qué se probó

1. **Quitar encabezados y pies repetidos.** Una línea se considera encabezado si, ignorando los números, aparece en al menos el 60 % de las páginas y tiene 4 letras o más. Las líneas con pocas letras se conservan porque suelen ser valores de tablas. Lo que se quita en cada PDF:

   | PDF | Líneas quitadas |
   |---|---|
   | ATmega328P | `ATmega#A/PA/...`, `DS#B-page #`, `Data Sheet Complete`, `# Microchip Technology Inc.` |
   | BME280 | `Bosch Sensortec \| BME# Data sheet`, `Document number: ...`, `Modifications reserved \| ...` |
   | ESP32-S3 | `ESP#-S# Series Datasheet v#.#`, `Espressif Systems`, `Submit Documentation Feedback` |
   | INA219 | `www.ti.com`, `SBOS#G ...`, `Product Folder Links: INA#`, `Copyright © ...`, `Submit Documentation Feedback` |
   | NEO-6M | `GPS.G#-HW-#-E`, `NEO-# - Data Sheet`, `Page # of #` |
   | RP2040 | `RP# Datasheet` |
   | SX1276 | `DATASHEET`, `Page #`, `Rev. # - May #`, `WIRELESS & SENSING PRODUCTS`, `www.semtech.com`, `©# Semtech Corporation` |

2. **Cortar los fragmentos en un espacio** en lugar de a mitad de palabra.
3. **Poner el nombre del componente delante del texto que se indexa** (`BME280: ...`), por si el encabezado quitado era lo que ayudaba a ubicar el documento.
4. **Otros tamaños de fragmento**: 1200/200 y 500/100 caracteres.

## Resultados

| # | Configuración | Fragmentos | Híbrida r@1 | Híbrida r@5 | Híbrida MRR | BM25 r@5 | Embeddings r@5 |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| 0 | **Línea base** (800/150, sin limpiar) | 4,903 | **35 %** | 62 % | **0.46** | 50 % | 75 % |
| 1 | Sin encabezados (`--quitar-encabezados`) | 4,785 | 29 % | 63 % | 0.45 | 46 % | 73 % |
| 2 | 1 + corte en espacios | 4,792 | 27 % | 63 % | 0.44 | 46 % | 73 % |
| 3 | 2 + componente delante | 4,792 | 27 % | 63 % | 0.43 | 50 % | 75 % |
| 4 | 3 con 1200/200 | 3,368 | 27 % | 58 % | 0.42 | 50 % | 75 % |
| 5 | 3 con 500/100 | 7,343 | 23 % | 56 % | 0.39 | 46 % | 73 % |

Por componente, línea base contra la opción 1 (híbrida, recall@5):

| Componente | Línea base | Sin encabezados |
|---|:---:|:---:|
| ATmega328P | 14 % | 29 % |
| BME280 | 62 % | 50 % |
| ESP32-S3 | 88 % | 75 % |
| INA219 | 71 % | 57 % |
| NEO-6M | 86 % | 86 % |
| RP2040 | 50 % | 75 % |
| SX1276 | 57 % | 71 % |

## Conclusión

- **Ninguna configuración mejora la línea base.** recall@5 se mueve 1 punto (una pregunta vale 1.9 puntos) y recall@1 baja de 35 % a 23–29 %.
- Quitar encabezados ayuda en unos componentes (ATmega328P, RP2040, SX1276) y empeora otros (BME280, ESP32-S3, INA219): con 7–8 preguntas por componente es ruido, no una tendencia.
- **Solo embeddings queda en 73–75 % de recall@5 en todas las configuraciones.** El cuello de botella no es el troceo: es la fusión con BM25, que baja los resultados de 75 % a 62 %.
- Por eso el comportamiento por defecto no cambia. Quitar encabezados queda como opción (`ingest --quitar-encabezados`) para probarla junto con el reranking de la semana 4. Cortar en espacios y poner el componente delante se descartaron.
- No se intentó extraer tablas como tablas ni guardar títulos de sección: queda en el issue #15.
