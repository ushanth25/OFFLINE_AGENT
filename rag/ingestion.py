import os
from pathlib import Path
from typing import List, Dict, Any
from rag.parser import PDFParser
from ocr.ocr_service import OCRService
from rag.chunker import TextChunker
from rag.embeddings import LocalEmbedder
from rag.vector_store import VectorStore
from backend.config import DOCUMENTS_DIR

class DocumentIngestionPipeline:
    def __init__(self, docs_dir: Path = DOCUMENTS_DIR):
        self.docs_dir = docs_dir
        self.vector_store = VectorStore()

    def ingest_directory(self) -> Dict[str, Any]:
        if not self.docs_dir.exists():
            return {"processed_files": 0, "total_chunks": 0}

        all_chunks = []
        files_processed = 0

        for file_path in sorted(self.docs_dir.glob("*")):
            if file_path.is_file() and not file_path.name.startswith("."):
                ext = file_path.suffix.lower()
                pages = []
                if ext == ".pdf":
                    pages = PDFParser.parse_pdf(file_path)
                    for p in pages:
                        if p.get("needs_ocr", False):
                            ocr_text = OCRService.process_pdf_page_ocr(file_path, p.get("page", 1))
                            if len(ocr_text) > len(p.get("text", "")):
                                p["text"] = ocr_text
                elif ext in [".txt", ".md", ".csv"]:
                    pages = PDFParser.parse_text_file(file_path)

                if pages:
                    file_chunks = TextChunker.chunk_parsed_pages(pages)
                    all_chunks.extend(file_chunks)
                    files_processed += 1

        if all_chunks:
            texts = [c["text"] for c in all_chunks]
            embeddings = LocalEmbedder.embed_texts(texts)
            self.vector_store.rebuild(all_chunks, embeddings)

        return {
            "processed_files": files_processed,
            "total_chunks": len(all_chunks)
        }
