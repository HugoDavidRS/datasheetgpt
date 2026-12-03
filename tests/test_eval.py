import datetime
import json

import pytest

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


def test_contains_expected_heuristic():
    from datasheetgpt.evaluate import contains_expected
    assert contains_expected("It is 0x76 when SDO=GND [x.pdf p. 32]", "0x76")
    assert contains_expected("Supply from 3 V to 5.5 V", "3 V to 5.5 V")
    assert not contains_expected("Supply from 3 V to 3.6 V", "3 V to 5.5 V")
    assert not contains_expected("It has 136 pins", "36 (30 user + 6 QSPI)")
    assert contains_expected("Bluetooth 5 LE support", "Bluetooth 5 (LE)")
    assert contains_expected("An Xtensa 32-bit LX7 dual-core CPU", "Xtensa 32-bit LX7 dual-core")


def test_answers_report_with_fake_model(monkeypatch):
    from datasheetgpt import evaluate
    import datasheetgpt.search as search_mod
    hit = {"file": "a.pdf", "page": 32, "component": "BME280", "text": "0x76", "score": 1.0}
    monkeypatch.setattr(search_mod, "search", lambda *a, **k: [hit])
    qs = [Q, {**Q, "id": "q2", "respuesta": None, "paginas": [], "evidencia": None}]
    replies = {"I2C address?": iter(["0x76 [a.pdf p. 32]", "No lo encontré en el datasheet"])}
    rows = evaluate.run_answers(qs, None, lambda q, h: next(replies[q]), {})
    assert rows[0]["correcta"] and rows[0]["citas_validas"] == 1 and rows[1]["rechazo"]
    md = evaluate.answers_report(rows, "fake", "modelo", datetime.date(2026, 12, 2))
    assert "| Respuestas correctas (preguntas con respuesta en el PDF) | 100 % (1/1) |" in md
    assert "(rechazo correcto) | 100 % (1/1) |" in md and "Ninguna." in md


def test_service_errors_are_reported_not_counted(monkeypatch):
    from datasheetgpt import evaluate
    import datasheetgpt.search as search_mod

    monkeypatch.setattr(search_mod, "search", lambda *a, **k: [])
    replies = iter(["0x76", RuntimeError("503")])

    def gen(q, h):
        r = next(replies)
        if isinstance(r, Exception):
            raise r
        return r

    rows = evaluate.run_answers([Q, {**Q, "id": "q2"}], None, gen, {})
    assert rows[1]["error"] == "RuntimeError"
    md = evaluate.answers_report(rows, "fake", "modelo", datetime.date(2026, 12, 2))
    assert "1 preguntas respondidas, 1 sin respuesta del servicio (RuntimeError)" in md
    assert "| 100 % (1/1) |" in md and "`q2`" in md


@pytest.mark.parametrize("text, expected, ok", [
    ("the address is 1000000", "1000000 (0x40)", True),       # cualquiera de las dos formas
    ("the address is 0x40", "1000000 (0x40)", True),
    ("reset value 399Fh", "0x399F", True),                     # notación de TI
    ("532 μs (mu griega)", "532 µs", True),
    ("532 µs", "532 µs typical, 586 µs max", False),            # falta un número: sigue contando como incompleta
    ("each pin", "each pin", True),                            # "each" no se confunde con un hexadecimal
])
def test_contains_expected_variants(text, expected, ok):
    from datasheetgpt.evaluate import contains_expected

    assert contains_expected(text, expected) is ok


def test_run_answers_stops_after_three_errors_in_a_row(monkeypatch):
    from datasheetgpt import evaluate
    import datasheetgpt.search as search_mod

    monkeypatch.setattr(search_mod, "search", lambda *a, **k: [])

    def boom(q, h):
        raise RuntimeError("429")

    rows = evaluate.run_answers([{**Q, "id": f"q{i}"} for i in range(10)], None, boom, {})
    assert len(rows) == 3


def test_number_words_count_as_digits():
    from datasheetgpt.evaluate import contains_expected

    assert contains_expected("a total of eight state machines", "8")
    assert not contains_expected("someone said", "1")  # "one" dentro de otra palabra no cuenta
