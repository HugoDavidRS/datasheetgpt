"""Interfaz web local: FastAPI con una página para preguntar, usar las herramientas y abrir cada cita en su página del PDF."""
import json
import os
import time
from collections import OrderedDict, defaultdict, deque
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from . import INDEX_DIR, LATENCY_LOG, PDF_DIR, SOURCES

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="DatasheetGPT", docs_url="/api/docs", redoc_url=None)
# Solo responde a peticiones dirigidas a esta computadora: evita que una página maliciosa use la API local
# (y la cuota del modelo) con un ataque de DNS rebinding.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

MAX_BODY_BYTES = 16 * 1024
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'")
SECURITY_HEADERS = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                    "Referrer-Policy": "no-referrer", "Cross-Origin-Opener-Policy": "same-origin",
                    "Permissions-Policy": "camera=(), microphone=(), geolocation=()"}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    # shortcut: se fía de Content-Length; un cuerpo chunked sin esa cabecera lo acota Pydantic (máx. 500 caracteres).
    if int(request.headers.get("content-length") or 0) > MAX_BODY_BYTES:
        return JSONResponse({"detail": "Petición demasiado grande"}, status_code=413)
    response = await call_next(request)
    for key, value in SECURITY_HEADERS.items():
        response.headers.setdefault(key, value)
    if not request.url.path.startswith(("/api/docs", "/openapi.json")):  # Swagger UI carga su JS desde un CDN
        response.headers.setdefault("Content-Security-Policy", CSP)
    return response

LIMIT_PER_MINUTE = int(os.getenv("WEB_LIMITE_POR_MINUTO", "20"))
ANSWER_CACHE_SIZE = 128
_calls: dict[str, deque] = defaultdict(deque)
_answers: OrderedDict = OrderedDict()


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=5, ge=1, le=10)
    rerank: bool = True
    agente: bool = Field(default=False, description="el modelo elige herramientas (búsqueda, comparador, registros, calculadora)")


