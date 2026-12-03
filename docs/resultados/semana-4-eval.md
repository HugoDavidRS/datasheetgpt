# Evaluación de la búsqueda

Fecha: 2026-12-02 · 60 preguntas (52 con respuesta en los PDFs, 8 sin respuesta) · sin LLM.

Una pregunta cuenta como acierto si entre los fragmentos recuperados hay uno del archivo y la página correctos. MRR@10 = promedio de 1/puesto del primer acierto (0 si no aparece en el top 10).

## Por configuración

| Configuración | recall@1 | recall@5 | MRR@10 | s/pregunta |
|---|:---:|:---:|:---:|:---:|
| hibrida+filtro+rerank | 54 % | 73 % | 0.62 | 1.57 |
| hibrida | 35 % | 62 % | 0.46 | 0.03 |
| bm25 | 23 % | 50 % | 0.33 | 0.02 |
| densa | 33 % | 75 % | 0.50 | 0.01 |
| hibrida+filtro | 33 % | 63 % | 0.45 | 0.03 |
| densa+filtro | 37 % | 77 % | 0.52 | 0.01 |
| densa+filtro+rerank | 50 % | 77 % | 0.61 | 1.96 |

## Por componente (hibrida+filtro+rerank)

| Componente | Preguntas | recall@1 | recall@5 | MRR@10 |
|---|:---:|:---:|:---:|:---:|
| ATmega328P | 7 | 14 % | 14 % | 0.17 |
| BME280 | 8 | 38 % | 88 % | 0.54 |
| ESP32-S3 | 8 | 75 % | 88 % | 0.79 |
| INA219 | 7 | 57 % | 86 % | 0.64 |
| NEO-6M | 7 | 71 % | 100 % | 0.86 |
| RP2040 | 8 | 62 % | 75 % | 0.70 |
| SX1276 | 7 | 57 % | 57 % | 0.60 |

## Fuera del top 5 (hibrida+filtro+rerank)

- `q06` BME280: What is the maximum SPI clock frequency of the BME280? (esperado p. 2; puesto > 10)
- `q10` INA219: What bus voltage range can the INA219 sense? (esperado p. 1; puesto > 10)
- `q17` RP2040: What CPU cores does the RP2040 use and at what clock? (esperado p. 10; puesto > 10)
- `q20` RP2040: How many PIO state machines does the RP2040 have? (esperado p. 10; puesto 8)
- `q26` ESP32-S3: What is the maximum CPU clock of the ESP32-S3? (esperado p. 3, 36, 38; puesto 7)
- `q34` SX1276: What is the maximum RF output power of the SX1276? (esperado p. 1; puesto > 10)
- `q36` SX1276: What is the receive current of the SX1276 in LoRa mode? (esperado p. 1; puesto 6)
- `q37` SX1276: What is the operating supply voltage range of the SX1276? (esperado p. 13; puesto > 10)
- `q46` ATmega328P: How much flash memory does the ATmega328P have? (esperado p. 1; puesto > 10)
- `q47` ATmega328P: How much SRAM does the ATmega328P have? (esperado p. 1; puesto > 10)
- `q48` ATmega328P: What is the maximum clock frequency of the ATmega328P at 4.5 to 5.5 V? (esperado p. 2; puesto > 10)
- `q49` ATmega328P: How many programmable I/O lines does the ATmega328P have? (esperado p. 2; puesto 6)
- `q51` ATmega328P: What is the operating voltage range of the ATmega328P? (esperado p. 2; puesto > 10)
- `q52` ATmega328P: What is the I/O address of the SREG status register in the ATmega328P? (esperado p. 623; puesto > 10)

Las preguntas sin respuesta en los PDFs no cuentan para estas métricas: la búsqueda siempre devuelve algo. Se usarán en la semana 5 para comprobar que el modelo responde "No lo encontré en el datasheet".
