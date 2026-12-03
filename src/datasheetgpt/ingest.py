"""PDF -> fragmentos de texto con archivo, componente y página."""
import re
from collections import Counter
from pathlib import Path

import pymupdf


def chunk_text(text: str, size: int = 800, overlap: int = 150) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    step = size - overlap
    return [text[i:i + size] for i in range(0, max(len(text) - overlap, 1), step)]


def _key(line: str) -> str:
    return re.sub(r"\d+", "#", line.strip())


def repeated_lines(pages: list[str], min_share: float = 0.6, min_letters: int = 4, min_pages: int = 5) -> set[str]:
    """Encabezados y pies: líneas que se repiten (ignorando números) en la mayoría de las páginas.

    Las líneas con pocas letras se conservan: suelen ser valores de tablas, no encabezados.
    """
    if len(pages) < min_pages:  # en documentos cortos no hay forma fiable de distinguirlos
        return set()
    counts = Counter()
    for text in pages:
        counts.update({_key(l) for l in text.splitlines() if l.strip()})
    limit = min_share * len(pages)
    return {k for k, n in counts.items() if n >= limit and sum(ch.isalpha() for ch in k) >= min_letters}


def strip_lines(text: str, drop: set[str]) -> str:
    return "\n".join(l for l in text.splitlines() if _key(l) not in drop)


def ingest_pdf(path: Path, component: str, size: int = 800, overlap: int = 150, strip_headers: bool = False) -> list[dict]:
    with pymupdf.open(path) as doc:
        pages = [page.get_text() for page in doc]
    # Opcional: en la semana 3 quitar encabezados no mejoró la búsqueda (docs/resultados/semana-3.md).
    drop = repeated_lines(pages) if strip_headers else set()
    chunks = []
    # Se trocea página por página para que cada fragmento conserve su número de página.
    for page_no, text in enumerate(pages, start=1):
        for i, chunk in enumerate(chunk_text(strip_lines(text, drop), size, overlap)):
            chunks.append({
                "id": f"{path.name}:{page_no}:{i}",
                "file": path.name,
                "component": component,
                "page": page_no,
                "text": chunk,
            })
    return chunks


def ingest_all(pdf_dir: Path, sources: list[dict], size: int = 800, overlap: int = 150,
               strip_headers: bool = False) -> list[dict]:
    chunks = []
    for src in sources:
        path = pdf_dir / src["file"]
        if not path.exists():
            print(f"  (falta) {src['file']}: no se ingiere")
            continue
        part = ingest_pdf(path, src["component"], size, overlap, strip_headers)
        print(f"  {src['component']}: {len(part)} fragmentos")
        chunks += part
    return chunks
