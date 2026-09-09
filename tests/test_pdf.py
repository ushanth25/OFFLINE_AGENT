from pathlib import Path
from rag.parser import PDFParser

def test_pdf_parsing_digital(tmp_path):
    pdf_file = Path("demo_files/inspection_report.pdf")
    if pdf_file.exists():
        pages = PDFParser.parse_pdf(pdf_file)
        assert len(pages) > 0
        assert "text" in pages[0]

def test_text_file_parsing(tmp_path):
    f = tmp_path / "sample.txt"
    f.write_text("Testing document parser")
    pages = PDFParser.parse_text_file(f)
    assert len(pages) == 1
    assert "Testing document parser" in pages[0]["text"]
