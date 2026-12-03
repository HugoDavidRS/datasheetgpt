"""Interfaz web local: FastAPI con una página para preguntar, usar las herramientas y abrir cada cita en su página del PDF."""
import json
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from . import INDEX_DIR, PDF_DIR, SOURCES

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="DatasheetGPT", docs_url="/api/docs", redoc_url=None)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=5, ge=1, le=10)
    rerank: bool = True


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


@app.post("/api/ask")
def ask(q: Question) -> StreamingResponse:
    """Respuesta en NDJSON: primero los fragmentos ("hits"), luego el texto del modelo en trozos ("token")
    y al final las citas verificadas ("done"). Sin modelo, un aviso ("notice") en lugar del texto."""
    from . import llm
    from .answer import SYSTEM, build_prompt, check_citations
    from .search import search

    hits = search(q.question, get_index(), top_k=q.k, filter_component=True,
                  reranker=get_reranker() if q.rerank else None)

    def events():
        yield ndjson({"type": "hits", "hits": [hit_json(h) for h in hits]})
        try:
            provider = llm.get_client()
        except SystemExit as e:  # p. ej. LLM_PROVIDER=gemini sin clave: se muestran solo los fragmentos
            yield ndjson({"type": "notice", "text": str(e)})
            return
        if provider is None:
            yield ndjson({"type": "notice", "text": "LLM_PROVIDER=none: se muestran los fragmentos citados, sin redactar respuesta."})
            return
        parts = []
        try:
            for text in llm.stream(*provider, SYSTEM, build_prompt(q.question, hits)):
                parts.append(text)
                yield ndjson({"type": "token", "text": text})
        except Exception as e:  # el servicio del modelo puede fallar o rechazar la llamada
            yield ndjson({"type": "notice", "text": f"No se pudo obtener respuesta del modelo: {type(e).__name__}"})
            return
        cites = check_citations("".join(parts), hits)
        yield ndjson({"type": "done", "valid_citations": cites["validas"], "invalid_citations": cites["invalidas"]})

    return StreamingResponse(events(), media_type="application/x-ndjson")


@app.post("/api/comparar")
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
