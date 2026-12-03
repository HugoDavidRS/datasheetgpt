"""Búsqueda: BM25 y coseno combinados con Reciprocal Rank Fusion, filtro por componente y reranking opcional."""
import re

import numpy as np

from .index import Index, tokenize

RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-12-v2"  # elegido en la semana 4 (docs/resultados/semana-4.md)


def rrf(rankings: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Fusiona listas de ids ordenadas por relevancia: score = sum 1/(k + rank)."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)


MODES = ("hibrida", "bm25", "densa")


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def mentioned_components(query: str, components) -> set[str]:
    """Componentes nombrados en la pregunta: "NEO-6M", "neo 6m" o "NEO-6" cuentan para NEO-6M."""
    q = _norm(query)
    found = set()
    for comp in set(components):
        key = _norm(comp)
        short = key[:-1] if key[-1].isalpha() and len(key) > 4 else key  # NEO-6M -> neo6, ATmega328P -> atmega328
        if key in q or short in q:
            found.add(comp)
    return found


class Reranker:
    """Cross-encoder ONNX local (fastembed): puntúa cada par pregunta-fragmento."""

    def __init__(self, model: str = RERANK_MODEL):
        from fastembed.rerank.cross_encoder import TextCrossEncoder  # import tardío: descarga el modelo la primera vez

        self.model = TextCrossEncoder(model)

    def __call__(self, query: str, texts: list[str]) -> list[float]:
        return [float(s) for s in self.model.rerank(query, texts)]


def search(query: str, idx: Index, top_k: int = 5, pool: int = 50, mode: str = "hibrida",
           filter_component: bool = False, reranker=None, rerank_pool: int = 20,
           components: set[str] | None = None) -> list[dict]:
    """mode: "hibrida" (BM25 + coseno con RRF), "bm25" o "densa" (solo coseno).

    filter_component: si la pregunta nombra componentes, solo busca en sus fragmentos.
    components: busca solo en estos componentes (tiene prioridad sobre filter_component).
    reranker: si se da, reordena los mejores rerank_pool candidatos con él.
    """
    if mode not in MODES:
        raise ValueError(f"mode debe ser uno de {MODES}")
    allowed = None
    if components or filter_component:
        comps = [c["component"] for c in idx.chunks]
        named = components or mentioned_components(query, comps)
        if named:
            allowed = np.array([c in named for c in comps])

    def ranking(scores: np.ndarray) -> list[int]:
        if allowed is not None:
            scores = np.where(allowed, scores, -np.inf)
        order = np.argsort(-scores)[:pool]
        return [int(i) for i in order if np.isfinite(scores[i])]

    rankings = []
    if mode in ("hibrida", "bm25"):
        rankings.append(ranking(np.asarray(idx.bm25.get_scores(tokenize(query)), dtype=float)))
    if mode in ("hibrida", "densa"):
        rankings.append(ranking(idx.emb @ idx.embed_query(query)))
    fused = rrf(rankings)
    if reranker is not None:
        cands = [i for i, _ in fused[:rerank_pool]]
        scores = reranker(query, [idx.chunks[i]["text"] for i in cands])
        fused = sorted(zip(cands, scores), key=lambda kv: kv[1], reverse=True)
    return [{**idx.chunks[i], "score": s} for i, s in fused[:top_k]]
