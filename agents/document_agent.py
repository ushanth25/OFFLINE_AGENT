from pathlib import Path
from typing import List, Dict, Any
from agents.base_agent import BaseAgent
from tools.registry import ToolRegistry
from backend.services.storage_service import StorageService

class DocumentAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Document Agent",
            description="Analyzes PDF, text, and report documents using local extraction and RAG tools."
        )

    def execute(self, task_id: str, prompt: str, file_names: List[str]) -> Dict[str, Any]:
        extracted_texts = []
        for fname in file_names:
            ext = Path(fname).suffix.lower()
            if ext in [".pdf", ".txt", ".docx"]:
                file_path = StorageService.get_task_file_path(task_id, fname)
                res = ToolRegistry.execute_tool("extract_text", file_path=file_path)
                extracted_texts.append(res.get("text", ""))

        full_doc_text = "\n\n".join(extracted_texts)
        rag_results = ToolRegistry.execute_tool("search_knowledge", query=prompt, top_k=5)

        return {
            "agent": self.name,
            "document_text": full_doc_text,
            "rag_results": rag_results
        }
