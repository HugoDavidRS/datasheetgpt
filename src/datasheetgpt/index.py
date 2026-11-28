"""Embeddings (fastembed) + BM25, guardados en data/index/."""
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


def build(chunks: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    model = get_model()
    emb = _normalize(np.array(list(model.passage_embed([c["text"] for c in chunks])), dtype=np.float32))
    np.save(out_dir / "embeddings.npy", emb)
    (out_dir / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    with open(out_dir / "bm25.pkl", "wb") as f:
        pickle.dump(BM25Okapi([tokenize(c["text"]) for c in chunks]), f)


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
