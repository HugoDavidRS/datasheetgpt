"""Arma el prompt con los fragmentos recuperados y devuelve una respuesta citada."""
from . import llm

NOT_FOUND = "No lo encontré en el datasheet"

SYSTEM = (
    "You answer questions about electronic components using ONLY the datasheet excerpts provided. "
    "Cite every fact with the excerpt's tag exactly as given, e.g. [file.pdf p. 12]. "
    f'If the excerpts do not contain the answer, reply exactly: "{NOT_FOUND}".'
)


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


def answer(question: str, hits: list[dict]) -> str:
    provider = llm.get_client()
    if provider is None:
        return "LLM_PROVIDER=none: fragmentos citados\n\n" + format_hits(hits)
    client, model = provider
    text = llm.complete(client, model, SYSTEM, build_prompt(question, hits))
    return text + "\n\nFuentes:\n" + "\n".join(dict.fromkeys(citation(h) for h in hits))
