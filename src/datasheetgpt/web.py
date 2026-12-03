"""Interfaz web local: FastAPI con una página para preguntar y abrir cada cita en su página del PDF."""
import json
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from . import INDEX_DIR, PDF_DIR, SOURCES

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="DatasheetGPT", docs_url="/api/docs", redoc_url=None)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=5, ge=1, le=10)
    rerank: bool = True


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


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return (STATIC / "index.html").read_text(encoding="utf-8")


@app.post("/api/ask")
def ask(q: Question) -> dict:
    from . import llm
    from .answer import check_citations, citation, generate
    from .search import search

    hits = search(q.question, get_index(), top_k=q.k, filter_component=True,
                  reranker=get_reranker() if q.rerank else None)
    result = {
        "hits": [{"cita": citation(h), "file": h["file"], "page": h["page"], "component": h["component"],
                  "text": h["text"], "score": round(float(h["score"]), 4)} for h in hits],
        "answer": None, "valid_citations": [], "invalid_citations": [], "notice": None,
    }
    try:
        provider = llm.get_client()
    except SystemExit as e:  # p. ej. LLM_PROVIDER=gemini sin clave: se muestran solo los fragmentos
        result["notice"] = str(e)
        return result
    if provider is None:
        result["notice"] = "LLM_PROVIDER=none: se muestran los fragmentos citados, sin redactar respuesta."
        return result
    try:
        text = generate(q.question, hits)
    except Exception as e:  # el servicio del modelo puede fallar o rechazar la llamada
        result["notice"] = f"No se pudo obtener respuesta del modelo: {type(e).__name__}"
        return result
    cites = check_citations(text, hits)
    result.update(answer=text, valid_citations=cites["validas"], invalid_citations=cites["invalidas"])
    return result


@app.get("/pdf/{name}")
def pdf(name: str) -> FileResponse:
    # Solo se sirven los PDFs de sources.json que existen en data/pdfs: nada de rutas arbitrarias.
    if name not in known_pdfs():
        raise HTTPException(status_code=404, detail="PDF desconocido")
    path = PDF_DIR / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="PDF no descargado")
    return FileResponse(path, media_type="application/pdf")


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run(app, host=host, port=port)
