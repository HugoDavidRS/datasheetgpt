"""Arma el prompt con los fragmentos recuperados, genera la respuesta y revisa sus citas."""
import re

from . import llm

NOT_FOUND = "No lo encontré en el datasheet"

SYSTEM = (
    "You answer questions about electronic components using ONLY the datasheet excerpts provided. "
    "Cite every fact with the excerpt's tag exactly as given, e.g. [file.pdf p. 12]. "
    f'If the excerpts do not contain the answer, reply exactly: "{NOT_FOUND}".'
)

CITE_RE = re.compile(r"\[([^\[\]]+?\.pdf) p\. (\d+)\]", re.I)


def citation(hit: dict) -> str:
    return f"[{hit['file']} p. {hit['page']}]"


def build_prompt(question: str, hits: list[dict]) -> str:
    excerpts = "\n\n".join(f"{citation(h)} ({h['component']})\n{h['text']}" for h in hits)
    return f"Excerpts:\n\n{excerpts}\n\nQuestion: {question}"


def format_hits(hits: list[dict]) -> str:
    return "\n\n".join(
        f"{n}. {citation(h)} {h['component']} (score={h['score']:.4f})\n   {h['text']}"
        for n, h in enumerate(hits, start=1)
    )


def check_citations(text: str, hits: list[dict]) -> dict:
    """Separa las citas del texto en válidas (son de un fragmento recuperado) e inválidas (inventadas)."""
    given = {(h["file"].lower(), int(h["page"])) for h in hits}
    found = list(dict.fromkeys((f, int(p)) for f, p in CITE_RE.findall(text)))
    return {
        "validas": [f"[{f} p. {p}]" for f, p in found if (f.lower(), p) in given],
        "invalidas": [f"[{f} p. {p}]" for f, p in found if (f.lower(), p) not in given],
    }


def is_refusal(text: str) -> bool:
    return NOT_FOUND.lower() in text.lower()


def generate(question: str, hits: list[dict]) -> str:
    """Respuesta cruda del modelo; requiere LLM_PROVIDER distinto de none."""
    provider = llm.get_client()
    if provider is None:
        raise SystemExit("Esta acción necesita un modelo: LLM_PROVIDER=ollama o gemini en .env")
    client, model = provider
    return llm.complete(client, model, SYSTEM, build_prompt(question, hits))


def answer(question: str, hits: list[dict]) -> str:
    if llm.get_client() is None:
        return "LLM_PROVIDER=none: fragmentos citados\n\n" + format_hits(hits)
    text = generate(question, hits)
    cites = check_citations(text, hits)
    out = text
    if cites["validas"]:
        out += "\n\nFuentes:\n" + "\n".join(cites["validas"])
    if cites["invalidas"]:
        out += "\n\nAviso: estas citas no corresponden a ningún fragmento recuperado: " + ", ".join(cites["invalidas"])
    return out
