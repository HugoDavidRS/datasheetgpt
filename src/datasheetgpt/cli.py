"""CLI: datasheetgpt download."""
import argparse
import json
import sys
import urllib.request

from . import PDF_DIR, SOURCES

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


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # consola de Windows
    p = argparse.ArgumentParser(prog="datasheetgpt")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("download", help="descarga los PDFs de data/sources.json").set_defaults(fn=cmd_download)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
