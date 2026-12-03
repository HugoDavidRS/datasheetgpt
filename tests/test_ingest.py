import pymupdf

from datasheetgpt import cli
from datasheetgpt.ingest import chunk_text, ingest_pdf, repeated_lines, strip_lines


def test_chunk_text_size_and_overlap():
    text = "".join(chr(65 + i % 26) for i in range(2000))
    chunks = chunk_text(text, size=800, overlap=150)
    assert all(len(c) <= 800 for c in chunks)
    assert chunks[0][-150:] == chunks[1][:150]
    assert "".join(c[:650] for c in chunks[:-1]) + chunks[-1] == text


def test_chunk_text_short_and_empty():
    assert chunk_text("  hola \n mundo ") == ["hola mundo"]
    assert chunk_text("   ") == []


def test_repeated_headers_are_removed_but_table_values_kept():
    pages = ["\n".join(["Bosch Sensortec | BME280 Data sheet", f"{n} | 60", f"Register {chr(64 + n) * 3} description", "25"])
             for n in range(1, 11)]
    pages[4] += "\nSDO to GND: 0x76"
    clean = strip_lines(pages[4], repeated_lines(pages))
    assert "Bosch Sensortec" not in clean
    assert "SDO to GND: 0x76" in clean and "Register EEE" in clean
    assert "25" in clean.splitlines()  # pocas letras: puede ser un valor de tabla, se conserva


def test_ingest_keeps_pages(tmp_path):
    pdf = tmp_path / "fake.pdf"
    doc = pymupdf.open()
    for n in (1, 2, 3):
        doc.new_page().insert_text((72, 72), f"PAGE{n} " + "x " * 50)
    doc.save(pdf)
    doc.close()

    chunks = ingest_pdf(pdf, "FAKE")
    assert [c["page"] for c in chunks] == [1, 2, 3]
    for c in chunks:
        assert f"PAGE{c['page']}" in c["text"]
        assert c["file"] == "fake.pdf" and c["component"] == "FAKE"


def test_download_rejects_non_pdf_and_continues(tmp_path, monkeypatch, capsys):
    (tmp_path / "bloqueo.html").write_text("<html>403</html>")
    (tmp_path / "bueno.bin").write_bytes(b"%PDF-1.7 prueba")
    monkeypatch.setattr(cli, "PDF_DIR", tmp_path / "pdfs")
    monkeypatch.setattr(cli, "load_sources", lambda: [  # file:// evita usar la red
        {"component": "A", "file": "a.pdf", "url": (tmp_path / "bloqueo.html").as_uri()},
        {"component": "B", "file": "b.pdf", "url": (tmp_path / "bueno.bin").as_uri()},
    ])
    assert cli.main(["download"]) == 1
    assert [p.name for p in (tmp_path / "pdfs").iterdir()] == ["b.pdf"]
    assert "Descarga manual de A" in capsys.readouterr().out
