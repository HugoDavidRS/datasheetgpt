from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PDF_DIR = DATA / "pdfs"
INDEX_DIR = DATA / "index"
SOURCES = DATA / "sources.json"
LATENCY_LOG = DATA / "logs" / "latencia.jsonl"
