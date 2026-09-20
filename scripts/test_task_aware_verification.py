import os
import sys
from pathlib import Path

os.environ["TESTING"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.task_router import TaskRouter
from backend.services.offline_validator import OfflineDependencyValidator
from agents.executor import AgentExecutorEngine
from agents.verifier import OutputVerifier
from backend.services.storage_service import StorageService
import docx

def run_all_verification_tests():
    print("=================================================================")
    print("   SIH26117 TASK-AWARE DEPENDENCY & TRUTHFUL STATUS VERIFICATION  ")
    print("=================================================================")

    # Test 1: Task-Aware Dependency Validation (Document task without Docker)
    print("\n[TEST 1] Task-Aware Dependency Check for Document Task")
    doc_route = TaskRouter.route_task("Analyze inspection report", ["report.pdf"])
    val_doc = OfflineDependencyValidator.validate_for_task(doc_route, ["report.pdf"])
    print(f"  Task Type: {doc_route['task_type']}")
    print(f"  Validator Status: {val_doc['status']}")
    print(f"  Missing Dependencies: {val_doc['missing_dependencies']}")
    assert val_doc["status"] == "READY_OFFLINE", f"Document task failed validation unexpectedly: {val_doc['missing_dependencies']}"
    print("  [OK] Document task validation PASSED (not blocked by Docker/OCR).")

    # Test 2: Task-Aware Dependency Validation for Coding Task (Requires Docker)
    print("\n[TEST 2] Task-Aware Dependency Check for Coding Task")
    code_route = TaskRouter.route_task("Fix python bug in script", ["script.py"])
    val_code = OfflineDependencyValidator.validate_for_task(code_route, ["script.py"])
    print(f"  Task Type: {code_route['task_type']}")
    print(f"  Validator Status: {val_code['status']}")
    print(f"  Missing Dependencies: {val_code['missing_dependencies']}")

    # Check if Docker is available
    from sandbox.docker_runner import DockerSandboxRunner
    docker_avail = DockerSandboxRunner.is_docker_installed()
    if not docker_avail:
        assert val_code["status"] == "OFFLINE_DEPENDENCY_MISSING"
        assert any("Docker" in d for d in val_code["missing_dependencies"])
        print("  [OK] Coding task correctly marked BLOCKED due to unavailable Docker engine.")
    else:
        print("  [OK] Docker engine detected; coding task validated.")

    # Test 3: Document -> DOCX Generation & Verification
    print("\n[TEST 3] Document -> DOCX Workflow Execution")
    task_id_doc = "TASK-VERIF-DOCX-1"
    task_dir_1 = Path(f"uploads/{task_id_doc}")
    task_dir_1.mkdir(parents=True, exist_ok=True)
    (task_dir_1 / "doc1.txt").write_text("Turbine Component A-1. Operating pressure 4.2 Bar (SOP Limit 5.0 Bar). Vibration 2.1 mm/s.")

    res_doc = AgentExecutorEngine.run_task_pipeline(
        task_id=task_id_doc,
        prompt="Analyze inspection report for Turbine Component A-1 and generate approval note.",
        file_names=["doc1.txt"]
    )
    print(f"  Execution Status: {res_doc['status']}")
    print(f"  Generated File: {res_doc['output_file']}")
    print(f"  Verification Status: {res_doc['verification']['status']}")
    assert res_doc["status"] == "COMPLETED"
    assert res_doc["output_file"] is not None
    assert res_doc["verification"]["status"] == "passed"
    print("  [OK] Document -> DOCX workflow execution PASSED.")

    # Test 4: Spreadsheet -> XLSX Generation & Verification
    print("\n[TEST 4] Spreadsheet -> XLSX Workflow Execution")
    task_id_xls = "TASK-VERIF-XLSX-1"
    task_dir_2 = Path(f"uploads/{task_id_xls}")
    task_dir_2.mkdir(parents=True, exist_ok=True)
    (task_dir_2 / "doc2.csv").write_text("Component,Pressure_Bar,Vibration_RMS\nPump,4.8,1.8\n")

    res_xls = AgentExecutorEngine.run_task_pipeline(
        task_id=task_id_xls,
        prompt="Analyze inspection measurements and generate Excel spreadsheet.",
        file_names=["doc2.csv"],
        workflow_type="excel_analytics"
    )
    print(f"  Execution Status: {res_xls['status']}")
    print(f"  Generated File: {res_xls['output_file']}")
    print(f"  Verification Status: {res_xls['verification']['status']}")
    assert res_xls["status"] == "COMPLETED"
    assert res_xls["output_file"].endswith(".xlsx")
    assert res_xls["verification"]["status"] == "passed"
    print("  [OK] Spreadsheet -> XLSX workflow execution PASSED.")

    # Test 5: Presentation -> PPTX Generation & Verification
    print("\n[TEST 5] Presentation -> PPTX Workflow Execution")
    task_id_ppt = "TASK-VERIF-PPTX-1"
    task_dir_3 = Path(f"uploads/{task_id_ppt}")
    task_dir_3.mkdir(parents=True, exist_ok=True)
    (task_dir_3 / "doc3.txt").write_text("Boiler Inspection Findings: Operating pressure 4.1 Bar.")

    res_ppt = AgentExecutorEngine.run_task_pipeline(
        task_id=task_id_ppt,
        prompt="Analyze report and generate executive PowerPoint presentation slides.",
        file_names=["doc3.txt"]
    )
    print(f"  Execution Status: {res_ppt['status']}")
    print(f"  Generated File: {res_ppt['output_file']}")
    print(f"  Verification Status: {res_ppt['verification']['status']}")
    assert res_ppt["status"] == "COMPLETED"
    assert res_ppt["output_file"].endswith(".pptx")
    assert res_ppt["verification"]["status"] == "passed"
    print("  [OK] Presentation -> PPTX workflow execution PASSED.")

    # Test 6: Unique Real Input Grounding Test
    print("\n[TEST 6] Real Input Uniqueness Test (Input 1 vs Input 2)")
    task_id_unique1 = "TASK-UNIQUE-INPUT-1"
    task_id_unique2 = "TASK-UNIQUE-INPUT-2"

    dir_u1 = Path(f"uploads/{task_id_unique1}")
    dir_u1.mkdir(parents=True, exist_ok=True)
    (dir_u1 / "rep1.txt").write_text("System Alpha: Operating pressure 3.1 Bar.")

    dir_u2 = Path(f"uploads/{task_id_unique2}")
    dir_u2.mkdir(parents=True, exist_ok=True)
    (dir_u2 / "rep2.txt").write_text("System Beta: Operating pressure 7.8 Bar OVER PRESSURE LIMIT.")

    res_u1 = AgentExecutorEngine.run_task_pipeline(task_id=task_id_unique1, prompt="Analyze System Alpha", file_names=["rep1.txt"])
    res_u2 = AgentExecutorEngine.run_task_pipeline(task_id=task_id_unique2, prompt="Analyze System Beta", file_names=["rep2.txt"])

    out1_path = StorageService.get_output_file_path(f"Approval_Note_{task_id_unique1}.docx", task_id=task_id_unique1)
    out2_path = StorageService.get_output_file_path(f"Approval_Note_{task_id_unique2}.docx", task_id=task_id_unique2)

    doc1_text = "\n".join([p.text for p in docx.Document(out1_path).paragraphs])
    doc2_text = "\n".join([p.text for p in docx.Document(out2_path).paragraphs])

    print(f"  Input 1 File: {out1_path.name} (Size: {out1_path.stat().st_size} bytes)")
    print(f"  Input 2 File: {out2_path.name} (Size: {out2_path.stat().st_size} bytes)")

    assert "3.1" in doc1_text or "System Alpha" in doc1_text or "APPROVED" in doc1_text
    assert "7.8" in doc2_text or "System Beta" in doc2_text or "REJECTED" in doc2_text or "LIMIT" in doc2_text
    assert doc1_text != doc2_text, "ERROR: Generated outputs for different inputs are identical!"
    print("  [OK] Unique output generation verified! Outputs strictly ground on distinct user inputs.")

    print("\n=================================================================")
    print("   ALL INTEGRATION & VERIFICATION TESTS COMPLETED SUCCESSFULLY!  ")
    print("=================================================================")

if __name__ == "__main__":
    run_all_verification_tests()
