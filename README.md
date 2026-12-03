<div align="center">

# DatasheetGPT

**Pregúntale a las hojas de datos de tus componentes electrónicos y recibe la respuesta con archivo y página,
sin recorrer PDFs de 600 páginas. Corre gratis en CPU, sin PyTorch y sin base de datos vectorial.**

[![pruebas](https://github.com/HugoDavidRS/datasheetgpt/actions/workflows/tests.yml/badge.svg)](https://github.com/HugoDavidRS/datasheetgpt/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![Embeddings](https://img.shields.io/badge/embeddings-locales%20(ONNX)-30D158)](#cómo-funciona)
[![Versión](https://img.shields.io/badge/versi%C3%B3n-1.0.0-FF9F0A)](CHANGELOG.md)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue)](LICENSE)

[Instalar](#instalación) · [Demo](#demo) · [Interfaz web](#interfaz-web) · [Cómo funciona](#cómo-funciona) · [Resultados](#resultados) · [Roadmap](#roadmap) · [English](#english)

<img src="docs/images/demo.gif" width="100%" alt="Demo: pregunta con cita que abre la página del PDF, registro del BME280 decodificado y agente que decodifica el registro del INA219" />

<sub>Demo grabada en local con Gemini (nivel gratuito). Video completo: <a href="docs/demo.webm">docs/demo.webm</a>.</sub>

</div>

```
descarga → extrae por página → indexa → busca → responde con cita
```

> Un dato de un datasheet solo sirve si puedes ir a la página y comprobarlo.

---

## Contenido

- [El problema](#el-problema)
- [Demo](#demo)
- [En números](#en-números)
- [Instalación](#instalación)
- [Interfaz web](#interfaz-web)
- [Herramientas sin modelo](#herramientas-sin-modelo)
- [Modos de respuesta](#modos-de-respuesta)
- [Cómo funciona](#cómo-funciona)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Resultados](#resultados)
- [Pruebas](#pruebas)
- [Qué aprendí](#qué-aprendí)
- [Limitaciones](#limitaciones)
- [Solución de problemas](#solución-de-problemas)
- [Roadmap](#roadmap)
- [English](#english)
- [Licencia](#licencia)

---

## El problema

La dirección I²C de un sensor o el rango de alimentación de un chip están en algún lugar de un PDF largo. Un chatbot general puede contestar de memoria e inventar el valor. DatasheetGPT busca primero en los documentos del fabricante y siempre muestra de qué archivo y página salió cada fragmento.

---

## Demo

**Interfaz web**: cada cita abre su página del PDF al lado (`datasheetgpt web`)

<img src="docs/images/web-preguntar.png" width="100%" alt="Interfaz web: pregunta sobre el BME280 y la página 33 del datasheet abierta al lado" />

**Terminal**

<img src="docs/images/ask-rp2040.png" width="100%" alt="Pregunta sobre los GPIO del RP2040 con su cita" />

**Descarga** (avisa qué PDFs hay que bajar a mano)

<img src="docs/images/download.png" width="100%" alt="Salida de datasheetgpt download" />

**Índice con los 7 datasheets** (fragmentos por componente)

<img src="docs/images/indice.png" width="100%" alt="Fragmentos por componente" />

Las imágenes muestran la salida real de cada comando, presentada con el estilo de Windows Terminal.

---

## En números

| Elemento | Cantidad |
|---|---|
| Componentes en `data/sources.json` | 10 |
| Datasheets indexados en esta versión | 7 |
| Páginas con texto | 1,608 |
| Fragmentos | 4,903 |
| Tiempo de indexado en CPU (laptop) | 7.6 min completo (14 min la primera vez, con la descarga del modelo) |
| Reindexar sin cambios / agregando un PDF | 1 s / 17 s (INA219, 129 fragmentos) |
| Pruebas automáticas | 85, sin red |
| Búsqueda (reranker + filtro) | recall@1 54 %, recall@5 73 %, MRR@10 0.62 |
| Respuestas correctas con Gemini | 85 % (44/52) con cita válida, 0 citas inventadas, 8/8 rechazos correctos |
| Preguntas de evaluación | 60 (52 con respuesta + 8 sin respuesta) |
| Costo | $0 con `LLM_PROVIDER=none` u `ollama` |

Componentes: ESP32-S3, RP2040, BME280, NEO-6M, SX1276, INA219 y ATmega328P. Con descarga manual: STM32F103, MPU-6050 y DS18B20.

---

## Instalación

```powershell
git clone https://github.com/HugoDavidRS/datasheetgpt.git
cd datasheetgpt
python -m venv .venv
.venv\Scripts\activate            # macOS / Linux: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env            # macOS / Linux: cp .env.example .env

datasheetgpt download             # baja los PDFs a data/pdfs/
datasheetgpt ingest               # extrae, trocea e indexa en data/index/
datasheetgpt ask "What is the operating voltage range of the INA219?"
datasheetgpt web                  # interfaz en http://127.0.0.1:8000
```

Los datasheets y el modelo de embeddings están en inglés, así que las preguntas funcionan mejor en inglés.

Si Windows bloquea `datasheetgpt.exe` ("Una directiva de Control de aplicaciones bloqueó este archivo", pasa con el Control inteligente de aplicaciones porque pip genera ese ejecutable sin firma), usa el mismo comando a través de Python: `python -m datasheetgpt ingest`, `python -m datasheetgpt ask "..."`, etc.

### Los 3 PDFs que se bajan a mano

Estos sitios bloquean las descargas automáticas. Abre el enlace en el navegador, guarda el archivo en `data/pdfs/` con ese nombre y vuelve a correr `datasheetgpt ingest`.

| Componente | Enlace oficial | Guardar como |
|---|---|---|
| STM32F103 | [st.com](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf) | `stm32f103c8.pdf` |
| MPU-6050 | [product.tdk.com](https://product.tdk.com/system/files/dam/doc/product/sensor/mortion-inertial/imu/data_sheet/mpu-6000-datasheet1.pdf) | `mpu-6000-datasheet1.pdf` |
| DS18B20 | [analog.com](https://www.analog.com/media/en/technical-documentation/data-sheets/DS18B20.pdf) | `DS18B20.pdf` |

---

## Interfaz web

```powershell
datasheetgpt web                  # o: python -m datasheetgpt web --port 8000
```

Abre `http://127.0.0.1:8000`. Solo escucha en tu computadora (127.0.0.1) y funciona sin modelo: con `LLM_PROVIDER=none`, o con Gemini sin clave, muestra los fragmentos citados y un aviso.

- **Preguntar**: los fragmentos llegan primero y, si hay modelo, la respuesta se escribe conforme llega (streaming NDJSON). Al final se marcan las citas verificadas y las inventadas.
- **Visor de la página citada**: cada `[archivo p. N]` abre esa página al lado, renderizada con PyMuPDF, con botones para ir a la página anterior o siguiente y un enlace al PDF completo.
- **Comparar, Registros y Calculadora**: las [herramientas sin modelo](#herramientas-sin-modelo).
- API documentada en `http://127.0.0.1:8000/api/docs`.

### Guía rápida

1. **Preguntar**: escribe la pregunta en inglés y nombra el componente («What is the I2C address of the BME280?»): así solo se busca en su datasheet. La primera consulta tarda ~10 s mientras se cargan los modelos; después, ~2 s.
2. **Verificar**: haz clic en una cita como `[bst-bme280-ds002.pdf p. 33]`. La página se abre a la derecha (debajo en el teléfono); con `‹` y `›` ves las páginas vecinas, y «Abrir el PDF» abre el documento completo. Ctrl + clic abre la cita en otra pestaña.
3. **Más rápido o más preciso**: desmarca «Reranker»: la búsqueda pasa de ~1.6 s a ~0.03 s, a cambio de menos precisión (ver [resultados](#reranking-y-filtro-por-componente-semana-4)). «Fragmentos» elige cuántos se muestran.
4. **Comparar**: escribe una característica («supply voltage range») y marca de 2 a 5 componentes.
5. **Registros**: elige el registro, pega el valor leído (`0x399F`, `0b00100111` o decimal) y cada campo sale con su significado y la página de su tabla.
6. **Calculadora**: Ohm, divisor de voltaje o resistencia para LED; acepta `4.7k`, `20m`, `10u`.
7. **Compartir una pregunta**: la dirección cambia a `?q=...`; al abrirla se repite la búsqueda.

<img src="docs/images/web-comparar.png" width="100%" alt="Comparar el voltaje de alimentación del BME280, NEO-6M e INA219" />

<img src="docs/images/web-registros.png" width="100%" alt="Registro de configuración del INA219 decodificado campo por campo, con la tabla del datasheet al lado" />

<img src="docs/images/web-calculadora.png" width="100%" alt="Calculadora de resistencia para LED" />

<img src="docs/images/web-movil.png" width="40%" alt="La interfaz en un teléfono" />

### Protecciones de la interfaz web

| Protección | Cómo funciona |
|---|---|
| Límite de consultas | 20 por minuto y por IP en `/api/ask` y `/api/comparar` (las que usan modelos); responde 429 con `Retry-After`. Se cambia con `WEB_LIMITE_POR_MINUTO` en `.env` |
| Caché | Las últimas 256 búsquedas y 128 respuestas del modelo quedan en memoria: repetir una pregunta tarda ~1 ms y no gasta cuota |
| Inyección de instrucciones | Los fragmentos y la pregunta van entre etiquetas `<excerpts>` y `<question>` que no se pueden cerrar desde el texto, y el prompt dice que su contenido son datos. Si la pregunta trae frases como «ignore previous instructions» u «olvida las instrucciones», no se llama al modelo y solo se muestran los fragmentos (también en `ask`) |
| Registro de latencia | Cada consulta agrega una línea a `data/logs/latencia.jsonl` (tiempo de búsqueda, del modelo y total, y si vino de la caché; no guarda la pregunta). `datasheetgpt latencia` muestra la mediana y el p95 |

La detección de inyección es una lista de frases, no una garantía: lo que realmente limita el daño es que el modelo solo recibe fragmentos de datasheets y no tiene herramientas ni acceso a nada más.

<img src="docs/images/semana7-inyeccion.png" width="100%" alt="Pregunta con inyección de instrucciones: solo se muestran los fragmentos" />

<img src="docs/images/semana7-limite.png" width="100%" alt="Aviso del límite de consultas" />

<img src="docs/images/semana7-latencia.png" width="100%" alt="Salida de datasheetgpt latencia" />

---

## Agente con herramientas

Con `ask --agente` (o la casilla «Agente con herramientas» en la web), el modelo decide qué herramienta usar y redacta la respuesta solo con lo que devuelven: `buscar_datasheet`, `comparar`, `decodificar_registro` y `calcular`. Los valores salen de las herramientas, no de la memoria del modelo ni de su aritmética. Las páginas de las tablas de registros cuentan como fuentes al verificar las citas. Como mucho hace 5 llamadas por pregunta.

```powershell
python -m datasheetgpt ask --agente "I read 0x27 from the BME280 ctrl_meas register (0xF4). What oversampling and mode is that, and what is the I2C address when SDO is connected to GND?"
```

<img src="docs/images/semana5-agente-registro.png" width="100%" alt="El agente decodifica el registro 0xF4 del BME280 y busca la dirección I2C, con citas verificadas" />

<img src="docs/images/semana5-agente-led.png" width="100%" alt="El agente usa la calculadora para la resistencia de un LED" />

<img src="docs/images/web-agente.png" width="100%" alt="El agente en la web: herramientas usadas, respuesta con citas y la tabla del INA219 al lado" />

En la web, repetir una pregunta sale de la caché: con Gemini, 3.9 s la primera vez y 7 ms la segunda.

<img src="docs/images/semana5-latencia.png" width="100%" alt="Salida de datasheetgpt latencia con respuestas del modelo y de la caché" />

---

## Herramientas sin modelo

Cálculos y consultas que no deben depender de un LLM: el resultado es exacto o sale de una tabla citada.

| Comando | Qué hace |
|---|---|
| `datasheetgpt comparar "supply voltage range" BME280 INA219 NEO-6M` | La misma pregunta en el datasheet de cada componente, con el mejor fragmento y su cita |
| `datasheetgpt registro INA219 0x00 0x399F` | Separa un valor de registro en sus campos, con la página de la tabla de cada uno. Por ahora: BME280 `0xF2`, `0xF4`, `0xF5` e INA219 `0x00` ([`data/registros.json`](data/registros.json)) |
| `datasheetgpt calc ohm v=5 r=220` | Ley de Ohm: con dos de V, I y R calcula el tercero y la potencia |
| `datasheetgpt calc divisor vin=12 r1=10k r2=4.7k` | Divisor de voltaje: Vout, corriente y potencia en cada resistencia |
| `datasheetgpt calc led vs=5 vf=2 i=20m` | Resistencia para un LED y el valor comercial E12 igual o mayor |

Los valores aceptan sufijos como en un esquemático: `4.7k`, `20m` (mili), `10u`, `1M`.

<img src="docs/images/semana6-registro.png" width="100%" alt="Salida de datasheetgpt registro INA219 0x00 0x399F" />

<img src="docs/images/semana6-calc.png" width="100%" alt="Salida de datasheetgpt calc led" />

---

## Modos de respuesta

Se eligen con `LLM_PROVIDER` en `.env`. Todos usan el cliente `openai` con distinto `base_url`.

| Valor | Qué hace | Necesita | Estado |
|---|---|---|---|
| `none` | Muestra los 5 fragmentos más relevantes con su cita | Nada | Probado |
| `ollama` | Redacta la respuesta con un modelo local (`qwen2.5:3b`) | [Ollama](https://ollama.com) y `ollama pull qwen2.5:3b` | Sin probar con un modelo real |
| `gemini` | Redacta la respuesta con Gemini | `GEMINI_API_KEY` de [AI Studio](https://aistudio.google.com); revisa los [límites y precios vigentes](https://ai.google.dev/gemini-api/docs/pricing) | Probado con `gemini-3.1-flash-lite` y `gemini-3-flash-preview` (nivel gratuito) |

---

## Cómo funciona

**Indexado** (`datasheetgpt ingest`, incremental desde la semana 7)

```mermaid
flowchart LR
    A[sources.json] -->|download| B[PDFs en data/pdfs]
    B --> H{¿SHA-256 igual al<br/>de manifest.json?}
    H -->|sí| R[Reutiliza fragmentos<br/>y embeddings]
    H -->|no o nuevo| C[PyMuPDF por página<br/>fragmentos de ~800 caracteres]
    C --> D[Embeddings<br/>bge-small-en-v1.5 ONNX]
    R --> I[(data/index<br/>chunks · embeddings · BM25 · manifest)]
    D --> I
    C --> I
```

Sin cambios en los PDFs, `ingest` tarda 1 s; al volver a agregar el INA219, solo procesa ese archivo (17 s):

<img src="docs/images/semana7-ingest-un-pdf.png" width="100%" alt="ingest procesa solo el INA219 y reutiliza los otros 6 datasheets" />

**Consulta** (CLI o web)

```mermaid
flowchart LR
    U[Pregunta] --> L{Límite por IP<br/>solo web}
    L --> CA{¿En caché?}
    CA -->|sí| HITS
    CA -->|no| K[Filtro por componente]
    K --> D[Embeddings] & E[BM25]
    D -->|top 50| F[Reciprocal Rank Fusion]
    E -->|top 50| F
    F -->|top 20| RR[Reranker<br/>MiniLM-L-12 ONNX]
    RR -->|top 5| HITS[Fragmentos con cita]
    HITS --> J{¿Inyección o<br/>sin modelo?}
    J -->|sí| N[Solo fragmentos + aviso]
    J -->|no| G[Ollama / Gemini<br/>datos entre etiquetas]
    G -->|streaming| V[Respuesta + citas verificadas]
    HITS --> P[Visor: página citada<br/>como imagen]
    T[Comparar · Registros · Calculadora] -.->|sin modelo| P
```

- **Indexado incremental**: `manifest.json` guarda el SHA-256 de cada PDF; `ingest` solo extrae y embebe los nuevos o cambiados, y quita los que salieron de `sources.json`. Si cambian `--size`, `--overlap` o `--quitar-encabezados`, o con `--completo`, rehace todo.
- **Página intacta**: ningún fragmento cruza de una página a otra, así la cita siempre es exacta.
- **Búsqueda híbrida**: BM25 encuentra tokens como `0x76` o `SDO`; los embeddings encuentran la misma idea con otras palabras.
- **RRF**: combina los dos rankings por puesto, sin calibrar puntajes de escalas distintas.
- **Filtro por componente**: si la pregunta nombra un componente («BME280», «NEO-6»), solo se busca en su datasheet.
- **Reranker**: un cross-encoder lee cada par pregunta-fragmento de los 20 mejores candidatos y los reordena. Es lo que más mejoró la búsqueda (semana 4). Con `ask --sin-rerank` se omite: es más rápido pero menos preciso.
- **Prompt acotado**: se le pide al modelo responder solo con los fragmentos y decir "No lo encontré en el datasheet" si falta la respuesta.
- **Citas verificadas**: cada `[archivo p. N]` de la respuesta se compara con los fragmentos recuperados; si el modelo inventa una página, `ask` lo avisa. `eval-respuestas` mide aciertos, rechazos correctos y citas inventadas (necesita Ollama o Gemini).

| Parte | Tecnología |
|---|---|
| Extracción | PyMuPDF |
| Embeddings | fastembed, `BAAI/bge-small-en-v1.5` |
| Palabras clave | rank-bm25 |
| Reranking | fastembed, `Xenova/ms-marco-MiniLM-L-12-v2` |
| Vectores | NumPy |
| LLM | cliente `openai` (Ollama o Gemini) |
| Pruebas | pytest y GitHub Actions |

---

## Estructura del proyecto

```
datasheetgpt/
├── data/sources.json          componentes y URL oficiales
├── data/registros.json        campos de registros con su página
├── docs/                      primeras pruebas e imágenes
├── src/datasheetgpt/
│   ├── ingest.py              PDF → fragmentos con página
│   ├── index.py               embeddings + BM25, indexado incremental
│   ├── search.py              búsqueda híbrida con RRF
│   ├── answer.py              prompt y citas
│   ├── llm.py                 none / ollama / gemini
│   ├── tools.py               calculadora, registros y comparador
│   ├── web.py                 API FastAPI e interfaz
│   ├── static/index.html      la página
│   └── cli.py                 download, ingest, ask, web, calc, registro, comparar
└── tests/
```

---

## Resultados

### Métricas por semana

Búsqueda medida con las mismas 60 preguntas de [`eval/preguntas.jsonl`](eval/preguntas.jsonl) (52 con respuesta). Los tiempos son en CPU de una laptop.

| Semana | Cambio | recall@1 | recall@5 | MRR@10 | Tiempo |
|:---:|---|:---:|:---:|:---:|---|
| 1 | Búsqueda híbrida (3 preguntas a mano) | — | 3/3 | — | indexado completo: 14 min |
| 2 | Línea base con 60 preguntas | 35 % | 62 % | 0.46 | 0.03 s por búsqueda |
| 3 | Variantes de troceo (ninguna mejora) | 23–29 % | 56–63 % | — | — |
| 4 | Filtro por componente + reranker | **54 %** | **73 %** | **0.62** | 1.6 s por búsqueda |
| 5 | Verificación de citas y respuestas con Gemini | sin cambio | sin cambio | sin cambio | 85 % de respuestas correctas y citadas; 0.9 s por respuesta |
| 6 | Interfaz web y herramientas | sin cambio | sin cambio | sin cambio | — |
| 7 | Caché, límite, inyección e indexado incremental | sin cambio | sin cambio | sin cambio | pregunta repetida: 1 ms (antes ~1.9 s); `ingest` sin cambios: 1 s; con un PDF nuevo: 17 s (antes 7.6 min) |

### Línea base (semana 2)

`datasheetgpt eval` corre las 60 preguntas de [`eval/preguntas.jsonl`](eval/preguntas.jsonl) (52 con respuesta en los 7 PDFs indexados y 8 sin respuesta) y mide si el fragmento del archivo y la página correctos sale entre los primeros. Cada página esperada se comprobó contra el PDF.

| Modo de búsqueda | recall@1 | recall@5 | MRR@10 |
|---|:---:|:---:|:---:|
| Híbrida (BM25 + embeddings, la actual) | 35 % | 62 % | 0.46 |
| Solo BM25 | 23 % | 50 % | 0.33 |
| Solo embeddings | 33 % | 75 % | 0.50 |

<img src="docs/images/eval.png" width="100%" alt="Salida de datasheetgpt eval" />

Lo que dice la línea base:
- **La fusión híbrida hoy resta**: solo embeddings acierta más en el top 5. Hipótesis por comprobar: BM25 favorece páginas de tablas con muchos números y siglas repetidas.
- **ATmega328P es el punto débil** (14 % en el top 5). Hipótesis: sus datos clave están en la lista de características de la portada, compartida con ATmega48/88/168, y compite con 650 páginas.
- Es un límite inferior: si otra página dice lo mismo con otras palabras, no cuenta como acierto.

Detalle por componente y lista de fallos en [docs/resultados/semana-2.md](docs/resultados/semana-2.md).

### Calidad de las respuestas (semana 5)

`datasheetgpt eval-respuestas` responde las 60 preguntas con el modelo y califica cada respuesta. Resultado con `gemini-3.1-flash-lite` (nivel gratuito, 2026-12-02; detalle en [docs/resultados/respuestas.md](docs/resultados/respuestas.md)):

| Métrica | Valor |
|---|:---:|
| Respuestas correctas (52 preguntas con respuesta en el PDF) | **85 %** (44/52) |
| Correctas y con al menos una cita válida, sin citas inventadas | **85 %** (44/52) |
| Rechazo correcto en las 8 preguntas sin respuesta | **100 %** (8/8) |
| Respuestas con citas inventadas | **0 %** |
| «No lo encontré» cuando sí estaba | 12 % (6/52) |
| Segundos por respuesta | 0.9 |

Lo que dicen los números:
- **El modelo no inventa**: ninguna cita apunta a una página que no recibió, y en las 8 preguntas sin respuesta dijo «No lo encontré».
- **Los 6 «No lo encontré» son fallos de la búsqueda, no del modelo**: en los 6 la página correcta no estaba entre los 5 fragmentos (3 de ellos del ATmega328P). Mejorar la búsqueda es lo que más subiría este número.
- **Los otros 2 fallos son respuestas incompletas**: 532 µs sin el máximo de 586 µs, y 264 kB sin «en seis bancos».
- Al revisar la primera corrida se corrigieron dos cosas de la medición, no del modelo: las citas agrupadas como `[archivo p. 2, p. 10]` ahora cuentan, y la heurística acepta `399Fh` = `0x399F`, «eight» = 8 y la mu griega `μs`. Por eso «correctas y citadas» subió de 60 % a 85 % sin volver a llamar al modelo: `eval-respuestas` guarda las respuestas en `respuestas.jsonl` y las vuelve a calificar.
- Con `gemini-3-flash-preview` solo alcanzó la cuota diaria gratuita para 20 preguntas: 18/20 correctas y 0 citas inventadas.

<img src="docs/images/web-respuesta.png" width="100%" alt="Respuesta de Gemini con la cita verificada y la página 32 del BME280 abierta" />

### Reranking y filtro por componente (semana 4)

| Configuración | recall@1 | recall@5 | MRR@10 | s/pregunta |
|---|:---:|:---:|:---:|:---:|
| Línea base: híbrida | 35 % | 62 % | 0.46 | 0.03 |
| Híbrida + filtro | 33 % | 63 % | 0.45 | 0.03 |
| **Híbrida + filtro + reranker (por defecto)** | **54 %** | **73 %** | **0.62** | 1.57 |
| Solo embeddings + filtro + reranker | 50 % | 77 % | 0.61 | 1.96 |

El reranker sube la respuesta correcta al primer lugar en 54 % de las preguntas (antes 35 %), a cambio de ~1.6 s por pregunta en CPU. ATmega328P sigue siendo el punto débil (14 %). Detalle y comparación de modelos en [docs/resultados/semana-4.md](docs/resultados/semana-4.md).

<img src="docs/images/semana4-eval.png" width="100%" alt="Salida de datasheetgpt eval en la semana 4" />

### Troceo (semana 3)

Se probaron 5 variantes del troceo contra la línea base: quitar encabezados y pies repetidos, cortar en espacios, poner el componente delante del texto y fragmentos de 500 y 1200 caracteres. **Ninguna mejoró la búsqueda**: recall@5 híbrido quedó entre 56 % y 63 % y recall@1 bajó. Solo embeddings se mantuvo en 73–75 % en todas, así que el cuello de botella es la fusión con BM25, no el troceo. Quitar encabezados quedó como opción: `ingest --quitar-encabezados`. Detalle en [docs/resultados/semana-3.md](docs/resultados/semana-3.md).

### Primeras pruebas (semana 1)

Tres preguntas revisadas a mano: el fragmento correcto salió en el top 5 en las tres (puestos 4, 1 y 1). Detalle en [docs/primeras-pruebas.md](docs/primeras-pruebas.md).

---

## Qué aprendí

- **Medir antes de cambiar.** Sin las 60 preguntas de evaluación habría dejado la búsqueda híbrida «porque suena mejor»; la medición mostró que solo embeddings rendía más (semana 2) y que ninguna variante de troceo ayudaba (semana 3). El reranker fue el cambio que más movió los números: recall@1 de 35 % a 54 %.
- **La métrica también tiene bugs.** La primera calificación de respuestas daba 60 % de «correctas y citadas»; el modelo no fallaba, el verificador no entendía citas agrupadas como `[a.pdf p. 2, p. 10]`. Guardar las respuestas crudas permitió corregirlo y recalificar sin gastar cuota.
- **Un fallo de búsqueda se ve como «No lo encontré».** Los 6 rechazos en preguntas que sí tenían respuesta fueron porque la página correcta no llegó al top 5. Con el prompt acotado el modelo prefiere decir que no sabe antes que inventar: 0 citas inventadas.
- **Lo determinista, fuera del modelo.** Decodificar un registro o calcular una resistencia no debe depender de un LLM; el agente solo elige la herramienta y las tablas citan su página.
- **Diseñar para la cuota gratuita.** Caché, pausas, reintentos, evaluación reanudable y un modo sin modelo hicieron que el proyecto funcione con $0 y que un 429 o un 503 no tire una corrida de una hora.
- **Indexar es lo caro, así que solo una vez.** El indexado incremental bajó una reindexación de 7.6 min a 1 s cuando nada cambió.

---

## Limitaciones

- **ATmega328P es el punto débil**: recall@5 de 14 % y 3 de los 6 «No lo encontré». Sus datos están en una portada compartida con ATmega48/88/168 y en 650 páginas de tablas.
- **Faltan 3 datasheets** (STM32F103, MPU-6050 y DS18B20): sus sitios bloquean descargas automáticas y hay que bajarlos a mano ([#13](https://github.com/HugoDavidRS/datasheetgpt/issues/13)).
- **Sin OCR**: un PDF escaneado no aporta texto. Hoy ninguno lo es; el plan está en [#11](https://github.com/HugoDavidRS/datasheetgpt/issues/11).
- **Cuota gratuita de Gemini**: algunos modelos responden 503 cuando están saturados y otros se agotan a unas 20 llamadas al día; la evaluación completa se hizo con `gemini-3.1-flash-lite`.
- **«Correcta» es una heurística** (números o palabras clave de la respuesta esperada); una respuesta bien explicada sin el número exacto cuenta como fallo, y al revés.
- **Ollama no se probó** con un modelo real.
- **Las tablas se leen como texto**: una tabla partida entre páginas o con celdas combinadas puede perder su estructura ([#15](https://github.com/HugoDavidRS/datasheetgpt/issues/15)).
- **Solo local**: no hay demo pública; la interfaz escucha en 127.0.0.1.

---

## Pruebas

```bash
pytest -v
```

Cubren el troceo por página, la descarga con respuestas que no son PDF, RRF, la búsqueda híbrida, el formato de las citas, la configuración de proveedores, el formato del conjunto de evaluación, las herramientas (incluida una revisión de que cada tabla de registros cubre todas las combinaciones de bits) la API web con un modelo falso y el indexado incremental con PDFs generados en la prueba. No usan red ni cargan modelos.

<img src="docs/images/semana8-pytest.png" width="100%" alt="Salida de pytest" />

---

## Solución de problemas

| Problema | Qué hacer |
|---|---|
| `FALLÓ` al descargar | Baja ese PDF [a mano](#los-3-pdfs-que-se-bajan-a-mano) |
| `No hay índice` | Corre `datasheetgpt ingest` |
| `ingest` tarda mucho | La primera vez (o con `--completo`) procesa todo; después solo los PDFs nuevos o cambiados |
| `Falta FastAPI` al correr `web` | `pip install -e ".[web]"` |
| La primera pregunta en la web tarda ~10 s | Carga los modelos de embeddings y reranking una vez; las siguientes son más rápidas |
| Windows bloquea `datasheetgpt.exe` | Usa `python -m datasheetgpt ...` ([detalle](#instalación)) |
| `LLM_PROVIDER=gemini requiere GEMINI_API_KEY` | Agrega la clave en `.env` o usa `none` |
| El modelo de Gemini ya no existe o responde 503 (saturado) | Cambia `GEMINI_MODEL` en `.env`, por ejemplo a `gemini-3.1-flash-lite` |
| `eval-respuestas` se detiene con `RateLimitError` | Se acabó la cuota diaria: vuelve a correrlo otro día y solo pedirá las preguntas que faltan |

---

## Roadmap

| Semana | Tema | Estado |
|:---:|---|:---:|
| 1 | RAG con citas: ingesta, búsqueda híbrida, CLI y CI | ✅ |
| 2 | Conjunto de evaluación: 60 preguntas, recall@1, recall@5 y MRR | ✅ |
| 3 | Troceo: encabezados repetidos y tamaño de fragmento (sin mejora; ver resultados) | ✅ |
| 4 | Reranking y filtro por componente: recall@1 35 % → 54 % | ✅ |
| 5 | Calidad de respuesta con Gemini: 85 % correctas y citadas, 0 citas inventadas; agente con herramientas | ✅ |
| 6 | Interfaz web con streaming, visor de la página citada y herramientas sin modelo | ✅ |
| 7 | Robustez de la web e indexado incremental ✅; OCR ([plan](https://github.com/HugoDavidRS/datasheetgpt/issues/11)) y 3 PDFs manuales ⬜ | 🟡 |
| 8 | Demo en video, README final y v1.0.0 (sin demo pública) | ✅ |

Cada semana tiene su [issue](https://github.com/HugoDavidRS/datasheetgpt/issues). Historial de versiones en [CHANGELOG.md](CHANGELOG.md).

---

## English

DatasheetGPT is a small Retrieval-Augmented Generation pipeline for electronic component datasheets. It extracts PDFs page by page, indexes them with local ONNX embeddings plus BM25, fuses both rankings with Reciprocal Rank Fusion, and returns excerpts or answers cited as `[file p. N]`. No PyTorch, no vector database and no paid API required: the default `LLM_PROVIDER=none` mode prints the top cited excerpts. With Gemini (free tier, `gemini-3.1-flash-lite`) 85 % of the 52 answerable evaluation questions are answered correctly with a valid citation, with zero invented citations and 8/8 correct refusals; every "not found" was a retrieval miss. An optional agent (`ask --agente`) lets the model call the deterministic tools. Ollama is wired in but untested. `datasheetgpt web` serves a local FastAPI page that streams the answer and opens every citation on its PDF page; deterministic tools (component comparison, register decoder for BME280/INA219, Ohm/divider/LED calculator) work without any model.

```bash
pip install -e ".[dev]"
datasheetgpt download && datasheetgpt ingest
datasheetgpt ask "How many GPIO pins does the RP2040 have?"
```

---

## Licencia

Código bajo licencia [MIT](LICENSE). Los datasheets pertenecen a sus fabricantes: este repositorio **no los redistribuye**, solo enlaza a sus sitios oficiales. Proyecto independiente, sin relación con los fabricantes.