class Compare(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    componentes: list[str] = Field(min_length=2, max_length=5)
    rerank: bool = True


class Calc(BaseModel):
    tipo: str = Field(pattern="^(ohm|divisor|led)$")
    valores: dict[str, float] = Field(max_length=3)


class Register(BaseModel):
    componente: str = Field(max_length=20)
    registro: str = Field(max_length=6)
    valor: str = Field(max_length=20, description="0x37, 55 o 0b00110111")


@lru_cache(maxsize=1)
def get_index():
    from .index import Index

    return Index(INDEX_DIR)


@lru_cache(maxsize=1)
def get_reranker():
    from .search import Reranker

    return Reranker()


def known_pdfs() -> set[str]:
    return {s["file"] for s in json.loads(SOURCES.read_text(encoding="utf-8"))}


def hit_json(h: dict) -> dict:
    from .answer import citation

    return {"cita": citation(h), "file": h["file"], "page": h["page"], "component": h["component"],
            "text": h["text"], "score": round(float(h["score"]), 4)}


def ndjson(event: dict) -> str:
    return json.dumps(event, ensure_ascii=False) + "\n"


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return (STATIC / "index.html").read_text(encoding="utf-8")


def rate_limit(request: Request) -> None:
    """Como mucho LIMIT_PER_MINUTE consultas costosas por minuto y por IP (ventana deslizante en memoria)."""
    # shortcut: en memoria y por proceso; con varios workers o detrás de un proxy hace falta Redis o el proxy.
    now = time.monotonic()
    calls = _calls[request.client.host if request.client else "?"]
    while calls and now - calls[0] > 60:
        calls.popleft()
    if len(calls) >= LIMIT_PER_MINUTE:
        wait = int(60 - (now - calls[0])) + 1
        raise HTTPException(status_code=429, detail=f"Demasiadas consultas: espera {wait} s", headers={"Retry-After": str(wait)})
    calls.append(now)


def normalize(question: str) -> str:
    return " ".join(question.split())


@lru_cache(maxsize=256)
def cached_search(question: str, k: int, rerank: bool) -> tuple[dict, ...]:
    from .search import search

    return tuple(search(question, get_index(), top_k=k, filter_component=True,
                        reranker=get_reranker() if rerank else None))


def log_latency(row: dict) -> None:
    LATENCY_LOG.parent.mkdir(parents=True, exist_ok=True)
    with LATENCY_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


@app.post("/api/ask", dependencies=[Depends(rate_limit)])
def ask(q: Question) -> StreamingResponse:
    """Respuesta en NDJSON: primero los fragmentos ("hits"), luego el texto del modelo en trozos ("token")
    y al final las citas verificadas ("done"). Sin modelo, un aviso ("notice") en lugar del texto."""
    from . import llm
    from .answer import INJECTION_NOTICE, SYSTEM, build_prompt, check_citations, looks_like_injection

    t0 = time.perf_counter()
    question = normalize(q.question)
    before = cached_search.cache_info().hits
    hits = list(cached_search(question, q.k, q.rerank))
    stats = {"ruta": "/api/ask", "cache_busqueda": cached_search.cache_info().hits > before,
             "busqueda_ms": round((time.perf_counter() - t0) * 1000), "cache_respuesta": False, "resultado": "fragmentos"}

    def answer_events():
        yield ndjson({"type": "hits", "hits": [hit_json(h) for h in hits]})
        if looks_like_injection(question):
            stats["resultado"] = "inyeccion"
            yield ndjson({"type": "notice", "text": INJECTION_NOTICE})
            return
        try:
            provider = llm.get_client()
        except SystemExit as e:  # p. ej. LLM_PROVIDER=gemini sin clave: se muestran solo los fragmentos
            yield ndjson({"type": "notice", "text": str(e)})
            return
        if provider is None:
            yield ndjson({"type": "notice", "text": "LLM_PROVIDER=none: se muestran los fragmentos citados, sin redactar respuesta."})
            return
        key = (question, q.k, q.rerank, q.agente, provider[1])
        t1 = time.perf_counter()
        if key in _answers:  # ahorra cuota del modelo con preguntas repetidas
            _answers.move_to_end(key)
            text, extra = _answers[key]
            stats["cache_respuesta"] = True
            if extra:
                yield ndjson({"type": "agent_hits", "hits": [hit_json(h) for h in extra]})
            yield ndjson({"type": "token", "text": text})
        else:
            parts, extra = [], []
            try:
                if q.agente:
                    from . import agent

                    run = agent.run_iter(question, get_index(), *provider, get_reranker() if q.rerank else None)
                    while True:
                        try:
                            tool, args = next(run)
                        except StopIteration as done:  # el nombre de "as" se borra al salir del except
                            result = done.value
                            break
                        yield ndjson({"type": "step", "tool": tool, "args": args})
                    parts, extra = [result["answer"]], result["hits"]
                    if extra:
                        yield ndjson({"type": "agent_hits", "hits": [hit_json(h) for h in extra]})
                    yield ndjson({"type": "token", "text": parts[0]})
                else:
                    for piece in llm.stream(*provider, SYSTEM, build_prompt(question, hits)):
                        parts.append(piece)
                        yield ndjson({"type": "token", "text": piece})
            except Exception as e:  # el servicio del modelo puede fallar o rechazar la llamada
                stats["resultado"] = "error_modelo"
                yield ndjson({"type": "notice", "text": f"No se pudo obtener respuesta del modelo: {type(e).__name__}"})
                return
            text = "".join(parts)
            _answers[key] = (text, extra)
            if len(_answers) > ANSWER_CACHE_SIZE:
                _answers.popitem(last=False)
        stats.update(modelo_ms=round((time.perf_counter() - t1) * 1000), resultado="agente" if q.agente else "respuesta")
        cites = check_citations(text, hits + list(extra))
        yield ndjson({"type": "done", "valid_citations": cites["validas"], "invalid_citations": cites["invalidas"]})

    def events():
        try:
            yield from answer_events()
        finally:  # también si el navegador cierra la conexión a medias
            log_latency({"fecha": datetime.now().isoformat(timespec="seconds"), **stats,
                         "total_ms": round((time.perf_counter() - t0) * 1000)})

    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.post("/api/comparar", dependencies=[Depends(rate_limit)])
def compare(c: Compare) -> list[dict]:
    from .tools import compare as run

    rows = run(c.question, c.componentes, get_index(), get_reranker() if c.rerank else None)
    return [{"componente": r["componente"], "hit": hit_json(r["hit"]) if r["hit"] else None} for r in rows]


@app.post("/api/calc")
def calc(c: Calc) -> dict:
    from . import tools

    fn = {"ohm": tools.ohm, "divisor": tools.divider, "led": tools.led_resistor}[c.tipo]
    try:
        return fn(**c.valores)
    except (ValueError, TypeError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/registros")
def registers() -> dict:
    from .tools import load_registers

    return {comp: {addr: r["nombre"] for addr, r in regs.items()} for comp, regs in load_registers().items()}


@app.post("/api/registro")
def register(r: Register) -> dict:
    from .tools import decode_register

    try:
        return decode_register(r.componente, r.registro, int(r.valor, 0))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def pdf_path(name: str) -> Path:
    # Solo se sirven los PDFs de sources.json que existen en data/pdfs: nada de rutas arbitrarias.
    if name not in known_pdfs():
        raise HTTPException(status_code=404, detail="PDF desconocido")
    path = PDF_DIR / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="PDF no descargado")
    return path


@app.get("/pdf/{name}")
def pdf(name: str) -> FileResponse:
    return FileResponse(pdf_path(name), media_type="application/pdf", content_disposition_type="inline")


@app.get("/pdf/{name}/{page}.png")
def pdf_page(name: str, page: int) -> Response:
    """La página citada como imagen: se ve igual en cualquier navegador, con o sin visor de PDF."""
    import pymupdf

    with pymupdf.open(pdf_path(name)) as doc:
        if not 1 <= page <= doc.page_count:
            raise HTTPException(status_code=404, detail="Página fuera del PDF")
        png = doc[page - 1].get_pixmap(dpi=110).tobytes("png")
    return Response(png, media_type="image/png", headers={"Cache-Control": "max-age=3600"})


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run(app, host=host, port=port)
