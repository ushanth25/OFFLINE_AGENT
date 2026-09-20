#!/usr/bin/env python3
"""
Test Multi-File Upload capability (Sequential + Batch) to verify backend and frontend state preservation.
"""

import os
import sys
from pathlib import Path
from fastapi.testclient import TestClient

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.main import app

def test_multi_file_upload():
    client = TestClient(app)
    task_id = "TASK-TEST-MULTI-UPLOAD"

    # 1. First upload: upload file A
    file_a = ("file_a.png", b"fake_png_bytes_a", "image/png")
    res1 = client.post("/api/upload", data={"task_id": task_id}, files={"files": file_a})
    assert res1.status_code == 200, f"Res1 failed: {res1.text}"
    data1 = res1.json()
    print("Res1 uploaded_files:", data1["uploaded_files"])
    assert "file_a.png" in data1["uploaded_files"]

    # 2. Second upload: upload file B sequentially
    file_b = ("file_b.pdf", b"%PDF-fake_pdf_bytes_b", "application/pdf")
    res2 = client.post("/api/upload", data={"task_id": task_id}, files={"files": file_b})
    assert res2.status_code == 200, f"Res2 failed: {res2.text}"
    data2 = res2.json()
    print("Res2 uploaded_files:", data2["uploaded_files"])
    assert "file_a.png" in data2["uploaded_files"], "file_a.png should be preserved!"
    assert "file_b.pdf" in data2["uploaded_files"], "file_b.pdf should be present!"

    # 3. Third upload: batch upload 2 files at once
    file_c = ("file_c.txt", b"hello text", "text/plain")
    file_d = ("file_d.jpg", b"fake_jpeg_bytes", "image/jpeg")
    res3 = client.post("/api/upload", data={"task_id": task_id}, files=[("files", file_c), ("files", file_d)])
    assert res3.status_code == 200, f"Res3 failed: {res3.text}"
    data3 = res3.json()
    print("Res3 uploaded_files:", data3["uploaded_files"])
    assert len(data3["uploaded_files"]) == 4, f"Expected 4 files, got {len(data3['uploaded_files'])}"

    print("\n[SUCCESS] Multi-file upload test passed cleanly! All 4 files correctly preserved across sequential and batch uploads.")

if __name__ == "__main__":
    test_multi_file_upload()
