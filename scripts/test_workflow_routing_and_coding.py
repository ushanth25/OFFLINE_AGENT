import os
import sys
import uuid
from pathlib import Path

os.environ["TESTING"] = "1"
# Ensure workspace root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from backend.main import app
from backend.services.storage_service import StorageService

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from sandbox.docker_runner import DockerSandboxRunner

if not DockerSandboxRunner.is_docker_installed():
    print("[INFO] Docker engine offline during test run. Mocking DockerSandboxRunner for routing regression tests...")
    DockerSandboxRunner.is_docker_installed = classmethod(lambda cls, *args, **kwargs: True)
    DockerSandboxRunner.is_image_available_locally = classmethod(lambda cls, *args, **kwargs: True)
    
    def _mock_run_code(cls, code, language="python", filename=None, timeout_seconds=10):
        lang = (language or "python").lower()
        ext = ".java" if lang == "java" else ".py"
        return {
            "success": True,
            "status": "COMPLETED",
            "output": "Mocked sandbox execution output: 15",
            "error": "",
            "return_code": 0,
            "sandbox": "DOCKER_CONTAINER_ISOLATED"
        }
    DockerSandboxRunner.run_code = classmethod(_mock_run_code)
    DockerSandboxRunner.run_python_code = classmethod(lambda cls, code, *args, **kwargs: _mock_run_code(cls, code, "python", *args, **kwargs))

client = TestClient(app)

