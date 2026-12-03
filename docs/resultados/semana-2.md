# Resultados de la semana 2: evaluación de la búsqueda

Fecha: 2026-11-28 · 60 preguntas (52 con respuesta en los PDFs, 8 sin respuesta) · sin LLM.

Una pregunta cuenta como acierto si entre los fragmentos recuperados hay uno del archivo y la página correctos. MRR@10 = promedio de 1/puesto del primer acierto (0 si no aparece en el top 10).

## Por modo de búsqueda

| Modo | recall@1 | recall@5 | MRR@10 |
|---|:---:|:---:|:---:|
| hibrida | 35 % | 62 % | 0.46 |
| bm25 | 23 % | 50 % | 0.33 |
| densa | 33 % | 75 % | 0.50 |

## Por componente (hibrida)

| Componente | Preguntas | recall@1 | recall@5 | MRR@10 |
|---|:---:|:---:|:---:|:---:|
| ATmega328P | 7 | 14 % | 14 % | 0.14 |
| BME280 | 8 | 25 % | 62 % | 0.39 |
| ESP32-S3 | 8 | 50 % | 88 % | 0.68 |
| INA219 | 7 | 57 % | 71 % | 0.62 |
| NEO-6M | 7 | 29 % | 86 % | 0.52 |
| RP2040 | 8 | 25 % | 50 % | 0.39 |
| SX1276 | 7 | 43 % | 57 % | 0.48 |

## Fuera del top 5 (hibrida)

- `q03` BME280: What is the chip ID value of the BME280? (esperado p. 27; puesto > 10)
- `q06` BME280: What is the maximum SPI clock frequency of the BME280? (esperado p. 2; puesto > 10)
- `q07` BME280: What is the pressure operating range of the BME280? (esperado p. 2; puesto 10)
- `q13` INA219: What is the ADC conversion time of the INA219 in 12-bit mode? (esperado p. 5; puesto 6)
- `q14` INA219: What is the maximum SCL frequency of the INA219 in high-speed mode? (esperado p. 6; puesto > 10)
- `q17` RP2040: What CPU cores does the RP2040 use and at what clock? (esperado p. 10; puesto > 10)
- `q18` RP2040: How much on-chip SRAM does the RP2040 have? (esperado p. 10; puesto 6)
- `q19` RP2040: What is the maximum off-chip flash supported by the RP2040? (esperado p. 10; puesto 8)
- `q20` RP2040: How many PIO state machines does the RP2040 have? (esperado p. 10; puesto 7)
- `q24` ESP32-S3: What CPU does the ESP32-S3 use? (esperado p. 1; puesto 10)
- `q34` SX1276: What is the maximum RF output power of the SX1276? (esperado p. 1; puesto > 10)
- `q36` SX1276: What is the receive current of the SX1276 in LoRa mode? (esperado p. 1; puesto 7)
- `q37` SX1276: What is the operating supply voltage range of the SX1276? (esperado p. 13; puesto > 10)
- `q43` NEO-6M: What is the default UART baud rate of the NEO-6M? (esperado p. 11; puesto > 10)
- `q46` ATmega328P: How much flash memory does the ATmega328P have? (esperado p. 1; puesto > 10)
- `q47` ATmega328P: How much SRAM does the ATmega328P have? (esperado p. 1; puesto > 10)
- `q48` ATmega328P: What is the maximum clock frequency of the ATmega328P at 4.5 to 5.5 V? (esperado p. 2; puesto > 10)
- `q49` ATmega328P: How many programmable I/O lines does the ATmega328P have? (esperado p. 2; puesto > 10)
- `q51` ATmega328P: What is the operating voltage range of the ATmega328P? (esperado p. 2; puesto > 10)
- `q52` ATmega328P: What is the I/O address of the SREG status register in the ATmega328P? (esperado p. 623; puesto > 10)

Las preguntas sin respuesta en los PDFs no cuentan para estas métricas: la búsqueda siempre devuelve algo. Se usarán en la semana 5 para comprobar que el modelo responde "No lo encontré en el datasheet".
