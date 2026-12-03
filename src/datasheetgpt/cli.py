"""CLI: datasheetgpt download | ingest | ask "pregunta" | eval."""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

from . import INDEX_DIR, PDF_DIR, ROOT, SOURCES

EVAL_FILE = ROOT / "eval" / "preguntas.jsonl"

USER_AGENT = "DatasheetGPT/0.1 (datasheet downloader)"


def load_sources() -> list[dict]:
    return json.loads(SOURCES.read_text(encoding="utf-8"))


def cmd_download(_args) -> int:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    failed = []
    for src in load_sources():
        dest = PDF_DIR / src["file"]
        if dest.exists():
            print(f"  ya existe  {src['file']}")
            continue
        try:
            req = urllib.request.Request(src["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
            if not data.startswith(b"%PDF"):
                raise ValueError("la respuesta no es un PDF")
            dest.write_bytes(data)
            print(f"  ok         {src['file']} ({len(data) // 1024} KB)")
        except Exception as e:  # una descarga fallida no detiene las demás
            failed.append(src)
            print(f"  FALLÓ      {src['component']}: {e}")
    for src in failed:
        print(f"\nDescarga manual de {src['component']}:\n  {src['url']}\n  -> guárdalo como {PDF_DIR / src['file']}")
    return 1 if failed else 0


def cmd_ingest(args) -> int:
    import time

    from .index import update

    t0 = time.perf_counter()
    params = {"size": args.size, "overlap": args.overlap, "strip_headers": args.quitar_encabezados}
    s = update(load_sources(), PDF_DIR, INDEX_DIR, params, full=args.completo)
    if not s["reutilizados"] and not s["procesados"]:
        print("No hay PDFs en data/pdfs/. Corre primero: datasheetgpt download")
        return 1
    for name in s["quitados"]:
        print(f"  quitado      {name}")
    print(f"\n{len(s['procesados'])} procesados, {len(s['reutilizados'])} sin cambios, {len(s['quitados'])} quitados "
          f"en {time.perf_counter() - t0:.0f} s. Índice en {INDEX_DIR}")
    return 0


def cmd_ask(args) -> int:
    from .answer import answer
    from .index import Index
    from .search import Reranker, search

    reranker = None if args.sin_rerank else Reranker()
    if args.agente:
        return ask_agent(args.question, Index(INDEX_DIR), reranker)
    hits = search(args.question, Index(INDEX_DIR), top_k=args.k, filter_component=True, reranker=reranker)
    print(answer(args.question, hits))
    return 0


def ask_agent(question: str, idx, reranker) -> int:
    from . import agent, llm
    from .answer import INJECTION_NOTICE, check_citations, looks_like_injection

    provider = llm.get_client()
    if provider is None:
        print("--agente necesita un modelo: LLM_PROVIDER=ollama o gemini en .env")
        return 1
    if looks_like_injection(question):
        print(INJECTION_NOTICE)
        return 1
    out = agent.run(question, idx, *provider, reranker,
                    on_step=lambda name, a: print(f"  → {name}({', '.join(f'{k}={v!r}' for k, v in a.items())})", flush=True))
    cites = check_citations(out["answer"], out["hits"])
    print("\n" + out["answer"])
    if cites["validas"]:
        print("\nFuentes:\n" + "\n".join(cites["validas"]))
    if cites["invalidas"]:
        print("\nAviso: estas citas no corresponden a ningún fragmento consultado: " + ", ".join(cites["invalidas"]))
    return 0


def cmd_eval(args) -> int:
    from .evaluate import load_questions, report, run, validate, verify_pages
    from .index import Index

    questions = load_questions(EVAL_FILE)
    errors = validate(questions, {s["file"] for s in load_sources()})
    if errors:
        print("\n".join(errors))
        return 1
    problems = verify_pages(questions, PDF_DIR)
    for p in problems:
        print(f"  aviso: {p}")
    present = {p.name for p in PDF_DIR.glob("*.pdf")}
    questions = [q for q in questions if q["archivo"] in present]  # solo los datasheets indexados
    md = report(questions, run(questions, Index(INDEX_DIR)))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    print(md)
    print(f"Guardado en {args.out}")
    return 0


def cmd_eval_answers(args) -> int:
    import os

    from .answer import generate
    from .evaluate import answers_report, load_questions, run_answers
    from .index import Index
    from .llm import get_client
    from .search import Reranker

    provider = get_client()  # sale con un mensaje claro si falta configuración
    if provider is None:
        print("eval-respuestas necesita un modelo: pon LLM_PROVIDER=ollama o gemini en .env")
        return 1
    present = {p.name for p in PDF_DIR.glob("*.pdf")}
    questions = [q for q in load_questions(EVAL_FILE) if q["archivo"] in present][: args.limite]
    kwargs = {"mode": "hibrida", "filter_component": True, "reranker": Reranker()}
    pause = args.pausa if args.pausa is not None else (6.0 if os.getenv("LLM_PROVIDER") == "gemini" else 0.0)
    print(f"Respondiendo {len(questions)} preguntas con {provider[1]} (pausa de {pause:g} s entre llamadas)...", flush=True)
    # Las respuestas crudas se guardan en .jsonl: otra corrida con el mismo modelo solo pide las que faltan
    # (útil cuando la cuota diaria se acaba a media evaluación).
    raw = args.out.with_suffix(".jsonl")
    done = {}
    if raw.exists():
        for line in raw.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("modelo") == provider[1] and not r.get("error"):
                done[r["id"]] = r
    if done:  # se vuelven a calificar con la heurística y la verificación de citas actuales (sin llamar al modelo)
        from .evaluate import score
        from .search import search

        idx = Index(INDEX_DIR)
        for q in questions:
            if q["id"] in done:
                hits = search(q["pregunta"], idx, top_k=5, **kwargs)
                done[q["id"]].update(score(q, done[q["id"]]["respuesta"], hits))
    todo = [q for q in questions if q["id"] not in done]
    print(f"{len(done)} ya respondidas con este modelo; faltan {len(todo)}.", flush=True)
    for r in run_answers(todo, Index(INDEX_DIR), generate, kwargs, pause=pause) if todo else []:
        done[r["id"]] = {**r, "modelo": provider[1]}
    rows = [done.get(q["id"]) or {"id": q["id"], "error": "pendiente"} for q in questions]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    raw.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows if not r.get("error")), encoding="utf-8")
    md = answers_report(rows, os.getenv("LLM_PROVIDER", "none"), provider[1])
    args.out.write_text(md, encoding="utf-8")
    print(md)
    print(f"Guardado en {args.out}")
    return 0


