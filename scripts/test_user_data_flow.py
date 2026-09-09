import sys
import os
from pathlib import Path
from datetime import datetime

# Set environment variable so offline fallback mode runs under test script
os.environ["PYTEST_CURRENT_TEST"] = "1"

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.config import OUTPUTS_DIR, UPLOADS_DIR
from backend.services.storage_service import StorageService
from agents.executor import AgentExecutorEngine

def stage_file(task_id: str, filename: str, content: str):
    task_dir = UPLOADS_DIR / task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    fp = task_dir / filename
    fp.write_text(content, encoding="utf-8")
    return fp

def run_user_data_flow_tests():
    print("=" * 70)
    print("SIH26117 — USER DATA-FLOW AUDIT & DUAL TEST VERIFICATION (TEST A vs TEST B)")
    print("=" * 70)

    report_a_content = """INDUSTRIAL INSPECTION REPORT
Component: High-Pressure Turbine Blade Assembly
Operating Pressure = 4.2 Bar
Turbine Vibration = 2.1 mm/s
Crack = NO
Leak = NO
Status: Normal operational check.
"""
    task_id_a = "TEST-A-NORMAL"
    stage_file(task_id_a, "inspection_a.txt", report_a_content)
    stage_file(f"{task_id_a}-XLSX", "inspection_a.txt", report_a_content)
    stage_file(f"{task_id_a}-PPTX", "inspection_a.txt", report_a_content)

    print("\n--- EXECUTING TEST A (Compliant Parameters) ---")
    print(f"Inputs:\n{report_a_content.strip()}")
    
    # Run pipeline for TEST A (DOCX)
    res_a_doc = AgentExecutorEngine.run_task_pipeline(task_id_a, prompt_a := "Run technical inspection evaluation on component report.", ["inspection_a.txt"])
    
    # Run spreadsheet for TEST A
    res_a_xlsx = AgentExecutorEngine.run_task_pipeline(
        f"{task_id_a}-XLSX",
        "Generate excel compliance spreadsheet for inspection_a.txt",
        ["inspection_a.txt"]
    )
    
    # Run presentation for TEST A
    res_a_pptx = AgentExecutorEngine.run_task_pipeline(
        f"{task_id_a}-PPTX",
        "Generate presentation slides for inspection_a.txt",
        ["inspection_a.txt"]
    )

    report_b_content = """INDUSTRIAL INSPECTION REPORT
Component: High-Pressure Turbine Blade Assembly
Operating Pressure = 6.2 Bar
Turbine Vibration = 3.5 mm/s
Crack = YES
Leak = YES
Status: Critical anomaly detected.
"""
    task_id_b = "TEST-B-DEFECT"
    stage_file(task_id_b, "inspection_b.txt", report_b_content)
    stage_file(f"{task_id_b}-XLSX", "inspection_b.txt", report_b_content)
    stage_file(f"{task_id_b}-PPTX", "inspection_b.txt", report_b_content)

    print("\n--- EXECUTING TEST B (Defect / Threshold Violation Parameters) ---")
    print(f"Inputs:\n{report_b_content.strip()}")

    # Run pipeline for TEST B (DOCX)
    res_b_doc = AgentExecutorEngine.run_task_pipeline(task_id_b, prompt_b := "Run technical inspection evaluation on component report.", ["inspection_b.txt"])

    # Run spreadsheet for TEST B
    res_b_xlsx = AgentExecutorEngine.run_task_pipeline(
        f"{task_id_b}-XLSX",
        "Generate excel compliance spreadsheet for inspection_b.txt",
        ["inspection_b.txt"]
    )

    # Run presentation for TEST B
    res_b_pptx = AgentExecutorEngine.run_task_pipeline(
        f"{task_id_b}-PPTX",
        "Generate presentation slides for inspection_b.txt",
        ["inspection_b.txt"]
    )

    print("\n" + "=" * 70)
    print("VERIFYING GENERATED FILE CONTENTS & DATA DIVERGENCE")
    print("=" * 70)

    import docx
    import openpyxl
    from pptx import Presentation

    # 1. Inspect DOCX Files
    docx_path_a = OUTPUTS_DIR / res_a_doc["output_file"]
    docx_path_b = OUTPUTS_DIR / res_b_doc["output_file"]

    doc_a = docx.Document(docx_path_a)
    doc_a_text = "\n".join([p.text for p in doc_a.paragraphs]) + "\n" + "\n".join([cell.text for t in doc_a.tables for r in t.rows for cell in r.cells])

    doc_b = docx.Document(docx_path_b)
    doc_b_text = "\n".join([p.text for p in doc_b.paragraphs]) + "\n" + "\n".join([cell.text for t in doc_b.tables for r in t.rows for cell in r.cells])

    print(f"\n[DOCX VERIFICATION TEST A]")
    print(f"File: {docx_path_a.name}")
    print(f"Verification Status Seal: {'VERIFICATION PASSED ✓' if 'VERIFICATION PASSED' in doc_a_text else 'NOT FOUND'}")
    print(f"Decision Statement: {'APPROVED' if 'APPROVED' in doc_a_text else 'OTHER'}")

    print(f"\n[DOCX VERIFICATION TEST B]")
    print(f"File: {docx_path_b.name}")
    print(f"Verification Status Seal: {'VERIFICATION PASSED ✓' if 'VERIFICATION PASSED' in doc_b_text else 'NOT FOUND'}")
    print(f"Decision Statement: {'REJECT' if 'REJECT' in doc_b_text else 'OTHER'}")

    # 2. Inspect XLSX Files
    xlsx_path_a = OUTPUTS_DIR / res_a_xlsx["output_file"]
    xlsx_path_b = OUTPUTS_DIR / res_b_xlsx["output_file"]

    wb_a = openpyxl.load_workbook(xlsx_path_a)
    ws_a = wb_a["Inspection Data"]
    vals_a = [ws_a.cell(r, 3).value for r in range(5, ws_a.max_row+1) if ws_a.cell(r, 3).value is not None]

    wb_b = openpyxl.load_workbook(xlsx_path_b)
    ws_b = wb_b["Inspection Data"]
    vals_b = [ws_b.cell(r, 3).value for r in range(5, ws_b.max_row+1) if ws_b.cell(r, 3).value is not None]

    print(f"\n[XLSX VERIFICATION TEST A]")
    print(f"File: {xlsx_path_a.name}")
    print(f"Extracted Measured Values: {vals_a}")
    print(f"Executive Summary Status: {wb_a['Executive Summary']['B4'].value}")

    print(f"\n[XLSX VERIFICATION TEST B]")
    print(f"File: {xlsx_path_b.name}")
    print(f"Extracted Measured Values: {vals_b}")
    print(f"Executive Summary Status: {wb_b['Executive Summary']['B4'].value}")

    # 3. Inspect PPTX Files
    pptx_path_a = OUTPUTS_DIR / res_a_pptx["output_file"]
    pptx_path_b = OUTPUTS_DIR / res_b_pptx["output_file"]

    prs_a = Presentation(pptx_path_a)
    slide2_text_a = "\n".join([shape.text for shape in prs_a.slides[1].shapes if shape.has_text_frame])
    pptx_full_text_a = "\n".join([shape.text for slide in prs_a.slides for shape in slide.shapes if shape.has_text_frame])

    prs_b = Presentation(pptx_path_b)
    slide2_text_b = "\n".join([shape.text for shape in prs_b.slides[1].shapes if shape.has_text_frame])
    pptx_full_text_b = "\n".join([shape.text for slide in prs_b.slides for shape in slide.shapes if shape.has_text_frame])

    print(f"\n[PPTX VERIFICATION TEST A]")
    print(f"File: {pptx_path_a.name}")
    print(f"Slide 2 Measured Points:\n{slide2_text_a}")

    print(f"\n[PPTX VERIFICATION TEST B]")
    print(f"File: {pptx_path_b.name}")
    print(f"Slide 2 Measured Points:\n{slide2_text_b}")

    # Strict Assertions for DOCX
    assert "APPROVED" in doc_a_text or "APPROVE" in doc_a_text, "FAIL: TEST A DOCX must produce APPROVE/APPROVED decision!"
    assert "REJECT" in doc_b_text or "REJECTED" in doc_b_text, "FAIL: TEST B DOCX must produce REJECT/REJECTED decision!"

    # Strict Assertions for XLSX
    assert vals_a != vals_b, "FAIL: Excel measured values between TEST A and TEST B must be different!"
    assert 4.2 in vals_a or "4.2" in str(vals_a), "FAIL: TEST A Excel must contain 4.2 Bar!"
    assert 6.2 in vals_b or "6.2" in str(vals_b), "FAIL: TEST B Excel must contain 6.2 Bar!"
    
    summary_a = str(wb_a['Executive Summary']['B4'].value)
    summary_b = str(wb_b['Executive Summary']['B4'].value)
    assert "COMPLIANT" in summary_a or "PASSED" in summary_a, f"FAIL: TEST A XLSX status must be COMPLIANT/PASSED, got: {summary_a}"
    assert "NON-COMPLIANT" in summary_b or "REJECTED" in summary_b or "FAILED" in summary_b, f"FAIL: TEST B XLSX status must be NON-COMPLIANT/REJECTED, got: {summary_b}"

    # Strict Assertions for PPTX
    assert "4.2" in pptx_full_text_a and "2.1" in pptx_full_text_a, "FAIL: TEST A PPTX must contain measured values 4.2 and 2.1!"
    assert "6.2" in pptx_full_text_b and "3.5" in pptx_full_text_b, "FAIL: TEST B PPTX must contain measured values 6.2 and 3.5!"
    assert any(kw in pptx_full_text_a.upper() for kw in ["APPROVED", "COMPLIANT", "PASSED", "NORMAL"]), "FAIL: TEST A PPTX must contain APPROVED/COMPLIANT decision!"
    assert any(kw in pptx_full_text_b.upper() for kw in ["REJECT", "REJECTED", "FAILED", "VIOLATION", "ANOMALY"]), "FAIL: TEST B PPTX must contain REJECTED/FAILED decision!"

    print("\n" + "=" * 70)
    print("USER DATA-FLOW VERIFICATION COMPLETE: ALL OUTPUTS ARE DYNAMIC & USER-DATA DRIVEN [PASS]")
    print("=" * 70)

if __name__ == "__main__":
    run_user_data_flow_tests()
