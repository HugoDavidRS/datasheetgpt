import pytest

from datasheetgpt import llm
from datasheetgpt.answer import NOT_FOUND, SYSTEM, answer, build_prompt, citation

HIT = {"file": "bme280.pdf", "page": 32, "component": "BME280", "text": "address 0x76", "score": 0.03}


def test_citation_format_and_prompt():
    assert citation(HIT) == "[bme280.pdf p. 32]"
    assert "[bme280.pdf p. 32] (BME280)\naddress 0x76" in build_prompt("I2C address?", [HIT])
    assert NOT_FOUND in SYSTEM and "ONLY" in SYSTEM


def test_none_shows_cited_chunks(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "none")
    assert "1. [bme280.pdf p. 32] BME280" in answer("I2C address?", [HIT])


def test_ollama_uses_local_endpoint(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:3b")
    client, model = llm.get_client()
    assert str(client.base_url).startswith("http://localhost:11434/v1") and model == "qwen2.5:3b"


def test_llm_answer_lists_sources(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: (None, "fake"))
    monkeypatch.setattr(llm, "complete", lambda *a: "0x76 [bme280.pdf p. 32]")
    assert answer("I2C address?", [HIT, HIT]).endswith("Fuentes:\n[bme280.pdf p. 32]")


@pytest.mark.parametrize("provider", ["gemini", "otro"])
def test_bad_config_exits_with_message(monkeypatch, provider):
    monkeypatch.setenv("LLM_PROVIDER", provider)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(SystemExit):
        llm.get_client()
