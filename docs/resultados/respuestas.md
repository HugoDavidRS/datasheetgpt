# Evaluación de las respuestas

Fecha: 2026-12-02 · modelo: `gemini` / `gemini-3.1-flash-lite` · 60 preguntas respondidas.

«Correcta» es una heurística: la respuesta menciona los números (o las palabras clave) de la respuesta esperada.

| Métrica | Valor |
|---|:---:|
| Respuestas correctas (preguntas con respuesta en el PDF) | 85 % (44/52) |
| Correctas y con al menos una cita válida, sin citas inventadas | 85 % (44/52) |
| Dijo «No lo encontré» cuando sí estaba | 12 % |
| Dijo «No lo encontré» cuando no estaba (rechazo correcto) | 100 % (8/8) |
| Respuestas con citas inventadas | 0 % |
| Segundos por respuesta (promedio) | 0.9 |

## Respuestas que fallaron

- `q06` BME280: What is the maximum SPI clock frequency of the BME280? — esperado: 10 MHz — respondió: No lo encontré en el datasheet
- `q13` INA219: What is the ADC conversion time of the INA219 in 12-bit mode? — esperado: 532 µs typical, 586 µs max — respondió: The ADC conversion time for the INA219 in 12-bit mode is 532 μs [ina219.pdf p. 20].
- `q18` RP2040: How much on-chip SRAM does the RP2040 have? — esperado: 264 kB in six banks — respondió: The RP2040 has a total of 264 kB of on-chip SRAM [rp2040-datasheet.pdf p. 123, p. 10, p. 11].
- `q26` ESP32-S3: What is the maximum CPU clock of the ESP32-S3? — esperado: 240 MHz — respondió: No lo encontré en el datasheet
- `q36` SX1276: What is the receive current of the SX1276 in LoRa mode? — esperado: 9.9 mA — respondió: No lo encontré en el datasheet
- `q48` ATmega328P: What is the maximum clock frequency of the ATmega328P at 4.5 to 5.5 V? — esperado: 20 MHz — respondió: No lo encontré en el datasheet
- `q51` ATmega328P: What is the operating voltage range of the ATmega328P? — esperado: 1.8 V to 5.5 V — respondió: No lo encontré en el datasheet
- `q52` ATmega328P: What is the I/O address of the SREG status register in the ATmega328P? — esperado: 0x3F (0x5F) — respondió: No lo encontré en el datasheet
