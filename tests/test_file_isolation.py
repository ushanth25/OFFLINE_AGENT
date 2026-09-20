import pytest
from pathlib import Path
from fastapi import HTTPException
from backend.services.storage_service import StorageService
from backend.config import UPLOADS_DIR

def test_task_file_isolation_strict(tmp_path):
    task_a_id = "TASK-ISOLATION-A"
    task_b_id = "TASK-ISOLATION-B"

    task_a_dir = UPLOADS_DIR / task_a_id
    task_b_dir = UPLOADS_DIR / task_b_id
    task_a_dir.mkdir(parents=True, exist_ok=True)
    task_b_dir.mkdir(parents=True, exist_ok=True)

    # Create file in Task A
    secret_file_a = task_a_dir / "secret_report.txt"
    secret_file_a.write_text("Secret Data for Task A Only", encoding="utf-8")

    # Verify Task A can get its own file path
    path_a = StorageService.get_task_file_path(task_a_id, "secret_report.txt")
    assert path_a.exists()
    assert path_a.read_text(encoding="utf-8") == "Secret Data for Task A Only"

    # Verify Task B CANNOT get Task A's file
    path_b = StorageService.get_task_file_path(task_b_id, "secret_report.txt")
    assert not path_b.exists()
    assert str(task_a_id) not in str(path_b)
    assert str(task_b_id) in str(path_b)

def test_path_traversal_prevention():
    base_dir = UPLOADS_DIR / "TASK-TEST-SECURITY"
    base_dir.mkdir(parents=True, exist_ok=True)

    # 1. Reject relative path traversal escape (../)
    with pytest.raises(HTTPException) as exc_info_1:
        StorageService.validate_safe_path("../other_task/secret.txt", base_dir)
    assert exc_info_1.value.status_code == 400
    assert "Security violation" in exc_info_1.value.detail

    # 2. Reject absolute system path escape
    with pytest.raises(HTTPException) as exc_info_2:
        StorageService.validate_safe_path("C:/Windows/System32/cmd.exe", base_dir)
    assert exc_info_2.value.status_code == 400

    # 3. Reject sibling prefix attack
    with pytest.raises(HTTPException) as exc_info_3:
        StorageService.validate_safe_path("../" + base_dir.name + "-secret/data.txt", base_dir)
    assert exc_info_3.value.status_code == 400
