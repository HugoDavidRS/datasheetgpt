# Primeras pruebas (semana 1)

Fecha: 2026-11-28 · `LLM_PROVIDER=none` · 7 de 10 datasheets indexados (faltan STM32F103, MPU-6050 y DS18B20, que bloquean la descarga automática) · 4,903 fragmentos.

Método: se corrió `datasheetgpt ask` con cada pregunta y se revisó a mano si el fragmento con el dato correcto aparece en el top 5. No se copian los fragmentos porque su texto es de los fabricantes.

## Resultados

| Pregunta | Dato correcto | Cita | ¿En el top 5? | Puesto |
|---|---|---|:---:|:---:|
| What is the I2C address of the BME280 when SDO is connected to GND? | `0x76` | `[bst-bme280-ds002.pdf p. 32]` | Sí | 4 |
| What is the operating voltage range of the INA219? | 3 V a 5.5 V | `[ina219.pdf p. 25]` | Sí | 1 |
| How many GPIO pins does the RP2040 have? | 36 (30 de usuario + 6 QSPI) | `[rp2040-datasheet.pdf p. 231]` | Sí | 1 |

## Páginas recuperadas, en orden

| Pregunta | 1 | 2 | 3 | 4 | 5 |
|---|:---:|:---:|:---:|:---:|:---:|
| BME280 | p. 33 | p. 39 | p. 38 | **p. 32** | p. 40 |
| INA219 | **p. 25** | p. 10 | p. 9 | p. 12 | p. 10 |
| RP2040 | **p. 231** | p. 234 | p. 499 | p. 595 | p. 331 |

## Observaciones

- **BME280:** el puesto 1 (p. 33) es de la sección I²C y dice que SDO a GND pone el bit en 0, pero no da la dirección. Los puestos 2 y 3 (p. 39 y 38) son del capítulo 7, diagrama de conexión y pines. Un reranker debería subir la p. 32 (semana 4).
- **INA219:** la pregunta es ambigua; además de la alimentación aparece el rango del bus medido, 0 a 26 V.
- **Encabezados repetidos:** el pie de página de Bosch ocupa espacio en cada fragmento (semana 3).
- Tres preguntas no miden calidad; la evaluación formal es la semana 2.
