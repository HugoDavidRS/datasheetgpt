"""Embeddings (fastembed) + BM25, guardados en data/index/."""
import hashlib
import json
import pickle
import re
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

MODEL_NAME = "BAAI/bge-small-en-v1.5"


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def get_model():
    from fastembed import TextEmbedding  # import tardío: carga ONNX solo si hace falta
    return TextEmbedding(MODEL_NAME)


def _normalize(m: np.ndarray) -> np.ndarray:
    return m / np.linalg.norm(m, axis=-1, keepdims=True)


def embed_passages(texts: list[str]) -> np.ndarray:
    return _normalize(np.array(list(get_model().passage_embed(texts)), dtype=np.float32))


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def update(sources: list[dict], pdf_dir: Path, out_dir: Path, params: dict, full: bool = False,
           embed=embed_passages, log=print) -> dict:
    """Indexado incremental: solo extrae y calcula embeddings de los PDFs nuevos o cambiados.

    Un PDF se reutiliza si su SHA-256 y su componente coinciden con manifest.json y los parámetros de troceo
    (params) son los mismos; si cambian los parámetros o full=True, se rehace todo. BM25 se recalcula siempre
    (tarda segundos). Devuelve qué archivos se reutilizaron, se procesaron y se quitaron.
    """
    from .ingest import ingest_pdf

    manifest_path = out_dir / "manifest.json"
    old = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else None
    reuse = not full and old is not None and old.get("params") == params and (out_dir / "chunks.json").exists()
    old_rows: dict[str, list[int]] = {}
    if reuse:
        old_chunks = json.loads((out_dir / "chunks.json").read_text(encoding="utf-8"))
        old_emb = np.load(out_dir / "embeddings.npy")
        for i, c in enumerate(old_chunks):
            old_rows.setdefault(c["file"], []).append(i)

    parts, files, summary = [], {}, {"reutilizados": [], "procesados": [], "quitados": []}
    for src in sources:
        path = pdf_dir / src["file"]
        if not path.exists():
            log(f"  (falta) {src['file']}: no se ingiere")
            continue
        h = file_hash(path)
        files[src["file"]] = {"sha256": h, "component": src["component"]}
        if reuse and old["files"].get(src["file"]) == files[src["file"]] and src["file"] in old_rows:
            rows = old_rows[src["file"]]
            parts.append(([old_chunks[i] for i in rows], old_emb[rows]))
            summary["reutilizados"].append(src["file"])
            log(f"  sin cambios  {src['component']}: {len(rows)} fragmentos")
            continue
        chunks = ingest_pdf(path, src["component"], params["size"], params["overlap"], params["strip_headers"])
        log(f"  procesando   {src['component']}: {len(chunks)} fragmentos")
        parts.append((chunks, embed([c["text"] for c in chunks]) if chunks else np.zeros((0, 0), np.float32)))
        summary["procesados"].append(src["file"])
    summary["quitados"] = sorted(set(old["files"]) - set(files)) if old else []

    chunks = [c for cs, _ in parts for c in cs]
    if not chunks:
        return summary
    emb = np.concatenate([e for cs, e in parts if cs])
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.unlink(missing_ok=True)
    np.save(out_dir / "embeddings.npy", emb)
    (out_dir / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    with open(out_dir / "bm25.pkl", "wb") as f:
        pickle.dump(BM25Okapi([tokenize(c["text"]) for c in chunks]), f)
    # El manifiesto se borra antes de escribir y vuelve al final: si algo falla a medias, la siguiente
    # corrida no confía en archivos desalineados y rehace todo.
    manifest_path.write_text(json.dumps({"params": params, "files": files}, indent=1), encoding="utf-8")
    return summary


class Index:
    def __init__(self, index_dir: Path):
        if not (index_dir / "chunks.json").exists():
            raise SystemExit("No hay índice. Corre primero: datasheetgpt ingest")
        self.chunks = json.loads((index_dir / "chunks.json").read_text(encoding="utf-8"))
        self.emb = np.load(index_dir / "embeddings.npy")
        with open(index_dir / "bm25.pkl", "rb") as f:  # archivo generado localmente por build()
            self.bm25 = pickle.load(f)
        self.model = get_model()

    def embed_query(self, query: str) -> np.ndarray:
        return _normalize(np.array(next(iter(self.model.query_embed(query))), dtype=np.float32))
