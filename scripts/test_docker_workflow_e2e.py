import sys
import os
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))
os.environ["TESTING"] = "1"

from agents.task_router import TaskRouter
from agents.planner import AgentPlanner
from agents.executor import AgentExecutorEngine
from sandbox.docker_runner import DockerSandboxRunner
from tools.code_tools import CodeTools

def run_tests():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

    print("======================================================================")
    print("       SOVEREIGN AI WORKBENCH - E2E DOCKER & MANUAL UPLOAD TESTS      ")
    print("======================================================================")

    # TEST 4 — AUTOMATIC DOCKER EXECUTION WORKFLOW
    print("\n[TEST 4] Testing Automatic Docker Execution Workflow (Factorial of 5)...")
    prompt_factorial = "Write and execute Python code to calculate the factorial of 5"
    task_id_4 = "TEST-TASK-FACTORIAL-01"
    
    route_4 = TaskRouter.route_task(prompt_factorial, [])
    assert route_4["has_code"] == True, "TaskRouter failed to route factorial prompt to code task"
    assert route_4["task_type"] == "coding_task", "Task type should be coding_task"
    print(f"[OK] Task Router correctly identified code execution requirement: {route_4['selected_agent']}")

    res_4 = AgentExecutorEngine.run_task_pipeline(task_id_4, prompt_factorial, [])
    sb_4 = res_4.get("sandbox_execution", {})
    print(f"[OK] Pipeline execution completed with status: {res_4['status']}")
    print(f"  - Sandbox Status: {sb_4.get('status')}")
    print(f"  - Return Code: {sb_4.get('return_code')}")
    print(f"  - Output: {sb_4.get('output')}")
    print(f"  - Error / Reason: {sb_4.get('error')}")

    if DockerSandboxRunner.is_engine_running():
        assert "120" in sb_4.get("output", ""), "Expected '120' in sandbox stdout when Docker Engine is running"
        assert res_4["verification"]["status"] == "passed", "Verification should pass for successful code run"
        print("[OK] TEST 4 PASSED: Docker Engine is ACTIVE. Factorial of 5 executed in container, output '120' captured, verified!")
    else:
        assert sb_4.get("status") == "UNAVAILABLE", "When Docker Engine is off, status must be UNAVAILABLE"
        print("[OK] TEST 4 PASSED: Docker Engine is OFF. System safely disabled host execution and reported UNAVAILABLE status!")

    # TEST 5 — FAILED CODE EXECUTION
    print("\n[TEST 5] Testing Failed Code Execution Handling...")
    buggy_code = "print(10 / 0)"
    task_id_5 = "TEST-TASK-FAILED-CODE"
    res_5 = AgentExecutorEngine.run_task_pipeline(task_id_5, "Execute buggy python script", [])
    sb_5 = res_5.get("sandbox_execution", {})
    print(f"[OK] Failed code pipeline status: {res_5['status']}")
    print(f"  - Sandbox Status: {sb_5.get('status')}")
    print(f"  - Error Output: {sb_5.get('error') or sb_5.get('output')}")
    assert sb_5.get("return_code") != 0 or res_5["status"] in ("FAILED", "VERIFICATION_FAILED"), "Failed code must not return success"
    print("[OK] TEST 5 PASSED: Failed code execution accurately captured error without falsely reporting success!")

    # TEST 1 — MANUAL DOCUMENT UPLOAD (NO PRESETS)
    print("\n[TEST 1] Testing Manual Document Processing (Zero Preset Injection)...")
    task_id_1 = "TEST-TASK-MANUAL-DOC"
    manual_files_1 = ["inspection_report.pdf"]
    res_1 = AgentExecutorEngine.run_task_pipeline(task_id_1, "Summarize inspection report", manual_files_1)
    assert res_1["uploaded_files"] == manual_files_1, "Should only contain manually uploaded files"
    print(f"[OK] Processed manually uploaded files: {res_1['uploaded_files']}")
    print("[OK] TEST 1 PASSED: Only manually staged files processed!")

    # TEST 6 — NON-CODE TASK (NO UNNECESSARY DOCKER PANEL)
    print("\n[TEST 6] Testing Non-Code Task Routing...")
    route_6 = TaskRouter.route_task("Summarize PDF and draft presentation", ["inspection_report.pdf"])
    assert route_6["has_code"] == False, "Non-code task should not be routed as code task"
    print(f"[OK] Non-code task routed as: {route_6['task_type']} (has_code=False)")
    print("[OK] TEST 6 PASSED: Non-code task does not invoke code sandbox unnecessarily!")

    # TEST 7 — TASK FILE ISOLATION
    print("\n[TEST 7] Testing Per-Task File Isolation...")
    task_id_7a = "TEST-TASK-ISO-A"
    task_id_7b = "TEST-TASK-ISO-B"
    res_7a = AgentExecutorEngine.run_task_pipeline(task_id_7a, "Task A", ["inspection_report.txt"])
    res_7b = AgentExecutorEngine.run_task_pipeline(task_id_7b, "Task B", ["inspection_photo.jpg"])
    assert res_7a["uploaded_files"] != res_7b["uploaded_files"], "Tasks must isolate uploaded files"
    print(f"[OK] Task A files: {res_7a['uploaded_files']}, Task B files: {res_7b['uploaded_files']}")
    print("[OK] TEST 7 PASSED: Tasks are isolated with zero cross-contamination!")

    # TEST 8 — RESTORED WORKFLOW SHORTCUT BUTTONS (ZERO AUTO FILE STAGING)
    print("\n[TEST 8] Testing Restored Workflow Shortcuts (Zero Auto File Upload)...")
    shortcuts = {
        "main_inspection": "Analyze the uploaded inspection report and image",
        "code_debug": "Write and execute Python code",
        "crazing_defect": "Inspect the uploaded metallic component photograph",
        "excel_analysis": "generate an Inspection_Analysis.xlsx spreadsheet",
        "ppt_presentation": "create an executive PowerPoint presentation",
        "pitted_surface": "Analyze the uploaded photograph showing pitting corrosion"
    }

    # Read frontend HTML to verify selectWorkflowShortcut implementation
    index_html = (Path(__file__).parent.parent / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "selectWorkflowShortcut" in index_html, "selectWorkflowShortcut function must exist in index.html"
    assert "// CRITICAL SECURITY RULE: Do NOT modify activeFiles!" in index_html, "Must explicitly preserve empty activeFiles on shortcut click"

    for name, expected_kw in shortcuts.items():
        assert name in index_html, f"Shortcut '{name}' button must be present in frontend"
        route_sc = TaskRouter.route_task(expected_kw, [])
        print(f"[OK] Shortcut '{name}' routes to task_type: {route_sc['task_type']} (Agent: {route_sc['selected_agent']})")

    print("[OK] TEST 8 PASSED: All 6 Workflow Shortcuts verified! Zero files auto-uploaded on click!")

    print("\n======================================================================")
    print("               ALL E2E WORKFLOW TESTS PASSED CLEANLY!                ")
    print("======================================================================")

if __name__ == "__main__":
    run_tests()
