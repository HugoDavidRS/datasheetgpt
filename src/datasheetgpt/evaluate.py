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


CONFIGS = {  # la primera es la que usa ask por defecto; el detalle por componente se reporta para ella
    "hibrida+filtro+rerank": {"mode": "hibrida", "filter_component": True, "reranker": True},
    "hibrida": {"mode": "hibrida"},
    "bm25": {"mode": "bm25"},
    "densa": {"mode": "densa"},
    "hibrida+filtro": {"mode": "hibrida", "filter_component": True},
    "densa+filtro": {"mode": "densa", "filter_component": True},
    "densa+filtro+rerank": {"mode": "densa", "filter_component": True, "reranker": True},
}


def run(questions: list[dict], idx, configs: dict | None = None, k: int = 10) -> dict:
    """configs: nombre -> argumentos de search(); "reranker": True usa el cross-encoder local."""
    import time

    from .search import Reranker, search

    configs = configs or CONFIGS
    answerable = [q for q in questions if q["respuesta"] is not None]
    reranker = Reranker() if any(c.get("reranker") for c in configs.values()) else None
    ranks, seconds = {}, {}
    for name, cfg in configs.items():
        kwargs = {**cfg, "reranker": reranker if cfg.get("reranker") else None}
        start = time.perf_counter()
        ranks[name] = {q["id"]: first_hit(search(q["pregunta"], idx, top_k=k, **kwargs), q) for q in answerable}
        seconds[name] = (time.perf_counter() - start) / max(len(answerable), 1)
    return {"answerable": answerable, "ranks": ranks, "seconds": seconds}


def report(questions: list[dict], result: dict, today: datetime.date | None = None) -> str:
    today = today or datetime.date.today()
    answerable, ranks = result["answerable"], result["ranks"]
    modes = list(ranks)
    comps = sorted({q["componente"] for q in answerable})
    pct = lambda x: f"{x * 100:.0f} %"
    lines = [
        "# Evaluación de la búsqueda",
        "",
        f"Fecha: {today.isoformat()} · {len(questions)} preguntas ({len(answerable)} con respuesta en los PDFs, "
        f"{len(questions) - len(answerable)} sin respuesta) · sin LLM.",
        "",
        "Una pregunta cuenta como acierto si entre los fragmentos recuperados hay uno del archivo y la página correctos. "
        "MRR@10 = promedio de 1/puesto del primer acierto (0 si no aparece en el top 10).",
        "",
        "## Por configuración",
        "",
        "| Configuración | recall@1 | recall@5 | MRR@10 | s/pregunta |",
        "|---|:---:|:---:|:---:|:---:|",
    ]
    secs = result.get("seconds", {})
    for m in modes:
        s = metrics(list(ranks[m].values()))
        t = f"{secs[m]:.2f}" if m in secs else "-"
        lines.append(f"| {m} | {pct(s['r1'])} | {pct(s['r5'])} | {s['mrr']:.2f} | {t} |")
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


NUMBER_WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]


def contains_expected(text: str, expected: str) -> bool:
    """Heurística: la respuesta menciona los números (o, si no hay, las palabras) de la respuesta esperada."""
    def norm(s: str) -> str:
        s = s.lower().replace(",", "").replace("–", "-").replace("μ", "µ")  # mu griega y signo micro
        s = re.sub(r"\b(" + "|".join(NUMBER_WORDS) + r")\b", lambda m: str(NUMBER_WORDS.index(m.group(1)) + 1), s)
        return re.sub(r"\b(?=[0-9a-f]*\d)([0-9a-f]+)h\b", r"0x\1", s)  # notación de TI: 399Fh = 0x399F

    t, e = norm(text), norm(expected)
    # Lo que va entre paréntesis es otra forma del mismo valor: "1000000 (0x40)" acepta cualquiera de las dos.
    forms = [re.sub(r"\([^)]*\)", "", e)] + re.findall(r"\(([^)]*)\)", e)
    for form in forms:
        numbers = re.findall(r"0x[0-9a-f]+|\d+(?:\.\d+)?", form)
        if numbers and all(re.search(rf"(?<![\d.]){re.escape(n)}(?![\d])", t) for n in numbers):
            return True
    if re.findall(r"0x[0-9a-f]+|\d+(?:\.\d+)?", e):
        return False
    words = [w for w in re.findall(r"[a-z]+", e) if len(w) > 3]
    return all(w in t for w in words)


