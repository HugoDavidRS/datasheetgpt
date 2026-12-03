"""Evaluación de la búsqueda (sin LLM): recall@1, recall@5 y MRR@10 contra eval/preguntas.jsonl."""
import datetime
import json
import re
from pathlib import Path

REQUIRED = ("id", "componente", "archivo", "pregunta", "respuesta", "paginas", "evidencia")


def load_questions(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def validate(questions: list[dict], known_files: set[str]) -> list[str]:
    """Devuelve la lista de errores de formato; vacía si todo está bien."""
    errors, seen = [], set()
    for q in questions:
        qid = q.get("id", "?")
        if missing := [k for k in REQUIRED if k not in q]:
            errors.append(f"{qid}: faltan {missing}")
            continue
        if qid in seen:
            errors.append(f"{qid}: id repetido")
        seen.add(qid)
        if q["archivo"] not in known_files:
            errors.append(f"{qid}: archivo desconocido {q['archivo']}")
        if not q["pregunta"].strip():
            errors.append(f"{qid}: pregunta vacía")
        pages = q["paginas"]
        if not isinstance(pages, list) or not all(isinstance(p, int) and p > 0 for p in pages):
            errors.append(f"{qid}: paginas debe ser lista de enteros positivos")
        answerable = q["respuesta"] is not None
        if answerable != bool(pages) or answerable != (q["evidencia"] is not None):
            errors.append(f"{qid}: con respuesta debe tener paginas y evidencia; sin respuesta, ninguna")
        if q["evidencia"] is not None:
            try:
                re.compile(q["evidencia"])
            except re.error as e:
                errors.append(f"{qid}: evidencia no es regex válida ({e})")
    return errors


def verify_pages(questions: list[dict], pdf_dir: Path) -> list[str]:
    """Comprueba en los PDFs que la evidencia aparece en cada página indicada."""
    import pymupdf

    problems, cache = [], {}
    for q in questions:
        if q["respuesta"] is None:
            continue
        path = pdf_dir / q["archivo"]
        if not path.exists():
            problems.append(f"{q['id']}: falta {q['archivo']}")
            continue
        if path not in cache:
            with pymupdf.open(path) as doc:
                cache[path] = [re.sub(r"\s+", " ", page.get_text()) for page in doc]
        for p in q["paginas"]:
            if p > len(cache[path]) or not re.search(q["evidencia"], cache[path][p - 1], re.I):
                problems.append(f"{q['id']}: la evidencia no está en {q['archivo']} p. {p}")
    return problems


def first_hit(hits: list[dict], q: dict) -> int | None:
    """Puesto (1-based) del primer fragmento del archivo y página correctos."""
    for rank, h in enumerate(hits, start=1):
        if h["file"] == q["archivo"] and h["page"] in q["paginas"]:
            return rank
    return None


def metrics(ranks: list[int | None]) -> dict:
    n = len(ranks)
    if not n:
        return {"n": 0, "r1": 0.0, "r5": 0.0, "mrr": 0.0}
    return {
        "n": n,
        "r1": sum(r == 1 for r in ranks) / n,
        "r5": sum(r is not None and r <= 5 for r in ranks) / n,
        "mrr": sum(1 / r for r in ranks if r is not None) / n,
    }


def run(questions: list[dict], idx, modes=("hibrida", "bm25", "densa"), k: int = 10) -> dict:
    from .search import search

    answerable = [q for q in questions if q["respuesta"] is not None]
    ranks = {m: {q["id"]: first_hit(search(q["pregunta"], idx, top_k=k, mode=m), q) for q in answerable} for m in modes}
    return {"answerable": answerable, "ranks": ranks}


def report(questions: list[dict], result: dict, today: datetime.date | None = None) -> str:
    today = today or datetime.date.today()
    answerable, ranks = result["answerable"], result["ranks"]
    modes = list(ranks)
    comps = sorted({q["componente"] for q in answerable})
    pct = lambda x: f"{x * 100:.0f} %"
    lines = [
        "# Resultados de la semana 2: evaluación de la búsqueda",
        "",
        f"Fecha: {today.isoformat()} · {len(questions)} preguntas ({len(answerable)} con respuesta en los PDFs, "
        f"{len(questions) - len(answerable)} sin respuesta) · sin LLM.",
        "",
        "Una pregunta cuenta como acierto si entre los fragmentos recuperados hay uno del archivo y la página correctos. "
        "MRR@10 = promedio de 1/puesto del primer acierto (0 si no aparece en el top 10).",
        "",
        "## Por modo de búsqueda",
        "",
        "| Modo | recall@1 | recall@5 | MRR@10 |",
        "|---|:---:|:---:|:---:|",
    ]
    for m in modes:
        s = metrics(list(ranks[m].values()))
        lines.append(f"| {m} | {pct(s['r1'])} | {pct(s['r5'])} | {s['mrr']:.2f} |")
    lines += ["", f"## Por componente ({modes[0]})", "", "| Componente | Preguntas | recall@1 | recall@5 | MRR@10 |", "|---|:---:|:---:|:---:|:---:|"]
    for c in comps:
        s = metrics([ranks[modes[0]][q["id"]] for q in answerable if q["componente"] == c])
        lines.append(f"| {c} | {s['n']} | {pct(s['r1'])} | {pct(s['r5'])} | {s['mrr']:.2f} |")
    misses = [q for q in answerable if ranks[modes[0]][q["id"]] is None or ranks[modes[0]][q["id"]] > 5]
    lines += ["", f"## Fuera del top 5 ({modes[0]})", ""]
    lines += [f"- `{q['id']}` {q['componente']}: {q['pregunta']} (esperado p. {', '.join(map(str, q['paginas']))}; "
              f"puesto {ranks[modes[0]][q['id']] or '> 10'})" for q in misses] or ["Ninguna."]
    lines += ["", "Las preguntas sin respuesta en los PDFs no cuentan para estas métricas: la búsqueda siempre devuelve algo. "
              "Se usarán en la semana 5 para comprobar que el modelo responde \"No lo encontré en el datasheet\".", ""]
    return "\n".join(lines)
