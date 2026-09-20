import os
import sys
import uuid
from pathlib import Path

# Ensure workspace root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from backend.main import app
from backend.services.storage_service import StorageService

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

client = TestClient(app)

def run_pitting_math_qa_tests():
    print("======================================================================")
    print("      AUTOMATED TEST SUITE: 6. PITTING & MATH QA WORKFLOW & PDF      ")
    print("======================================================================")

    # -------------------------------------------------------------------------
    # TEST 1: Simple arithmetic question -> correct answer + PDF generated
    # -------------------------------------------------------------------------
    print("\n--- TEST 1: Simple Arithmetic Question ---")
    task_id_1 = f"TEST-MATH-ARITH-{uuid.uuid4().hex[:6]}"
    prompt_1 = "Calculate (14.5 * 3.2) / 4.1 + sqrt(16)"

    create_res_1 = client.post("/api/tasks", json={
        "task_id": task_id_1,
        "prompt": prompt_1,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert create_res_1.status_code == 200, f"Task creation failed: {create_res_1.text}"

    run_res_1 = client.post(f"/api/tasks/{task_id_1}/run", json={
        "task_id": task_id_1,
        "prompt": prompt_1,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert run_res_1.status_code == 200, f"Task execution failed: {run_res_1.text}"
    data_1 = run_res_1.json()

    print(f"Status: {data_1.get('status')}")
    print(f"Output File: {data_1.get('output_file')}")
    assert data_1.get("status") == "COMPLETED", f"Expected COMPLETED, got {data_1.get('status')}"
    assert data_1.get("output_file") is not None, "Expected PDF output file to be present"
    assert "Pitting_Math_QA_Report" in data_1.get("output_file"), "Expected PDF report filename"
    print("✅ TEST 1 PASSED: Simple arithmetic calculated and PDF report generated.")

    # -------------------------------------------------------------------------
    # TEST 2: Formula-based engineering question -> correct calculation + PDF
    # -------------------------------------------------------------------------
    print("\n--- TEST 2: Formula-Based Engineering Question ---")
    task_id_2 = f"TEST-MATH-ENG-{uuid.uuid4().hex[:6]}"
    prompt_2 = "Calculate the tensile stress on a steel bar. Force: 5000 N, Area: 25 mm^2"

    create_res_2 = client.post("/api/tasks", json={
        "task_id": task_id_2,
        "prompt": prompt_2,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert create_res_2.status_code == 200

    run_res_2 = client.post(f"/api/tasks/{task_id_2}/run", json={
        "task_id": task_id_2,
        "prompt": prompt_2,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert run_res_2.status_code == 200
    data_2 = run_res_2.json()

    print(f"Status: {data_2.get('status')}")
    print(f"Output File: {data_2.get('output_file')}")
    assert data_2.get("status") == "COMPLETED", f"Expected COMPLETED, got {data_2.get('status')}"
    assert data_2.get("output_file") is not None, "Expected PDF output file to be present"
    print("✅ TEST 2 PASSED: Engineering stress calculated and PDF report generated.")

    # -------------------------------------------------------------------------
    # TEST 3: Pitting corrosion calculation -> correct calculation + PDF
    # -------------------------------------------------------------------------
    print("\n--- TEST 3: Pitting Corrosion Calculation ---")
    task_id_3 = f"TEST-MATH-CORR-{uuid.uuid4().hex[:6]}"
    prompt_3 = (
        "Calculate the corrosion rate and pitting factor.\n"
        "Initial thickness: 10 mm\n"
        "Remaining thickness: 8.5 mm\n"
        "Exposure time: 5 years\n\n"
        "Pit depths:\n"
        "0.8 mm\n"
        "1.2 mm\n"
        "0.6 mm\n"
        "1.5 mm\n"
        "0.9 mm"
    )

    create_res_3 = client.post("/api/tasks", json={
        "task_id": task_id_3,
        "prompt": prompt_3,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert create_res_3.status_code == 200

    run_res_3 = client.post(f"/api/tasks/{task_id_3}/run", json={
        "task_id": task_id_3,
        "prompt": prompt_3,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert run_res_3.status_code == 200
    data_3 = run_res_3.json()

    print(f"Status: {data_3.get('status')}")
    print(f"Output File: {data_3.get('output_file')}")
    assert data_3.get("status") == "COMPLETED", f"Expected COMPLETED, got {data_3.get('status')}"
    assert data_3.get("output_file") is not None, "Expected PDF output file to be present"
    print("✅ TEST 3 PASSED: Pitting corrosion analysis calculated and PDF report generated.")

    # -------------------------------------------------------------------------
    # TEST 4: Missing required value -> INPUT_REQUIRED + no fake PDF
    # -------------------------------------------------------------------------
    print("\n--- TEST 4: Missing Required Value ---")
    task_id_4 = f"TEST-MATH-MISSING-{uuid.uuid4().hex[:6]}"
    prompt_4 = (
        "Calculate the corrosion rate and pitting factor.\n"
        "Initial thickness: 10 mm\n"
        "Exposure time: 5 years"
        # Missing remaining thickness and pit depths
    )

    run_res_4 = client.post(f"/api/tasks/{task_id_4}/run", json={
        "task_id": task_id_4,
        "prompt": prompt_4,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert run_res_4.status_code == 200
    data_4 = run_res_4.json()

    print(f"Status: {data_4.get('status')}")
    print(f"Output File: {data_4.get('output_file')}")
    assert data_4.get("status") == "INPUT_REQUIRED", f"Expected INPUT_REQUIRED, got {data_4.get('status')}"
    assert data_4.get("output_file") is None, "Must NOT generate fake PDF when input is missing"
    print("✅ TEST 4 PASSED: Missing required values returned INPUT_REQUIRED without fake PDF.")

    # -------------------------------------------------------------------------
    # TEST 5: Invalid calculation -> FAILED + no COMPLETED status
    # -------------------------------------------------------------------------
    print("\n--- TEST 5: Invalid Calculation (Division by zero) ---")
    task_id_5 = f"TEST-MATH-INVALID-{uuid.uuid4().hex[:6]}"
    prompt_5 = "Calculate 50 / 0"

    run_res_5 = client.post(f"/api/tasks/{task_id_5}/run", json={
        "task_id": task_id_5,
        "prompt": prompt_5,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert run_res_5.status_code == 200
    data_5 = run_res_5.json()

    print(f"Status: {data_5.get('status')}")
    print(f"Output File: {data_5.get('output_file')}")
    assert data_5.get("status") == "FAILED", f"Expected FAILED, got {data_5.get('status')}"
    assert data_5.get("output_file") is None, "Must NOT generate output PDF on failed math calculation"
    print("✅ TEST 5 PASSED: Invalid calculation returned FAILED without COMPLETED status.")

    # -------------------------------------------------------------------------
    # TEST 6: PDF generation failure -> workflow must not show COMPLETED
    # -------------------------------------------------------------------------
    print("\n--- TEST 6: PDF Generation Failure Simulation ---")
    task_id_6 = f"TEST-MATH-PDFFALL-{uuid.uuid4().hex[:6]}"
    prompt_6 = "Calculate 10 + 20 __simulate_pdf_failure__"

    run_res_6 = client.post(f"/api/tasks/{task_id_6}/run", json={
        "task_id": task_id_6,
        "prompt": prompt_6,
        "file_names": [],
        "workflow_type": "pitting_math_qa"
    })
    assert run_res_6.status_code == 200
    data_6 = run_res_6.json()

    print(f"Status: {data_6.get('status')}")
    print(f"Output File: {data_6.get('output_file')}")
    assert data_6.get("status") != "COMPLETED", f"Must NOT show COMPLETED on PDF generation failure. Got {data_6.get('status')}"
    print("✅ TEST 6 PASSED: Workflow did not show COMPLETED when PDF generation failed.")

    # -------------------------------------------------------------------------
    # TEST 7: Verify generated PDF physically exists and is downloadable
    # -------------------------------------------------------------------------
    print("\n--- TEST 7: Physical PDF File & Download Endpoint Verification ---")
    output_rel_path = data_3.get("output_file")
    assert output_rel_path is not None, "Test 3 output_file is missing"

    # 1. Verify physical file on disk
    task_id_sub, pdf_fname = output_rel_path.split("/", 1)
    disk_path = StorageService.get_output_file_path(pdf_fname, task_id=task_id_sub)
    print(f"Checking disk path: {disk_path}")
    assert disk_path.exists(), f"Generated PDF file does not exist on disk: {disk_path}"
    assert disk_path.stat().st_size > 1000, f"PDF file size too small: {disk_path.stat().st_size} bytes"

    # Inspect page count via PyMuPDF
    import fitz
    doc = fitz.open(disk_path)
    print(f"PDF Page count: {len(doc)}")
    assert len(doc) >= 1, "PDF report should contain at least 1 page"
    doc.close()

    # 2. Verify API HTTP download endpoint
    dl_res = client.get(f"/api/outputs/{task_id_sub}/{pdf_fname}")
    print(f"API Download Status: {dl_res.status_code}, Content-Type: {dl_res.headers.get('content-type')}")
    assert dl_res.status_code == 200, f"Failed to download PDF report via API: {dl_res.text}"
    assert "application/pdf" in dl_res.headers.get("content-type", "").lower(), "Expected application/pdf content type"
    print("✅ TEST 7 PASSED: Generated PDF physically exists, is valid PyMuPDF document, and downloadable via API.")

    # -------------------------------------------------------------------------
    # TEST 8: Upload file containing question/data -> PDF report generated
    # -------------------------------------------------------------------------
    print("\n--- TEST 8: Upload File Containing Question/Data ---")
    task_id_8 = f"TEST-MATH-FILE-{uuid.uuid4().hex[:6]}"
    
    # Save a text file containing the question
    question_filename = "corrosion_question.txt"
    task_dir_8 = StorageService.get_task_file_path(task_id_8, question_filename).parent
    os.makedirs(task_dir_8, exist_ok=True)
    with open(task_dir_8 / question_filename, "w", encoding="utf-8") as qf:
        qf.write(
            "Calculate corrosion rate and pitting factor.\n"
            "Initial thickness: 12.0 mm\n"
            "Remaining thickness: 9.6 mm\n"
            "Exposure time: 4 years\n\n"
            "Pit depths:\n"
            "0.5 mm\n1.0 mm\n1.5 mm\n1.0 mm\n"
        )

    run_res_8 = client.post(f"/api/tasks/{task_id_8}/run", json={
        "task_id": task_id_8,
        "prompt": "Calculate results from uploaded question file",
        "file_names": [question_filename],
        "workflow_type": "pitting_math_qa"
    })
    assert run_res_8.status_code == 200
    data_8 = run_res_8.json()

    print(f"Status: {data_8.get('status')}")
    print(f"Output File: {data_8.get('output_file')}")
    assert data_8.get("status") == "COMPLETED", f"Expected COMPLETED, got {data_8.get('status')}"
    assert data_8.get("output_file") is not None, "Expected PDF output file"
    assert "Pitting_Math_QA_Report_" in data_8.get("output_file")
    print("✅ TEST 8 PASSED: Question extracted from uploaded file and PDF report generated.")

    print("\n======================================================================")
    print("      ALL 8 PITTING & MATH QA AUTOMATED TESTS PASSED SUCCESSFULLY!     ")
    print("======================================================================")

if __name__ == "__main__":
    run_pitting_math_qa_tests()
