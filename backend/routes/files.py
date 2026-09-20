from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from typing import List, Optional
from pathlib import Path
from backend.services.storage_service import StorageService
from backend.config import UPLOADS_DIR
from backend.models import UploadResponse

router = APIRouter()

@router.post("/upload", response_model=UploadResponse)
@router.post("/api/upload", response_model=UploadResponse)
def upload_files(
    files: List[UploadFile] = File(...),
    task_id: Optional[str] = Form(None)
):
    if not task_id:
        task_id = StorageService.generate_task_id()

    saved_filenames = StorageService.save_uploaded_files(task_id, files)

    task_upload_dir = UPLOADS_DIR / task_id
    if task_upload_dir.exists():
        all_staged = sorted([p.name for p in task_upload_dir.iterdir() if p.is_file() and not p.name.startswith(".")])
    else:
        all_staged = saved_filenames

    return UploadResponse(
        task_id=task_id,
        uploaded_files=all_staged,
        message=f"Uploaded {len(saved_filenames)} file(s) successfully for task {task_id}"
    )

@router.get("/outputs/{task_id}/{filename}")
@router.get("/api/outputs/{task_id}/{filename}")
@router.get("/outputs/{filename}")
@router.get("/api/outputs/{filename}")
def download_output_file(filename: str, task_id: str = None):
    output_path = StorageService.get_output_file_path(filename, task_id=task_id)
    if not output_path.exists():
        fallback_path = StorageService.get_output_file_path(filename)
        if fallback_path.exists():
            output_path = fallback_path
        else:
            raise HTTPException(status_code=404, detail="Requested output file was not found.")


    ext = Path(filename).suffix.lower()
    media_types = {
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".pdf": "application/pdf",
        ".py": "text/plain",
        ".txt": "text/plain",
        ".json": "application/json"
    }
    media_type = media_types.get(ext, "application/octet-stream")

    return FileResponse(
        path=str(output_path),
        filename=filename,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-cache"
        }
    )
