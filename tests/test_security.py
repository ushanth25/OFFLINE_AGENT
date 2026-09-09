import pytest
from pathlib import Path
from backend.services.storage_service import StorageService

def test_safe_path_validation():
    base = Path("uploads/TASK-TEST")
    base.mkdir(parents=True, exist_ok=True)
    
    # Valid path
    p = StorageService.validate_safe_path("report.pdf", base)
    assert str(p).startswith(str(base.resolve()))

    # Traversal attempt
    with pytest.raises(Exception):
        StorageService.validate_safe_path("../../../Windows/System32", base)
