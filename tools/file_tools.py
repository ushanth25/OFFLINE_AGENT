from pathlib import Path
from typing import Dict, Any, List
from backend.services.storage_service import StorageService
from backend.config import UPLOADS_DIR, OUTPUTS_DIR

class FileTools:
    @staticmethod
    def read_document(task_id: str, filename: str) -> Dict[str, Any]:
        file_path = StorageService.get_task_file_path(task_id, filename)
        if not file_path.exists():
            return {"error": f"File not found: {filename}"}
        
        ext = file_path.suffix.lower()
        if ext == ".pdf":
            from rag.parser import PDFParser
            pages = PDFParser.parse_pdf(file_path)
            return {"filename": filename, "pages": pages, "total_pages": len(pages)}
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            return {"filename": filename, "content": content, "total_pages": 1}

    @staticmethod
    def write_file(task_id: str, filename: str, content: str) -> Dict[str, Any]:
        """
        Creates or updates a file securely in the task's upload/workspace directory.
        Prevents path traversal.
        """
        try:
            task_upload_dir = UPLOADS_DIR / task_id
            task_upload_dir.mkdir(parents=True, exist_ok=True)
            
            # Prevent path traversal
            target_path = StorageService.validate_safe_path(filename, task_upload_dir)
            
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
                
            return {
                "success": True,
                "filename": filename,
                "size_bytes": target_path.stat().st_size,
                "message": f"File '{filename}' successfully written in task workspace."
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to write file: {str(e)}"
            }

    @staticmethod
    def list_files(task_id: str) -> List[str]:
        task_dir = UPLOADS_DIR / task_id
        if not task_dir.exists():
            return []
        return [f.name for f in task_dir.glob("*") if f.is_file()]

