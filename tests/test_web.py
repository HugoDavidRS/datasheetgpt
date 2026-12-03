import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from datasheetgpt import web  # noqa: E402

HIT = {"file": "bst-bme280-ds002.pdf", "page": 32, "component": "BME280", "text": "address 0x76", "score": 0.9}


@pytest.fixture
def client(monkeypatch):
    import datasheetgpt.search as search_mod

    monkeypatch.setattr(web, "get_index", lambda: None)
    monkeypatch.setattr(web, "get_reranker", lambda: None)
    monkeypatch.setattr(search_mod, "search", lambda *a, **k: [HIT])
    return TestClient(web.app)


def test_home_page(client):
    r = client.get("/")
    assert r.status_code == 200 and "DatasheetGPT" in r.text and "/api/ask" in r.text


def test_ask_without_model_returns_cited_chunks(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "none")
    data = client.post("/api/ask", json={"question": "I2C address of the BME280?"}).json()
    assert data["answer"] is None and "LLM_PROVIDER=none" in data["notice"]
    assert data["hits"][0]["cita"] == "[bst-bme280-ds002.pdf p. 32]"


def test_ask_with_missing_key_does_not_crash(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    data = client.post("/api/ask", json={"question": "I2C address?"}).json()
    assert "GEMINI_API_KEY" in data["notice"] and data["hits"]


def test_ask_with_model_checks_citations(client, monkeypatch):
    from datasheetgpt import llm

    monkeypatch.setattr(llm, "get_client", lambda: (None, "fake"))
    monkeypatch.setattr(llm, "complete", lambda *a: "0x76 [bst-bme280-ds002.pdf p. 32] [x.pdf p. 1]")
    data = client.post("/api/ask", json={"question": "I2C address?"}).json()
    assert data["valid_citations"] == ["[bst-bme280-ds002.pdf p. 32]"] and data["invalid_citations"] == ["[x.pdf p. 1]"]


def test_ask_validates_input(client):
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
    assert client.post("/api/ask", json={"question": "abc", "k": 99}).status_code == 422


@pytest.mark.parametrize("name", ["..%2F..%2Fpyproject.toml", "otro.pdf", "..\\secret.pdf"])
def test_pdf_route_only_serves_known_files(client, name):
    assert client.get(f"/pdf/{name}").status_code == 404