def score(q: dict, text: str, hits: list[dict]) -> dict:
    """Califica una respuesta: correcta (heurística), rechazo y citas válidas o inventadas."""
    from .answer import check_citations, is_refusal

    cites = check_citations(text, hits)
    return {
        "id": q["id"], "componente": q["componente"], "pregunta": q["pregunta"],
        "esperada": q["respuesta"], "en_pdf": q["respuesta"] is not None,
        "respuesta": text, "rechazo": is_refusal(text),
        "correcta": q["respuesta"] is not None and contains_expected(text, q["respuesta"]),
        "citas_validas": len(cites["validas"]), "citas_invalidas": cites["invalidas"],
    }


def run_answers(questions: list[dict], idx, generate, search_kwargs: dict, top_k: int = 5, pause: float = 0.0) -> list[dict]:
    """Responde cada pregunta con el modelo y guarda lo necesario para el reporte.

    pause: segundos de espera entre llamadas, para respetar los límites de un nivel gratuito.
    """
    import time

    from .search import search

    rows = []
    for n, q in enumerate(questions):
        if n and pause:
            time.sleep(pause)
        hits = search(q["pregunta"], idx, top_k=top_k, **search_kwargs)
        start = time.perf_counter()
        try:
            text, error = generate(q["pregunta"], hits), None
        except Exception as e:  # p. ej. 503 del servicio tras los reintentos: se anota y se sigue
            text, error = "", type(e).__name__
        rows.append({**score(q, text, hits), "segundos": time.perf_counter() - start, "error": error})
        if len(rows) >= 3 and all(r["error"] for r in rows[-3:]):  # cuota agotada: no seguir gastando reintentos
            break
    return rows


def answers_report(rows: list[dict], provider: str, model: str, today: datetime.date | None = None) -> str:
    today = today or datetime.date.today()
    errors = [r for r in rows if r.get("error")]
    rows = [r for r in rows if not r.get("error")]  # las métricas cuentan solo preguntas que el servicio respondió
    yes = [r for r in rows if r["en_pdf"]]
    no = [r for r in rows if not r["en_pdf"]]
    pct = lambda n, d: f"{n / d * 100:.0f} %" if d else "-"
    correct = sum(r["correcta"] for r in yes)
    cited_ok = sum(r["correcta"] and r["citas_validas"] > 0 and not r["citas_invalidas"] for r in yes)
    lines = [
        "# Evaluación de las respuestas",
        "",
        f"Fecha: {today.isoformat()} · modelo: `{provider}` / `{model}` · {len(rows)} preguntas respondidas"
        + (f", {len(errors)} sin respuesta del servicio ({', '.join(sorted({r['error'] for r in errors}))})." if errors else "."),
        "",
        "«Correcta» es una heurística: la respuesta menciona los números (o las palabras clave) de la respuesta esperada.",
        "",
        "| Métrica | Valor |",
        "|---|:---:|",
        f"| Respuestas correctas (preguntas con respuesta en el PDF) | {pct(correct, len(yes))} ({correct}/{len(yes)}) |",
        f"| Correctas y con al menos una cita válida, sin citas inventadas | {pct(cited_ok, len(yes))} ({cited_ok}/{len(yes)}) |",
        f"| Dijo «No lo encontré» cuando sí estaba | {pct(sum(r['rechazo'] for r in yes), len(yes))} |",
        f"| Dijo «No lo encontré» cuando no estaba (rechazo correcto) | {pct(sum(r['rechazo'] for r in no), len(no))} ({sum(r['rechazo'] for r in no)}/{len(no)}) |",
        f"| Respuestas con citas inventadas | {pct(sum(bool(r['citas_invalidas']) for r in rows), len(rows))} |",
        f"| Segundos por respuesta (promedio) | {sum(r['segundos'] for r in rows) / max(len(rows), 1):.1f} |",
        "",
        "## Respuestas que fallaron",
        "",
    ]
    bad = [r for r in rows if (r["en_pdf"] and not r["correcta"]) or (not r["en_pdf"] and not r["rechazo"]) or r["citas_invalidas"]]
    for r in bad:
        short = " ".join(r["respuesta"].split())[:200]
        lines.append(f"- `{r['id']}` {r['componente']}: {r['pregunta']} — esperado: {r['esperada'] or 'no encontrado'} — respondió: {short}")
    if not bad:
        lines.append("Ninguna.")
    if errors:
        lines += ["", "## Sin respuesta del servicio", "", ", ".join(f"`{r['id']}`" for r in errors)]
    return "\n".join(lines) + "\n"
