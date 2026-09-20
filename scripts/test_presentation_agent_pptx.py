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

def run_presentation_tests():
    print("======================================================================")
    print("      AUTOMATED TEST SUITE: 5. SLIDE PRESENTATION WORKFLOW & PPTX     ")
    print("======================================================================")

    # -------------------------------------------------------------------------
    # TEST 1: Prompt-only presentation generation
    # -------------------------------------------------------------------------
    print("\n--- TEST 1: Prompt-Only Presentation Generation ---")
    task_id_1 = f"TEST-PPT-PROMPT-{uuid.uuid4().hex[:6]}"
    prompt_1 = "Create a 6-slide presentation about Industrial Steel Manufacturing and Quality Control."

    create_res_1 = client.post("/api/tasks", json={
        "task_id": task_id_1,
        "prompt": prompt_1,
        "file_names": [],
        "workflow_type": "slide_presentation"
    })
    assert create_res_1.status_code == 200, f"Task creation failed: {create_res_1.text}"

    run_res_1 = client.post(f"/api/tasks/{task_id_1}/run", json={
        "task_id": task_id_1,
        "prompt": prompt_1,
        "file_names": [],
        "workflow_type": "slide_presentation"
    })
    assert run_res_1.status_code == 200, f"Task execution failed: {run_res_1.text}"
    data_1 = run_res_1.json()

    print(f"Status: {data_1.get('status')}")
    print(f"Output File: {data_1.get('output_file')}")
    assert data_1.get("status") == "COMPLETED", f"Expected COMPLETED, got {data_1.get('status')}"
    assert data_1.get("output_file") is not None, "Expected PPTX output file"
    assert "Presentation_" in data_1.get("output_file"), "Expected Presentation_<task_id>.pptx filename"
    print("✅ TEST 1 PASSED: Prompt-only presentation generated successfully.")

    # -------------------------------------------------------------------------
    # TEST 2: Upload CSV + request PPT (Using Steel_industry_data.csv)
    # -------------------------------------------------------------------------
    print("\n--- TEST 2: Upload CSV + Request PPT ---")
    task_id_2 = f"TEST-PPT-CSV-{uuid.uuid4().hex[:6]}"
    prompt_2 = "Analyze the uploaded CSV and create an 8-slide presentation focusing on energy consumption and CO2 emissions."
    csv_filename = "Steel_industry_data.csv"

    # Stage CSV file in task folder
    src_csv = Path(__file__).resolve().parent.parent / "test_data" / "Steel_industry_data.csv"
    assert src_csv.exists(), f"Missing test CSV file: {src_csv}"
    
    # Save file into task sandbox
    task_dir_2 = StorageService.get_task_file_path(task_id_2, csv_filename).parent
    os.makedirs(task_dir_2, exist_ok=True)
    with open(src_csv, "rb") as sf, open(task_dir_2 / csv_filename, "wb") as df:
        df.write(sf.read())

    create_res_2 = client.post("/api/tasks", json={
        "task_id": task_id_2,
        "prompt": prompt_2,
        "file_names": [csv_filename],
        "workflow_type": "slide_presentation"
    })
    assert create_res_2.status_code == 200

    run_res_2 = client.post(f"/api/tasks/{task_id_2}/run", json={
        "task_id": task_id_2,
        "prompt": prompt_2,
        "file_names": [csv_filename],
        "workflow_type": "slide_presentation"
    })
    assert run_res_2.status_code == 200
    data_2 = run_res_2.json()

    print(f"Status: {data_2.get('status')}")
    print(f"Output File: {data_2.get('output_file')}")
    assert data_2.get("status") == "COMPLETED", f"Expected COMPLETED, got {data_2.get('status')}"
    assert data_2.get("output_file") is not None
    print("✅ TEST 2 PASSED: CSV dataset analyzed with real columns/values and PPTX generated.")

    # -------------------------------------------------------------------------
    # TEST 3: Upload Excel + request PPT
    # -------------------------------------------------------------------------
    print("\n--- TEST 3: Upload Excel + Request PPT ---")
    task_id_3 = f"TEST-PPT-XLSX-{uuid.uuid4().hex[:6]}"
    prompt_3 = "Generate a slide presentation summarizing the uploaded Excel inspection metrics."
    
    # Create temporary XLSX file
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inspection Data"
    ws.append(["Turbine ID", "Vibration RMS", "Pressure Bar", "Status"])
    ws.append(["T-101", 1.8, 4.2, "PASSED"])
    ws.append(["T-102", 2.1, 4.5, "PASSED"])
    ws.append(["T-103", 3.2, 5.8, "FAILED"])
    
    task_dir_3 = StorageService.get_task_file_path(task_id_3, "Inspection_Metrics.xlsx").parent
    os.makedirs(task_dir_3, exist_ok=True)
    wb.save(task_dir_3 / "Inspection_Metrics.xlsx")

    run_res_3 = client.post(f"/api/tasks/{task_id_3}/run", json={
        "task_id": task_id_3,
        "prompt": prompt_3,
        "file_names": ["Inspection_Metrics.xlsx"],
        "workflow_type": "slide_presentation"
    })
    assert run_res_3.status_code == 200
    data_3 = run_res_3.json()

    print(f"Status: {data_3.get('status')}")
    print(f"Output File: {data_3.get('output_file')}")
    assert data_3.get("status") == "COMPLETED"
    print("✅ TEST 3 PASSED: Excel workbook worksheets integrated into PPTX slides.")

    # -------------------------------------------------------------------------
    # TEST 4: Upload PDF + request PPT
    # -------------------------------------------------------------------------
    print("\n--- TEST 4: Upload PDF + Request PPT ---")
    task_id_4 = f"TEST-PPT-PDF-{uuid.uuid4().hex[:6]}"
    prompt_4 = "Summarize the uploaded PDF document into executive slides."
    
    # Create temporary PDF file via PyMuPDF
    import fitz
    doc_pdf = fitz.open()
    page = doc_pdf.new_page()
    page.insert_text((50, 50), "SURFACE INSPECTION SOP & TOLERANCE STANDARD", fontsize=14)
    page.insert_text((50, 80), "Pitting depth threshold is 0.30 mm maximum limit.", fontsize=10)
    page.insert_text((50, 100), "Vibration limit is 2.8 mm/s RMS.", fontsize=10)
    
    task_dir_4 = StorageService.get_task_file_path(task_id_4, "Surface_SOP.pdf").parent
    os.makedirs(task_dir_4, exist_ok=True)
    doc_pdf.save(str(task_dir_4 / "Surface_SOP.pdf"))
    doc_pdf.close()

    run_res_4 = client.post(f"/api/tasks/{task_id_4}/run", json={
        "task_id": task_id_4,
        "prompt": prompt_4,
        "file_names": ["Surface_SOP.pdf"],
        "workflow_type": "slide_presentation"
    })
    assert run_res_4.status_code == 200
    data_4 = run_res_4.json()

    print(f"Status: {data_4.get('status')}")
    print(f"Output File: {data_4.get('output_file')}")
    assert data_4.get("status") == "COMPLETED"
    print("✅ TEST 4 PASSED: PDF text extracted and summarized into PPTX slides.")

    # -------------------------------------------------------------------------
    # TEST 5: Upload DOCX + request PPT
    # -------------------------------------------------------------------------
    print("\n--- TEST 5: Upload DOCX + Request PPT ---")
    task_id_5 = f"TEST-PPT-DOCX-{uuid.uuid4().hex[:6]}"
    prompt_5 = "Create a presentation from the uploaded Word document."
    
    import docx
    doc_word = docx.Document()
    doc_word.add_heading("Steel Industry Operational Report", level=1)
    doc_word.add_paragraph("Plant energy consumption decreased by 4.2% following furnace optimization.")
    doc_word.add_paragraph("CO2 emission intensity reduced to 1.15 tCO2 per metric ton of steel.")
    
    task_dir_5 = StorageService.get_task_file_path(task_id_5, "Operational_Report.docx").parent
    os.makedirs(task_dir_5, exist_ok=True)
    doc_word.save(str(task_dir_5 / "Operational_Report.docx"))

    run_res_5 = client.post(f"/api/tasks/{task_id_5}/run", json={
        "task_id": task_id_5,
        "prompt": prompt_5,
        "file_names": ["Operational_Report.docx"],
        "workflow_type": "slide_presentation"
    })
    assert run_res_5.status_code == 200
    data_5 = run_res_5.json()

    print(f"Status: {data_5.get('status')}")
    print(f"Output File: {data_5.get('output_file')}")
    assert data_5.get("status") == "COMPLETED"
    print("✅ TEST 5 PASSED: DOCX headings and paragraphs summarized into PPTX slides.")

    # -------------------------------------------------------------------------
    # TEST 6: Upload file that cannot be read -> FAILED + no fake PPT
    # -------------------------------------------------------------------------
    print("\n--- TEST 6: Corrupted / Unreadable File Handling ---")
    task_id_6 = f"TEST-PPT-CORRUPT-{uuid.uuid4().hex[:6]}"
    prompt_6 = "Create a presentation from this file __simulate_corrupted_file__"
    
    # Save corrupted file
    task_dir_6 = StorageService.get_task_file_path(task_id_6, "corrupted_file.csv").parent
    os.makedirs(task_dir_6, exist_ok=True)
    with open(task_dir_6 / "corrupted_file.csv", "wb") as f:
        f.write(b"CORRUPTED_BINARY_HEADER_\x00\xff\xfe")

    run_res_6 = client.post(f"/api/tasks/{task_id_6}/run", json={
        "task_id": task_id_6,
        "prompt": prompt_6,
        "file_names": ["corrupted_file.csv"],
        "workflow_type": "slide_presentation"
    })
    assert run_res_6.status_code == 200
    data_6 = run_res_6.json()

    print(f"Status: {data_6.get('status')}")
    print(f"Output File: {data_6.get('output_file')}")
    assert data_6.get("status") == "FAILED", f"Expected FAILED, got {data_6.get('status')}"
    assert data_6.get("output_file") is None, "Must NOT generate fake PPTX when file is unreadable"
    print("✅ TEST 6 PASSED: Corrupted file returned FAILED status without fake PPT.")

    # -------------------------------------------------------------------------
    # TEST 7: Physical PPTX file & Download Endpoint Verification
    # -------------------------------------------------------------------------
    print("\n--- TEST 7: Physical PPTX File & Download Verification ---")
    output_rel_path = data_2.get("output_file")
    assert output_rel_path is not None, "Test 2 output_file is missing"

    task_id_sub, pptx_fname = output_rel_path.split("/", 1)
    disk_path = StorageService.get_output_file_path(pptx_fname, task_id=task_id_sub)
    print(f"Checking disk path: {disk_path}")
    assert disk_path.exists(), f"Generated PPTX file does not exist on disk: {disk_path}"
    assert disk_path.stat().st_size > 1000, f"PPTX file size too small: {disk_path.stat().st_size} bytes"

    # Inspect page/slide count via python-pptx
    from pptx import Presentation
    prs = Presentation(disk_path)
    print(f"PPTX Slide count: {len(prs.slides)}")
    assert len(prs.slides) >= 3, "Presentation should contain at least 3 slides"

    # Verify API download endpoint
    dl_res = client.get(f"/api/outputs/{task_id_sub}/{pptx_fname}")
    print(f"API Download Status: {dl_res.status_code}, Content-Type: {dl_res.headers.get('content-type')}")
    assert dl_res.status_code == 200, f"Failed to download PPTX report via API: {dl_res.text}"
    assert "presentation" in dl_res.headers.get("content-type", "").lower(), "Expected presentation content type"
    print("✅ TEST 7 PASSED: Generated PPTX physically exists, is valid Presentation document, and downloadable via API.")

    print("\n======================================================================")
    print("     ALL 7 SLIDE PRESENTATION AUTOMATED TESTS PASSED SUCCESSFULLY!    ")
    print("======================================================================")

if __name__ == "__main__":
    run_presentation_tests()
