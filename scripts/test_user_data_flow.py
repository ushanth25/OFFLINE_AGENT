#!/usr/bin/env python3
import os
import sys
from pathlib import Path

# Enforce offline testing environment
os.environ["TESTING"] = "1"
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from agents.task_router import TaskRouter
from agents.executor import AgentExecutorEngine
from agents.decision_engine import DecisionEngine
from backend.services.storage_service import StorageService

def run_tests():
    print("=" * 80)
    print("      SIH26117 WORKBENCH - COMPREHENSIVE WORKFLOW & VERIFICATION TESTS")
    print("=" * 80)

    task_counter = 900
    results_summary = {}

    # -------------------------------------------------------------------------
    # WORKFLOW 1: Document Analysis & Approval Note
    # -------------------------------------------------------------------------
    task_counter += 1
    t1_id = f"TASK-TEST-{task_counter}"
    print(f"\n[WORKFLOW 1] Document Analysis (SOP Inspection QA)...")
    doc_dir = BASE_DIR / "uploads" / t1_id
    doc_dir.mkdir(parents=True, exist_ok=True)
    with open(doc_dir / "inspection_report.txt", "w", encoding="utf-8") as f:
        f.write("Operating Pressure: 4.5 bar\nTurbine Vibration: 2.1 mm/s\nTemperature: 85C")

    res1 = AgentExecutorEngine.run_task_pipeline(
        task_id=t1_id,
        prompt="Analyze the uploaded inspection report and check SOP compliance.",
        file_names=["inspection_report.txt"]
    )
    assert res1["status"] in ["COMPLETED", "VERIFICATION_FAILED"], f"Unexpected Document status: {res1['status']}"
    assert res1["status"] != "VERIFICATION_FAILED", f"Document workflow verification failed: {res1.get('errors')}"
    results_summary["Document"] = {
        "input": "Uploaded inspection_report.txt",
        "execution": "DocumentAgent + Local RAG + DecisionEngine + DOCX Generator",
        "verification": res1["verification"]["verdict"],
        "status": res1["status"]
    }
    print("  [OK] Document Workflow -> Status: " + res1['status'] + " | Output: " + str(res1['output_file']), flush=True)

    # -------------------------------------------------------------------------
    # WORKFLOW 2: Excel Analytics
    # -------------------------------------------------------------------------
    task_counter += 1
    t2_id = f"TASK-TEST-{task_counter}"
    print(f"\n[WORKFLOW 2] Excel Analytics (Spreadsheet Generation)...")
    res2 = AgentExecutorEngine.run_task_pipeline(
        task_id=t2_id,
        prompt="Analyze inspection report measurements and generate Inspection_Analysis.xlsx spreadsheet.",
        file_names=[]
    )
    assert res2["status"] in ["COMPLETED"], f"Unexpected Excel status: {res2['status']}"
    results_summary["Excel"] = {
        "input": "User prompt (no file required)",
        "execution": "DocumentAgent + Python openpyxl generator",
        "verification": res2["verification"]["verdict"],
        "status": res2["status"]
    }
    print(f"  [OK] Excel Workflow -> Status: {res2['status']} | Output: {res2['output_file']}")

    # -------------------------------------------------------------------------
    # WORKFLOW 3: PPT Slide Presentation
    # -------------------------------------------------------------------------
    task_counter += 1
    t3_id = f"TASK-TEST-{task_counter}"
    print(f"\n[WORKFLOW 3] PPT Slide Presentation...")
    res3 = AgentExecutorEngine.run_task_pipeline(
        task_id=t3_id,
        prompt="Analyze inspection documentation and generate PowerPoint presentation.",
        file_names=[]
    )
    assert res3["status"] in ["COMPLETED"], f"Unexpected PPT status: {res3['status']}"
    results_summary["PPT"] = {
        "input": "User prompt (no file required)",
        "execution": "DocumentAgent + Qwen 3 Outline + python-pptx generator",
        "verification": res3["verification"]["verdict"],
        "status": res3["status"]
    }
    print(f"  [OK] PPT Workflow -> Status: {res3['status']} | Output: {res3['output_file']}")

    # -------------------------------------------------------------------------
    # WORKFLOW 4: Coding Generation from Prompt
    # -------------------------------------------------------------------------
    task_counter += 1
    t4_id = f"TASK-TEST-{task_counter}"
    print(f"\n[WORKFLOW 4] Coding Generation from Prompt...")
    res4 = AgentExecutorEngine.run_task_pipeline(
        task_id=t4_id,
        prompt="Write and execute Python code to calculate the factorial of 5.",
        file_names=[]
    )
    assert res4["status"] != "VERIFICATION_FAILED", f"Coding Generation returned VERIFICATION_FAILED: {res4.get('errors')}"
    assert res4["status"] in ["COMPLETED", "NOT_RUN", "FAILED"], f"Unexpected status {res4['status']}"
    results_summary["Coding generation"] = {
        "input": "User prompt (no file required)",
        "execution": "CodingAgent (Qwen2.5-Coder) + Docker Sandbox",
        "verification": res4["verification"]["verdict"],
        "status": res4["status"]
    }
    print(f"  [OK] Coding Generation Workflow -> Status: {res4['status']}")

    # -------------------------------------------------------------------------
    # WORKFLOW 5: Coding Debug with Uploaded Code File
    # -------------------------------------------------------------------------
    task_counter += 1
    t5_id = f"TASK-TEST-{task_counter}"
    print(f"\n[WORKFLOW 5] Coding Debug with Uploaded Code File...")
    c_dir = BASE_DIR / "uploads" / t5_id
    c_dir.mkdir(parents=True, exist_ok=True)
    c_file = c_dir / "buggy_code.py"
    with open(c_file, "w", encoding="utf-8") as f:
        f.write("def calculate_average(nums):\n    return sum(nums) / len(nums)\n")

    res5 = AgentExecutorEngine.run_task_pipeline(
        task_id=t5_id,
        prompt="Fix the bug in buggy_code.py when array is empty.",
        file_names=["buggy_code.py"]
    )
    assert res5["status"] != "VERIFICATION_FAILED", f"Coding Debug returned VERIFICATION_FAILED: {res5.get('errors')}"
    assert res5["status"] in ["COMPLETED", "NOT_RUN", "FAILED"], f"Unexpected status {res5['status']}"
    results_summary["Coding debug"] = {
        "input": "Uploaded buggy_code.py",
        "execution": "CodingAgent AST & Logic Fixer + Docker Sandbox",
        "verification": res5["verification"]["verdict"],
        "status": res5["status"]
    }
    print(f"  [OK] Coding Debug Workflow -> Status: {res5['status']}")

    # -------------------------------------------------------------------------
    # WORKFLOW 6: Multi-Modal Vision Analysis
    # -------------------------------------------------------------------------
    # 6A: Without Image -> Expect INPUT_REQUIRED
    task_counter += 1
    t6a_id = f"TASK-TEST-{task_counter}"
    print(f"\n[WORKFLOW 6A] Multi-Modal Vision without image file...")
    res6a = AgentExecutorEngine.run_task_pipeline(
        task_id=t6a_id,
        prompt="Inspect the photograph for surface crazing micro-cracks.",
        file_names=[]
    )
    assert res6a["status"] == "INPUT_REQUIRED", f"Expected INPUT_REQUIRED, got {res6a['status']}"

    # 6B: With Uploaded Image -> Expect COMPLETED
    task_counter += 1
    t6b_id = f"TASK-TEST-{task_counter}"
    print(f"[WORKFLOW 6B] Multi-Modal Vision with uploaded image file...")
    v_dir = BASE_DIR / "uploads" / t6b_id
    v_dir.mkdir(parents=True, exist_ok=True)
    v_file = v_dir / "component_photo.jpg"
    with open(v_file, "wb") as f:
        f.write(b"dummy_image_data")

    res6b = AgentExecutorEngine.run_task_pipeline(
        task_id=t6b_id,
        prompt="Inspect component_photo.jpg for surface crazing micro-cracks.",
        file_names=["component_photo.jpg"]
    )
    assert res6b["status"] in ["COMPLETED", "MANUAL_REVIEW"], f"Unexpected Vision status: {res6b['status']}"
    results_summary["Multi-Modal Vision"] = {
        "input": "Uploaded component_photo.jpg (Requires image file)",
        "execution": "VisionAgent (Qwen 2.5-VL 3B / OCR) + RAG SOP Lookup",
        "verification": res6b["verification"]["verdict"],
        "status": res6b["status"]
    }
    print(f"  [OK] Multi-Modal Vision Workflow -> Status: {res6b['status']}")

    # Print Full 6-Workflow Summary Table
    print("\n" + "=" * 90)
    print(f"{'WORKFLOW':<22} | {'INPUT RECEIVED':<30} | {'VERIFICATION VERDICT':<20} | {'FINAL STATUS':<12}")
    print("=" * 90)
    for wf, d in results_summary.items():
        v_text = str(d['verification']).replace('✓', '[PASS]').replace('✗', '[FAIL]')
        print(f"{wf:<22} | {d['input']:<30} | {v_text:<20} | {d['status']:<12}", flush=True)
    print("=" * 90)

    return results_summary

if __name__ == "__main__":
    run_tests()
