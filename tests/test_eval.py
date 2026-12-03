import datetime
import json

from datasheetgpt import ROOT
from datasheetgpt.cli import EVAL_FILE, load_sources
from datasheetgpt.evaluate import first_hit, load_questions, metrics, report, validate

Q = {"id": "q1", "componente": "BME280", "archivo": "a.pdf", "pregunta": "I2C address?",
     "respuesta": "0x76", "paginas": [32], "evidencia": "0x76"}


def test_question_file_is_valid():
    questions = load_questions(EVAL_FILE)
    assert validate(questions, {s["file"] for s in load_sources()}) == []
    answerable = [q for q in questions if q["respuesta"] is not None]
    assert len(questions) >= 50 and len(questions) - len(answerable) >= 5
    assert len({q["componente"] for q in answerable}) >= 7


def test_validate_catches_bad_rows():
    bad = [Q, {**Q}, {**Q, "id": "q2", "paginas": [0]}, {**Q, "id": "q3", "respuesta": None},
           {**Q, "id": "q4", "archivo": "x.pdf"}, {"id": "q5"}]
    errors = "\n".join(validate(bad, {"a.pdf"}))
    for expected in ("q1: id repetido", "q2: paginas", "q3: con respuesta", "q4: archivo desconocido", "q5: faltan"):
        assert expected in errors


def test_first_hit_needs_file_and_page():
    hits = [{"file": "a.pdf", "page": 1}, {"file": "b.pdf", "page": 32}, {"file": "a.pdf", "page": 32}]
    assert first_hit(hits, Q) == 3
    assert first_hit(hits[:2], Q) is None


def test_metrics():
    s = metrics([1, 3, None, 6])
    assert s == {"n": 4, "r1": 0.25, "r5": 0.5, "mrr": (1 + 1 / 3 + 1 / 6) / 4}


def test_report_lists_misses():
    questions = [Q, {**Q, "id": "q2"}, {**Q, "id": "q3", "respuesta": None, "paginas": [], "evidencia": None}]
    result = {"answerable": questions[:2], "ranks": {"hibrida": {"q1": 1, "q2": None}}}
    md = report(questions, result, datetime.date(2026, 11, 28))
    assert "Fecha: 2026-11-28 · 3 preguntas (2 con respuesta" in md
    assert "| hibrida | 50 % | 50 % | 0.50 | - |" in md
    assert "`q2` BME280" in md and "puesto > 10" in md