def cmd_web(args) -> int:
    try:
        from .web import serve
    except ImportError:
        print('Falta FastAPI: pip install -e ".[web]"')
        return 1
    print(f"Abre http://127.0.0.1:{args.port} en tu navegador (Ctrl+C para salir)")
    serve(port=args.port)
    return 0


SUFFIX = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6}


def parse_value(text: str) -> float:
    """Acepta 4.7k, 20m (mili), 10u o 1M, como se escriben en un esquemático."""
    if text[-1:] in SUFFIX:
        return float(text[:-1]) * SUFFIX[text[-1]]
    return float(text)


def cmd_calc(args) -> int:
    from . import tools

    fn = {"ohm": tools.ohm, "divisor": tools.divider, "led": tools.led_resistor}[args.tipo]
    try:
        kwargs = {k: parse_value(v) for k, v in (pair.split("=", 1) for pair in args.valores)}
        out = fn(**kwargs)
    except (ValueError, TypeError) as e:
        print(f"Error: {e}. Ejemplos: calc ohm v=5 r=220 | calc divisor vin=12 r1=10k r2=4.7k | calc led vs=5 vf=2 i=20m")
        return 1
    for k, v in out.items():
        print(f"  {k:<6} {v:.6g}")
    return 0


def cmd_register(args) -> int:
    from .tools import decode_register

    try:
        out = decode_register(args.componente, args.registro, int(args.valor, 0))
    except ValueError as e:
        print(f"Error: {e}")
        return 1
    print(f"{out['componente']} {out['registro']} ({out['nombre']}) = {out['valor']} = 0b{out['binario']}  {out['cita']}\n")
    for f in out["campos"]:
        print(f"  {f['campo']:<9}{f['bits']:<8}{f['valor']:<6}{f['significado']:<26}{f['cita']}")
    return 0


def cmd_compare(args) -> int:
    from .answer import citation
    from .index import Index
    from .search import Reranker
    from .tools import compare

    reranker = None if args.sin_rerank else Reranker()
    for row in compare(args.question, args.componentes, Index(INDEX_DIR), reranker):
        hit = row["hit"]
        print(f"\n{row['componente']}: " + (f"{citation(hit)}\n   {hit['text'][:400]}" if hit else "no está en el índice"))
    return 0