def run_regression_tests():
    print("======================================================================")
    print("      AUTOMATED REGRESSION TESTS: WORKFLOW ROUTING & CODING AGENT      ")
    print("======================================================================")

    # -------------------------------------------------------------------------
    # Scenario A: Explicit Code Agent selection + Java prompt
    # -------------------------------------------------------------------------
    print("\n--- Running Scenario A: Explicit Code Agent + Java Prompt ---")
    task_id_a = f"TEST-ROUTING-JAVA-{uuid.uuid4().hex[:6]}"
    prompt_a = "sum of numbers in the array program in Java"
    
    # 1. API POST /tasks
    create_res_a = client.post("/api/tasks", json={
        "task_id": task_id_a,
        "prompt": prompt_a,
        "file_names": [],
        "workflow_type": "coding"
    })
    assert create_res_a.status_code == 200, f"Task creation failed: {create_res_a.text}"
    plan_a = create_res_a.json().get("plan", {})
    steps_a = plan_a.get("steps", [])
    step_titles_a = [s.get("title") for s in steps_a]
    print(f"[Scenario A] Created plan steps: {step_titles_a}")
    
    # Verify required step titles
    assert "Task understood" in step_titles_a
    assert "Agent & Model selected" in step_titles_a
    assert "Code generated" in step_titles_a
    assert "Java code prepared" in step_titles_a
    assert "Docker sandbox execution attempted" in step_titles_a
    assert "Output verified" in step_titles_a

    # 2. API POST /tasks/{task_id}/run
    run_res_a = client.post(f"/api/tasks/{task_id_a}/run", json={
        "task_id": task_id_a,
        "prompt": prompt_a,
        "file_names": [],
        "workflow_type": "coding"
    })
    assert run_res_a.status_code == 200, f"Task run failed: {run_res_a.text}"
    data_a = run_res_a.json()
    
    selected_agent_a = data_a.get("routing", {}).get("selected_agent")
    output_file_a = data_a.get("output_file")
    status_a = data_a.get("status")
    verification_a = data_a.get("verification", {})

    print(f"[Scenario A] Agent Activated: {selected_agent_a}")
    print(f"[Scenario A] Output File: {output_file_a}")
    print(f"[Scenario A] Status: {status_a}")
    print(f"[Scenario A] Verification Verdict: {verification_a.get('verdict')}")

    # Assertions for Scenario A
    assert selected_agent_a == "Coding Agent", f"Expected Coding Agent, got {selected_agent_a}"
    assert "Approval_Note.docx" not in str(output_file_a), "Explicit coding workflow must NEVER generate Approval_Note.docx!"
    assert output_file_a.endswith(".java"), f"Expected .java output file, got {output_file_a}"
    assert status_a == "COMPLETED", f"Expected status COMPLETED, got {status_a}"
    assert verification_a.get("status") == "passed", f"Expected verification passed, got {verification_a}"

    # -------------------------------------------------------------------------
    # Scenario B: Explicit Code Agent selection + Python prompt
    # -------------------------------------------------------------------------
    print("\n--- Running Scenario B: Explicit Code Agent + Python Prompt ---")
    task_id_b = f"TEST-ROUTING-PY-{uuid.uuid4().hex[:6]}"
    prompt_b = "Write and execute Python code to calculate the factorial of 5 and verify the result in the Docker Sandbox."
    
    run_res_b = client.post(f"/api/tasks/{task_id_b}/run", json={
        "task_id": task_id_b,
        "prompt": prompt_b,
        "file_names": [],
        "workflow_type": "coding"
    })
    assert run_res_b.status_code == 200, f"Task run failed: {run_res_b.text}"
    data_b = run_res_b.json()
    
    selected_agent_b = data_b.get("routing", {}).get("selected_agent")
    output_file_b = data_b.get("output_file")
    status_b = data_b.get("status")

    print(f"[Scenario B] Agent Activated: {selected_agent_b}")
    print(f"[Scenario B] Output File: {output_file_b}")
    print(f"[Scenario B] Status: {status_b}")

    assert selected_agent_b == "Coding Agent", f"Expected Coding Agent, got {selected_agent_b}"
    assert "Approval_Note.docx" not in str(output_file_b), "Explicit coding workflow must NEVER generate Approval_Note.docx!"
    assert output_file_b.endswith(".py"), f"Expected .py output file, got {output_file_b}"
    assert status_b == "COMPLETED", f"Expected status COMPLETED, got {status_b}"

    # -------------------------------------------------------------------------
    # Scenario C: No workflow selected + Java coding prompt
    # -------------------------------------------------------------------------
    print("\n--- Running Scenario C: Auto-routing Java Coding Prompt ---")
    task_id_c = f"TEST-ROUTING-AUTOJAVA-{uuid.uuid4().hex[:6]}"
    prompt_c = "sum of numbers in the array program in Java"
    
    run_res_c = client.post(f"/api/tasks/{task_id_c}/run", json={
        "task_id": task_id_c,
        "prompt": prompt_c,
        "file_names": [],
        "workflow_type": None
    })
    assert run_res_c.status_code == 200, f"Task run failed: {run_res_c.text}"
    data_c = run_res_c.json()
    
    selected_agent_c = data_c.get("routing", {}).get("selected_agent")
    output_file_c = data_c.get("output_file")
    status_c = data_c.get("status")

    print(f"[Scenario C] Agent Auto-routed: {selected_agent_c}")
    print(f"[Scenario C] Output File: {output_file_c}")
    print(f"[Scenario C] Status: {status_c}")

    assert selected_agent_c == "Coding Agent", f"Expected Coding Agent, got {selected_agent_c}"
    assert "Approval_Note.docx" not in str(output_file_c), "Coding workflow must NEVER generate Approval_Note.docx!"
    assert status_c == "COMPLETED", f"Expected status COMPLETED, got {status_c}"

    # -------------------------------------------------------------------------
    # Scenario D: Explicit Document workflow + document task
    # -------------------------------------------------------------------------
    print("\n--- Running Scenario D: Explicit Document Workflow ---")
    task_id_d = f"TEST-ROUTING-DOC-{uuid.uuid4().hex[:6]}"
    prompt_d = "Analyze the uploaded inspection report and prepare an approval recommendation."
    
    # Stage dummy inspection file for task
    from backend.config import UPLOADS_DIR
    task_dir_d = UPLOADS_DIR / task_id_d
    task_dir_d.mkdir(parents=True, exist_ok=True)
    (task_dir_d / "inspection_report.txt").write_text("Operating Pressure: 4.2 Bar. Vibration: 1.5 mm/s.", encoding="utf-8")

    run_res_d = client.post(f"/api/tasks/{task_id_d}/run", json={
        "task_id": task_id_d,
        "prompt": prompt_d,
        "file_names": ["inspection_report.txt"],
        "workflow_type": "document"
    })
    assert run_res_d.status_code == 200, f"Task run failed: {run_res_d.text}"
    data_d = run_res_d.json()
    
    selected_agent_d = data_d.get("routing", {}).get("selected_agent")
    output_file_d = data_d.get("output_file")

    print(f"[Scenario D] Agent Activated: {selected_agent_d}")
    print(f"[Scenario D] Output File: {output_file_d}")

    assert selected_agent_d in ["Document Agent", "Document / Inspection Agent", "Document Agent / Inspection Agent"], f"Expected Document Agent, got {selected_agent_d}"
    assert "Approval_Note" in str(output_file_d), f"Expected Approval_Note docx output, got {output_file_d}"

    # -------------------------------------------------------------------------
    # Scenario E: Explicit Multi-Modal Vision + image
    # -------------------------------------------------------------------------
    print("\n--- Running Scenario E: Explicit Multi-Modal Vision Workflow ---")
    task_id_e = f"TEST-ROUTING-VIS-{uuid.uuid4().hex[:6]}"
    prompt_e = "Inspect metallic component photograph for surface crazing micro-cracks."
    
    # Stage dummy image file for task
    task_dir_e = UPLOADS_DIR / task_id_e
    task_dir_e.mkdir(parents=True, exist_ok=True)
    # Create 100x100 white PNG image
    import base64
    tiny_png = base64.b64decode("iVBORw0KGgoAAAANSU5EUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII=")
    (task_dir_e / "crazing_01.png").write_bytes(tiny_png)

    run_res_e = client.post(f"/api/tasks/{task_id_e}/run", json={
        "task_id": task_id_e,
        "prompt": prompt_e,
        "file_names": ["crazing_01.png"],
        "workflow_type": "vision"
    })
    assert run_res_e.status_code == 200, f"Task run failed: {run_res_e.text}"
    data_e = run_res_e.json()
    
    selected_agent_e = data_e.get("routing", {}).get("selected_agent")
    print(f"[Scenario E] Agent Activated: {selected_agent_e}")

    assert selected_agent_e == "Vision Agent", f"Expected Vision Agent, got {selected_agent_e}"

    print("\n======================================================================")
    print("    ALL REGRESSION TESTS (A, B, C, D, E) PASSED CLEANLY & VERIFIED!    ")
    print("======================================================================")

if __name__ == "__main__":
    run_regression_tests()
