import json

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from datasheetgpt import web  # noqa: E402

HIT = {"file": "bst-bme280-ds002.pdf", "page": 32, "component": "BME280", "text": "address 0x76", "score": 0.9}


@pytest.fixture
def client(monkeypatch):
    import datasheetgpt.search as search_mod
    import datasheetgpt.tools as tools_mod

    monkeypatch.setattr(web, "get_index", lambda: None)
    monkeypatch.setattr(web, "get_reranker", lambda: None)
    monkeypatch.setattr(search_mod, "search", lambda *a, **k: [HIT])
    monkeypatch.setattr(tools_mod, "compare", lambda q, comps, idx, rr: [{"componente": c, "hit": HIT} for c in comps])
    return TestClient(web.app)


def events(resp) -> dict:
    """Agrupa las líneas NDJSON por tipo; los "token" se concatenan."""
    out = {}
    for line in resp.text.splitlines():
        e = json.loads(line)
        if e["type"] == "token":
            out["token"] = out.get("token", "") + e["text"]
        else:
            out[e["type"]] = e
    return out


def test_home_page(client):
    r = client.get("/")
    assert r.status_code == 200 and "DatasheetGPT" in r.text and "/api/ask" in r.text


def test_ask_without_model_streams_cited_chunks(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "none")
    r = client.post("/api/ask", json={"question": "I2C address of the BME280?"})
    assert r.headers["content-type"].startswith("application/x-ndjson")
    ev = events(r)
    assert "LLM_PROVIDER=none" in ev["notice"]["text"] and "token" not in ev
    assert ev["hits"]["hits"][0]["cita"] == "[bst-bme280-ds002.pdf p. 32]"


def test_ask_with_missing_key_does_not_crash(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    ev = events(client.post("/api/ask", json={"question": "I2C address?"}))
    assert "GEMINI_API_KEY" in ev["notice"]["text"] and ev["hits"]["hits"]


def test_ask_with_model_streams_and_checks_citations(client, monkeypatch):
    from datasheetgpt import llm

    monkeypatch.setattr(llm, "get_client", lambda: (None, "fake"))
    monkeypatch.setattr(llm, "stream", lambda *a: iter(["0x76 [bst-bme280-ds002.pdf p. 32]", " [x.pdf p. 1]"]))
    ev = events(client.post("/api/ask", json={"question": "I2C address?"}))
    assert ev["token"] == "0x76 [bst-bme280-ds002.pdf p. 32] [x.pdf p. 1]"
    assert ev["done"]["valid_citations"] == ["[bst-bme280-ds002.pdf p. 32]"]
    assert ev["done"]["invalid_citations"] == ["[x.pdf p. 1]"]


def test_ask_model_failure_becomes_notice(client, monkeypatch):
    from datasheetgpt import llm

    def boom(*a):
        raise ConnectionError("sin red")

    monkeypatch.setattr(llm, "get_client", lambda: (None, "fake"))
    monkeypatch.setattr(llm, "stream", boom)
    ev = events(client.post("/api/ask", json={"question": "I2C address?"}))
    assert "ConnectionError" in ev["notice"]["text"] and "done" not in ev


def test_ask_validates_input(client):
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
    assert client.post("/api/ask", json={"question": "abc", "k": 99}).status_code == 422


def test_compare_endpoint(client):
    r = client.post("/api/comparar", json={"question": "supply voltage", "componentes": ["BME280", "INA219"]})
    assert [row["componente"] for row in r.json()] == ["BME280", "INA219"]
    assert r.json()[0]["hit"]["cita"] == "[bst-bme280-ds002.pdf p. 32]"
    assert client.post("/api/comparar", json={"question": "abc", "componentes": ["BME280"]}).status_code == 422


def test_calc_endpoint(client):
    assert client.post("/api/calc", json={"tipo": "ohm", "valores": {"v": 5, "r": 250}}).json()["i"] == 0.02
    assert client.post("/api/calc", json={"tipo": "ohm", "valores": {"v": 5}}).status_code == 400
    assert client.post("/api/calc", json={"tipo": "led", "valores": {"x": 1}}).status_code == 400
    assert client.post("/api/calc", json={"tipo": "eval", "valores": {}}).status_code == 422


def test_register_endpoints(client):
    assert client.get("/api/registros").json()["INA219"] == {"0x00": "Configuration"}
    out = client.post("/api/registro", json={"componente": "BME280", "registro": "0xF4", "valor": "0b00100111"}).json()
    assert out["campos"][-1]["significado"] == "normal"
    assert client.post("/api/registro", json={"componente": "BME280", "registro": "0xF4", "valor": "zz"}).status_code == 400


@pytest.mark.parametrize("name", ["..%2F..%2Fpyproject.toml", "otro.pdf", "..\\secret.pdf"])
def test_pdf_route_only_serves_known_files(client, name):
    assert client.get(f"/pdf/{name}").status_code == 404


def test_pdf_page_renders_png(client, monkeypatch, tmp_path):
    import pymupdf

    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "address 0x76")
    doc.save(tmp_path / "bst-bme280-ds002.pdf")
    monkeypatch.setattr(web, "PDF_DIR", tmp_path)
    r = client.get("/pdf/bst-bme280-ds002.pdf/1.png")
    assert r.status_code == 200 and r.content.startswith(b"\x89PNG")
    assert client.get("/pdf/bst-bme280-ds002.pdf/2.png").status_code == 404
    assert client.get("/pdf/otro.pdf/1.png").status_code == 404
