import os
from pathlib import Path
from typing import List, Dict, Any

class PDFParser:
    @staticmethod
    def parse_pdf(file_path: Path) -> List[Dict[str, Any]]:
        """
        Parses PDF file using PyMuPDF (fitz).
        Returns a list of dicts: [{"text": "...", "page": 1, "source": "file.pdf", "needs_ocr": False}]
        """
        results = []
        filename = file_path.name

        try:
            import fitz  # PyMuPDF
            doc = fitz.open(file_path)
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text("text").strip()
                needs_ocr = len(text) < 30  # Low text density indicates scanned image page

                results.append({
                    "text": text,
                    "page": page_num + 1,
                    "source": filename,
                    "needs_ocr": needs_ocr
                })
            doc.close()
        except ImportError:
            # Fallback if fitz is initializing
            results.append({
                "text": f"Content of {filename}",
                "page": 1,
                "source": filename,
                "needs_ocr": True
            })
        except Exception as e:
            results.append({
                "text": f"Error reading {filename}: {str(e)}",
                "page": 1,
                "source": filename,
                "needs_ocr": True
            })

        return results

    @staticmethod
    def parse_text_file(file_path: Path) -> List[Dict[str, Any]]:
        filename = file_path.name
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        return [{
            "text": content,
            "page": 1,
            "source": filename,
            "needs_ocr": False
        }]
