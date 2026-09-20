import os
import sys
import shutil
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Set testing environment variable
os.environ["TESTING"] = "1"

from agents.task_router import TaskRouter
from agents.executor import AgentExecutorEngine
from backend.config import UPLOADS_DIR, OUTPUTS_DIR

def setup_test_files():
    """Ensures test files exist in uploads and workspace."""
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    
    # 1. Steel_industry_data.csv
    steel_csv_src = PROJECT_ROOT / "test_data" / "Steel_industry_data.csv"
    if steel_csv_src.exists():
        steel_csv_dst = UPLOADS_DIR / "Steel_industry_data.csv"
        shutil.copy(steel_csv_src, steel_csv_dst)

    # 2. Synthetic normal image
    img_src = PROJECT_ROOT / "test_data" / "normal_reference" / "normal_01.png"
    if img_src.exists():
        img_dst = UPLOADS_DIR / "normal_01.png"
        shutil.copy(img_src, img_dst)

def run_tests():
    setup_test_files()

    tests = [
        {
            "id": 1,
            "name": "Test 1: Explicit Main Demo",
            "selected_workflow": "main_demo_inspection",
            "prompt": "Analyze the uploaded inspection report and check SOP rules.",
            "files": ["test_report.pdf"],
            "expected_agent": "Document / Inspection Agent",
            "expected_status": ["COMPLETED", "VERIFICATION_FAILED"]  # pipeline status check
        },
        {
            "id": 2,
            "name": "Test 2: Explicit Code Agent",
            "selected_workflow": "code_agent",
            "prompt": "Write Python code to compute factorial of 5.",
            "files": [],
            "expected_agent": "Coding Agent",
            "expected_status": ["COMPLETED", "NOT_RUN", "VERIFICATION_FAILED"]
        },
        {
            "id": 3,
            "name": "Test 3: Explicit Multi-Modal Vision",
            "selected_workflow": "multimodal_vision",
            "prompt": "Inspect the surface image for cracks.",
            "files": ["normal_01.png"],
            "expected_agent": "Vision Agent",
            "expected_status": ["COMPLETED", "VERIFICATION_FAILED"]
        },
        {
            "id": 4,
            "name": "Test 4: Explicit Excel Analytics with Steel_industry_data.csv",
            "selected_workflow": "excel_analytics",
            "prompt": "Analyze Steel_industry_data.csv and generate statistics.",
            "files": ["Steel_industry_data.csv"],
            "expected_agent": "Excel / Data Analytics Agent",
            "expected_status": ["COMPLETED", "VERIFICATION_FAILED"]
        },
        {
            "id": 5,
            "name": "Test 5: Explicit Slide Presentation",
            "selected_workflow": "slide_presentation",
            "prompt": "Generate executive PowerPoint presentation.",
            "files": [],
            "expected_agent": "Presentation Agent",
            "expected_status": ["COMPLETED", "VERIFICATION_FAILED"]
        },
        {
            "id": 6,
            "name": "Test 6: Explicit Pitting & Math QA",
            "selected_workflow": "pitting_math_qa",
            "prompt": "Calculate pitting corrosion depth 0.25mm against SOP 0.30mm limit.",
            "files": [],
            "expected_agent": "Math / Engineering QA Agent",
            "expected_status": ["COMPLETED", "VERIFICATION_FAILED"]
        },
        {
            "id": 7,
            "name": "Test 7: Prompt keywords override protection",
            "selected_workflow": "excel_analytics",
            "prompt": "Write python script docker debug bug fix function for Steel_industry_data.csv",
            "files": ["Steel_industry_data.csv"],
            "expected_agent": "Excel / Data Analytics Agent",
            "expected_status": ["COMPLETED", "VERIFICATION_FAILED"]
        },
        {
            "id": 8,
            "name": "Test 8: Incompatible file type rejection",
            "selected_workflow": "excel_analytics",
            "prompt": "Analyze dataset.",
            "files": ["normal_01.png"],
            "expected_agent": "Excel / Data Analytics Agent",
            "expected_status": ["INVALID_INPUT", "INPUT_REQUIRED"]
        }
    ]

    results = []
    all_passed = True

    for t in tests:
        task_id = f"TEST-TASK-{t['id']}"
        print(f"Executing {t['name']}...", flush=True)
        
        # 1. Test TaskRouter routing priority
        routing = TaskRouter.route_task(t["prompt"], t["files"], workflow_type=t["selected_workflow"])
        actual_agent = routing.get("selected_agent")

        # Copy staged files to task upload folder
        task_dir = UPLOADS_DIR / task_id
        os.makedirs(task_dir, exist_ok=True)
        for f in t["files"]:
            src_f = UPLOADS_DIR / f
            if src_f.exists():
                shutil.copy(src_f, task_dir / f)

        # 2. Test full execution engine pipeline
        exec_res = AgentExecutorEngine.run_task_pipeline(task_id, t["prompt"], t["files"], workflow_type=t["selected_workflow"])
        final_status = exec_res.get("status")

        agent_pass = (actual_agent == t["expected_agent"])
        status_pass = (final_status in t["expected_status"])
        
        test_passed = agent_pass and status_pass
        if not test_passed:
            all_passed = False

        input_type_str = ", ".join([Path(f).suffix.upper() for f in t["files"]]) if t["files"] else "PROMPT ONLY"

        results.append({
            "selected_workflow": t["selected_workflow"],
            "expected_agent": t["expected_agent"],
            "actual_agent": actual_agent,
            "input_type": input_type_str,
            "final_status": final_status,
            "pass_fail": "PASS" if test_passed else "FAIL"
        })
        print(f"Finished {t['name']}: Agent={actual_agent}, Status={final_status}, Pass={test_passed}", flush=True)

    # Print Report Table
    print("\n" + "="*95, flush=True)
    print(" WORKFLOW ROUTING & AGENT SELECTION TEST REPORT ", flush=True)
    print("="*95, flush=True)
    header_fmt = "{:<22} | {:<28} | {:<28} | {:<12} | {:<18} | {:<8}"
    row_fmt    = "{:<22} | {:<28} | {:<28} | {:<12} | {:<18} | {:<8}"
    
    print(header_fmt.format("SELECTED WORKFLOW", "EXPECTED AGENT", "ACTUAL AGENT", "INPUT TYPE", "FINAL STATUS", "PASS/FAIL"), flush=True)
    print("-" * 125, flush=True)

    for r in results:
        print(row_fmt.format(
            r["selected_workflow"][:22],
            r["expected_agent"][:28],
            r["actual_agent"][:28],
            r["input_type"][:12],
            r["final_status"][:18],
            r["pass_fail"]
        ), flush=True)
    print("="*125, flush=True)

    if all_passed:
        print("\nSUMMARY: ALL 8 ROUTING AND AGENT SELECTION TESTS PASSED CLEANLY.\n", flush=True)
        return 0
    else:
        print("\nSUMMARY: ONE OR MORE TESTS FAILED.\n", flush=True)
        return 1

if __name__ == "__main__":
    sys.exit(run_tests())
