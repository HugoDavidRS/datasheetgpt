"""PDF -> fragmentos de texto con archivo, componente y página."""
import re
from pathlib import Path

import pymupdf


def chunk_text(text: str, size: int = 800, overlap: int = 150) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    step = size - overlap
    return [text[i:i + size] for i in range(0, max(len(text) - overlap, 1), step)]


def ingest_pdf(path: Path, component: str, size: int = 800, overlap: int = 150) -> list[dict]:
    chunks = []
    with pymupdf.open(path) as doc:
        # Se trocea página por página para que cada fragmento conserve su número de página.
        for page_no, page in enumerate(doc, start=1):
            for i, text in enumerate(chunk_text(page.get_text(), size, overlap)):
                chunks.append({
                    "id": f"{path.name}:{page_no}:{i}",
                    "file": path.name,
                    "component": component,
                    "page": page_no,
                    "text": text,
                })
    return chunks


def ingest_all(pdf_dir: Path, sources: list[dict]) -> list[dict]:
    chunks = []
    for src in sources:
        path = pdf_dir / src["file"]
        if not path.exists():
            print(f"  (falta) {src['file']}: no se ingiere")
            continue
        part = ingest_pdf(path, src["component"])
        print(f"  {src['component']}: {len(part)} fragmentos")
        chunks += part
    return chunks
