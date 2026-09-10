import os
import uuid
import re
from pathlib import Path
from typing import List, Tuple
from fastapi import UploadFile, HTTPException
from backend.config import UPLOADS_DIR, OUTPUTS_DIR, ALLOWED_EXTENSIONS

class StorageService:
    @staticmethod
    def generate_task_id() -> str:
        unique_num = uuid.uuid4().hex[:6].upper()
        return f"TASK-2026-{unique_num}"

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        # Strip directory path separators and dangerous characters
        clean_name = Path(filename).name
        clean_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_name)
        return clean_name

    @staticmethod
    def validate_safe_path(requested_path: str | Path, base_dir: Path) -> Path:
        """
        Validates that requested_path stays strictly within base_dir.
        Rejects path traversal attempts like ../../, absolute system paths, sibling-prefix attacks, etc.
        """
        try:
            resolved_base = base_dir.resolve()
            # If requested_path is absolute, checking base_dir / requested_path resolves it
            target_path = (resolved_base / requested_path).resolve()
            
            # Check strict containment (prevents sibling-prefix attacks e.g. /app/workspace-secret vs /app/workspace)
            if hasattr(target_path, "is_relative_to"):
                if not target_path.is_relative_to(resolved_base):
                    raise ValueError("Path containment violation: Target path is outside base directory.")
            else:
                try:
                    target_path.relative_to(resolved_base)
                except ValueError:
                    raise ValueError("Path containment violation: Target path is outside base directory.")
                    
            return target_path
        except Exception as e:
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=400, detail=f"Invalid file path: Security violation. {str(e)}")

    @classmethod
    def save_uploaded_files(cls, task_id: str, files: List[UploadFile]) -> List[str]:
        task_upload_dir = UPLOADS_DIR / task_id
        task_upload_dir.mkdir(parents=True, exist_ok=True)
        saved_file_paths = []

        for file in files:
            clean_name = cls.sanitize_filename(file.filename)
            ext = Path(clean_name).suffix.lower()

            if ext not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail=f"File extension '{ext}' is not supported. Allowed: {ALLOWED_EXTENSIONS}"
                )

            target_path = cls.validate_safe_path(clean_name, task_upload_dir)

            with open(target_path, "wb") as f:
                content = file.file.read()
                f.write(content)

            saved_file_paths.append(clean_name)

        return saved_file_paths

    @classmethod
    def get_task_file_path(cls, task_id: str, filename: str) -> Path:
        task_upload_dir = UPLOADS_DIR / task_id
        target = cls.validate_safe_path(filename, task_upload_dir)
        if target.exists():
            return target

        # Transfer uploaded file from any existing task upload directory if a new task ID was created
        clean_name = Path(filename).name
        if UPLOADS_DIR.exists():
            for other_dir in sorted(UPLOADS_DIR.glob("TASK-*"), key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True):
                if other_dir != task_upload_dir:
                    candidate = other_dir / clean_name
                    if candidate.exists() and candidate.is_file():
                        task_upload_dir.mkdir(parents=True, exist_ok=True)
                        import shutil
                        shutil.copy2(candidate, target)
                        return target

        return target

    @classmethod
    def get_output_file_path(cls, filename: str, task_id: str = None) -> Path:
        if task_id:
            task_output_dir = OUTPUTS_DIR / task_id
            task_output_dir.mkdir(parents=True, exist_ok=True)
            return cls.validate_safe_path(filename, task_output_dir)
        return cls.validate_safe_path(filename, OUTPUTS_DIR)

