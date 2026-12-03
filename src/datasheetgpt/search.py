"""Búsqueda híbrida: BM25 + coseno combinados con Reciprocal Rank Fusion."""
import numpy as np

from .index import Index, tokenize


def rrf(rankings: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Fusiona listas de ids ordenadas por relevancia: score = sum 1/(k + rank)."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            scores[doc] = scores.get(doc, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)


MODES = ("hibrida", "bm25", "densa")


def search(query: str, idx: Index, top_k: int = 5, pool: int = 50, mode: str = "hibrida") -> list[dict]:
    """mode: "hibrida" (BM25 + coseno con RRF), "bm25" o "densa" (solo coseno), para comparar en la evaluación."""
    rankings = []
    if mode in ("hibrida", "bm25"):
        rankings.append(np.argsort(-idx.bm25.get_scores(tokenize(query)))[:pool].tolist())
    if mode in ("hibrida", "densa"):
        rankings.append(np.argsort(-(idx.emb @ idx.embed_query(query)))[:pool].tolist())
    if not rankings:
        raise ValueError(f"mode debe ser uno de {MODES}")
    return [{**idx.chunks[i], "score": s} for i, s in rrf(rankings)[:top_k]]