def latency_summary(rows: list[dict]) -> str:
    """Mediana y p95 de total_ms por resultado y si la búsqueda vino de la caché."""
    groups: dict[tuple, list[int]] = {}
    for r in rows:
        groups.setdefault((r["resultado"], "caché" if r["cache_busqueda"] else "sin caché"), []).append(r["total_ms"])
    lines = [f"{'resultado':<14}{'búsqueda':<11}{'n':>5}{'mediana ms':>12}{'p95 ms':>9}"]
    for (res, cache), ms in sorted(groups.items()):
        ms.sort()
        lines.append(f"{res:<14}{cache:<11}{len(ms):>5}{ms[len(ms) // 2]:>12}{ms[min(len(ms) - 1, int(len(ms) * 0.95))]:>9}")
    return "\n".join(lines)


def cmd_latency(_args) -> int:
    from . import LATENCY_LOG

    if not LATENCY_LOG.exists():
        print(f"Aún no hay registro en {LATENCY_LOG}: usa la interfaz web primero")
        return 1
    rows = [json.loads(l) for l in LATENCY_LOG.read_text(encoding="utf-8").splitlines() if l.strip()]
    print(latency_summary(rows))
    return 0


def main(argv=None) -> int:
    load_dotenv(ROOT / ".env")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # consola de Windows
    p = argparse.ArgumentParser(prog="datasheetgpt")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("download", help="descarga los PDFs de data/sources.json").set_defaults(fn=cmd_download)
    ing = sub.add_parser("ingest", help="extrae, trocea e indexa los PDFs")
    ing.add_argument("--size", type=int, default=800, help="caracteres por fragmento")
    ing.add_argument("--overlap", type=int, default=150, help="caracteres de solapamiento")
    ing.add_argument("--quitar-encabezados", action="store_true", help="quita encabezados y pies repetidos (experimental)")
    ing.add_argument("--completo", action="store_true", help="rehace todo el índice aunque los PDFs no hayan cambiado")
    ing.set_defaults(fn=cmd_ingest)
    ask = sub.add_parser("ask", help="pregunta sobre los datasheets")
    ask.add_argument("question")
    ask.add_argument("-k", type=int, default=5, help="fragmentos a recuperar")
    ask.add_argument("--sin-rerank", action="store_true", help="más rápido: omite el reranker (menos preciso)")
    ask.add_argument("--agente", action="store_true", help="el modelo elige herramientas: búsqueda, comparador, registros, calculadora")
    ask.set_defaults(fn=cmd_ask)
    ev = sub.add_parser("eval", help="mide recall@1, recall@5 y MRR de la búsqueda")
    ev.add_argument("--out", type=Path, default=ROOT / "docs" / "resultados" / "eval.md")
    ev.set_defaults(fn=cmd_eval)
    er = sub.add_parser("eval-respuestas", help="evalúa las respuestas del modelo (necesita Ollama o Gemini)")
    er.add_argument("--out", type=Path, default=ROOT / "docs" / "resultados" / "respuestas.md")
    er.add_argument("--limite", type=int, default=None, help="solo las primeras N preguntas (útil con límites de cuota)")
    er.add_argument("--pausa", type=float, default=None, help="segundos entre llamadas (por defecto 6 con Gemini, 0 con Ollama)")
    er.set_defaults(fn=cmd_eval_answers)
    ca = sub.add_parser("calc", help="calculadora: ohm, divisor de voltaje o resistencia para LED")
    ca.add_argument("tipo", choices=["ohm", "divisor", "led"])
    ca.add_argument("valores", nargs="+", help="nombre=valor, p. ej. v=5 r=220 o r1=10k")
    ca.set_defaults(fn=cmd_calc)
    rg = sub.add_parser("registro", help="decodifica un registro campo por campo (BME280, INA219)")
    rg.add_argument("componente")
    rg.add_argument("registro", help="dirección, p. ej. 0xF4")
    rg.add_argument("valor", help="valor leído: 0x37, 55 o 0b00110111")
    rg.set_defaults(fn=cmd_register)
    co = sub.add_parser("comparar", help="la misma pregunta en el datasheet de cada componente")
    co.add_argument("question")
    co.add_argument("componentes", nargs="+")
    co.add_argument("--sin-rerank", action="store_true")
    co.set_defaults(fn=cmd_compare)
    sub.add_parser("latencia", help="resumen de tiempos de la interfaz web (data/logs/latencia.jsonl)").set_defaults(fn=cmd_latency)
    web = sub.add_parser("web", help="interfaz web local en http://127.0.0.1:8000")
    web.add_argument("--port", type=int, default=8000)
    web.set_defaults(fn=cmd_web)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
