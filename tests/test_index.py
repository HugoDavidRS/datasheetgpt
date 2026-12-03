import json

import numpy as np
import pymupdf

from datasheetgpt.index import update

PARAMS = {"size": 800, "overlap": 150, "strip_headers": False}


def make_pdf(path, *pages):
    doc = pymupdf.open()
    for text in pages:
        doc.new_page().insert_text((72, 72), text)
    doc.save(path)


class FakeEmbed:
    """Cuenta los textos que se mandan a embeber; el vector es la longitud del texto."""

    def __init__(self):
        self.texts = []

    def __call__(self, texts):
        self.texts += texts
        return np.array([[len(t), 1.0] for t in texts], dtype=np.float32)


def run(tmp_path, sources, **kw):
    embed = FakeEmbed()
    summary = update(sources, tmp_path / "pdfs", tmp_path / "index", kw.pop("params", PARAMS), embed=embed, log=lambda *_: None, **kw)
    return summary, embed


def load(tmp_path):
    chunks = json.loads((tmp_path / "index" / "chunks.json").read_text(encoding="utf-8"))
    return chunks, np.load(tmp_path / "index" / "embeddings.npy")


def test_only_new_or_changed_pdfs_are_embedded(tmp_path):
    (tmp_path / "pdfs").mkdir()
    make_pdf(tmp_path / "pdfs" / "a.pdf", "alpha page one", "alpha page two")
    make_pdf(tmp_path / "pdfs" / "b.pdf", "bravo")
    sources = [{"component": "A", "file": "a.pdf"}, {"component": "B", "file": "b.pdf"}]

    s, embed = run(tmp_path, sources)
    assert s["procesados"] == ["a.pdf", "b.pdf"] and len(embed.texts) == 3

    s, embed = run(tmp_path, sources)  # nada cambió: no se embebe nada
    assert s["reutilizados"] == ["a.pdf", "b.pdf"] and embed.texts == []

    make_pdf(tmp_path / "pdfs" / "b.pdf", "bravo changed")
    make_pdf(tmp_path / "pdfs" / "c.pdf", "charlie")
    s, embed = run(tmp_path, sources + [{"component": "C", "file": "c.pdf"}])
    assert s == {"reutilizados": ["a.pdf"], "procesados": ["b.pdf", "c.pdf"], "quitados": []}
    assert embed.texts == ["bravo changed", "charlie"]

    chunks, emb = load(tmp_path)
    assert [c["file"] for c in chunks] == ["a.pdf", "a.pdf", "b.pdf", "c.pdf"]
    assert [int(e[0]) for e in emb] == [len(c["text"]) for c in chunks]  # filas alineadas con fragmentos

    s, _ = run(tmp_path, [sources[0]])  # quitar un componente de sources
    assert s["quitados"] == ["b.pdf", "c.pdf"] and [c["file"] for c in load(tmp_path)[0]] == ["a.pdf", "a.pdf"]


def test_changed_params_or_full_rebuild_everything(tmp_path):
    (tmp_path / "pdfs").mkdir()
    make_pdf(tmp_path / "pdfs" / "a.pdf", "alpha")
    sources = [{"component": "A", "file": "a.pdf"}]
    run(tmp_path, sources)
    s, _ = run(tmp_path, sources, params={**PARAMS, "size": 500})
    assert s["procesados"] == ["a.pdf"]
    s, _ = run(tmp_path, sources, params={**PARAMS, "size": 500}, full=True)
    assert s["procesados"] == ["a.pdf"]
    s, _ = run(tmp_path, [{"component": "Otro", "file": "a.pdf"}], params={**PARAMS, "size": 500})
    assert s["procesados"] == ["a.pdf"]  # cambiar el componente también reprocesa


def test_missing_manifest_means_full_rebuild(tmp_path):
    (tmp_path / "pdfs").mkdir()
    make_pdf(tmp_path / "pdfs" / "a.pdf", "alpha")
    sources = [{"component": "A", "file": "a.pdf"}]
    run(tmp_path, sources)
    (tmp_path / "index" / "manifest.json").unlink()  # p. ej. una corrida que se cortó a medias
    s, _ = run(tmp_path, sources)
    assert s["procesados"] == ["a.pdf"]
