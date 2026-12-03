from types import SimpleNamespace

import numpy as np
from rank_bm25 import BM25Okapi

from datasheetgpt.index import tokenize
from datasheetgpt.search import rrf, search


def test_tokenize_keeps_technical_tokens():
    assert tokenize("I2C address (0x76), SDO=GND") == ["i2c", "address", "0x76", "sdo", "gnd"]


def test_rrf_rewards_agreement():
    fused = rrf([[1, 2, 3], [3, 1, 4]], k=60)
    ids = [d for d, _ in fused]
    assert ids[:2] == [1, 3]  # 1: puestos 1 y 2; 3: puestos 3 y 1
    assert set(ids) == {1, 2, 3, 4}
    assert abs(dict(fused)[1] - (1 / 61 + 1 / 62)) < 1e-12


def test_search_combines_both_rankings_without_model():
    texts = ["slave address 0x76", "supply voltage range", "gpio pins", "pwm slices"]
    idx = SimpleNamespace(
        chunks=[{"text": t, "page": i + 1} for i, t in enumerate(texts)],
        bm25=BM25Okapi([tokenize(t) for t in texts]),
        emb=np.eye(4, dtype=np.float32),
        embed_query=lambda q: np.array([1, 0, 0, 0], dtype=np.float32),
    )
    hits = search("0x76", idx, top_k=2)
    assert len(hits) == 2
    assert hits[0]["page"] == 1 and hits[0]["score"] == 2 / 61
