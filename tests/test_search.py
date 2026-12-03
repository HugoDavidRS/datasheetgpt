from types import SimpleNamespace

import numpy as np
from rank_bm25 import BM25Okapi

from datasheetgpt.index import tokenize
from datasheetgpt.search import mentioned_components, rrf, search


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


def _fake_index():
    chunks = [{"text": "slave address 0x76", "page": 1, "component": "BME280"},
              {"text": "slave address 0x40", "page": 2, "component": "INA219"},
              {"text": "gpio pins", "page": 3, "component": "RP2040"}]
    return SimpleNamespace(
        chunks=chunks,
        bm25=BM25Okapi([tokenize(c["text"]) for c in chunks]),
        emb=np.eye(3, dtype=np.float32),
        embed_query=lambda q: np.array([0, 1, 0], dtype=np.float32),  # apunta al INA219
    )


def test_mentioned_components_accepts_variants():
    comps = ["NEO-6M", "ATmega328P", "BME280", "SX1276"]
    assert mentioned_components("Baud rate of the neo 6m?", comps) == {"NEO-6M"}
    assert mentioned_components("Cold start of the NEO-6 modules?", comps) == {"NEO-6M"}
    assert mentioned_components("SRAM of the ATmega328?", comps) == {"ATmega328P"}
    assert mentioned_components("What is an I2C address?", comps) == set()


def test_filter_keeps_only_named_component():
    hits = search("slave address of the BME280", _fake_index(), top_k=3, mode="densa", filter_component=True)
    assert [h["component"] for h in hits] == ["BME280"]
    hits = search("slave address", _fake_index(), top_k=3, mode="densa", filter_component=True)
    assert len(hits) == 3  # sin componente en la pregunta no se filtra


def test_reranker_reorders_candidates():
    hits = search("slave address", _fake_index(), top_k=2, mode="densa",
                  reranker=lambda q, texts: [1.0 if "0x76" in t else 0.0 for t in texts])
    assert hits[0]["component"] == "BME280" and hits[0]["score"] == 1.0
