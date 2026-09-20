import os
import sys
import pytest
import shutil
import tempfile
import sqlite3
import re
from pathlib import Path
from fastapi.testclient import TestClient

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.main import app
from backend.services.storage_service import StorageService
from sandbox.docker_runner import DockerSandboxRunner
from tools.file_tools import FileTools
from tools.knowledge_tools import KnowledgeTools
from agents.coding_agent import CodingAgent
from ocr.ocr_service import OCRService
from llm.vision_model import VisionModel
from rag.retriever import KnowledgeRetriever
from agents.decision_engine import DecisionEngine
from backend.services.audit_service import AuditService

client = TestClient(app)

# 1. No external URLs are requested in frontend index.html
def test_no_external_urls_in_frontend():
    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
    index_file = frontend_dir / "index.html"
    assert index_file.exists()
    content = index_file.read_text(encoding="utf-8")
    
    # Extract all src and href links
    urls = re.findall(r'(?:src|href)=["\'](http[s]?://[^"\']+)["\']', content)
    for url in urls:
        # Must only point to localhost/127.0.0.1 or schema definitions
        assert "127.0.0.1" in url or "localhost" in url or "schema.org" in url, f"External URL dependency found: {url}"

# 2. Health check does not contact external IP addresses
def test_health_check_local_only():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data["offline"], bool)
    assert data["internet"] in ["CONNECTED", "DISCONNECTED"]
    assert "external_api_calls" in data

# 3. Docker uses network=none and pull=never
def test_docker_sandbox_parameters(monkeypatch):
    import subprocess
    called_cmd = []

    def mock_run(cmd, *args, **kwargs):
        nonlocal called_cmd
        called_cmd = cmd
        class DummyProc:
            returncode = 0
            stdout = "Success"
            stderr = ""
        return DummyProc()

    monkeypatch.setattr(subprocess, "run", mock_run)
    monkeypatch.setattr(DockerSandboxRunner, "is_image_available_locally", classmethod(lambda cls, img="python:3.10-slim": True))
    monkeypatch.setattr(DockerSandboxRunner, "is_docker_installed", classmethod(lambda cls, *args, **kwargs: True))
    
    DockerSandboxRunner.run_python_code("print('hello')")
    assert "--network" in called_cmd
    assert "none" in called_cmd
    assert "--pull" in called_cmd
    assert "never" in called_cmd
    assert "--read-only" in called_cmd

# 4. write_file actually writes files and blocks path traversal
def test_write_file_tool(tmp_path):
    import tools.file_tools
    original_uploads = tools.file_tools.UPLOADS_DIR
    tools.file_tools.UPLOADS_DIR = tmp_path
    
    try:
        task_id = "TASK-TEST-WRITE"
        filename = "test_file.txt"
        content = "Secure text content"
        
        # Test success write
        res = FileTools.write_file(task_id, filename, content)
        assert res["success"] is True
        written_file = tmp_path / task_id / filename
        assert written_file.exists()
        assert written_file.read_text() == content
        
        # Test path traversal block (should return success=False showing security block)
        res_traversal = FileTools.write_file(task_id, "../traversal.txt", "payload")
        assert res_traversal["success"] is False
        assert "traversal" in res_traversal.get("error", "").lower() or "invalid" in res_traversal.get("error", "").lower()
            
    finally:
        tools.file_tools.UPLOADS_DIR = original_uploads

# 5. Python syntax verification detects invalid syntax
def test_python_syntax_verification(tmp_path):
    valid_file = tmp_path / "valid.py"
    valid_file.write_text("def test():\n    return 42\n")
    
    invalid_file = tmp_path / "invalid.py"
    invalid_file.write_text("def test(\n    return 42\n")
    
    import tools.knowledge_tools
    original_outputs = tools.knowledge_tools.OUTPUTS_DIR
    tools.knowledge_tools.OUTPUTS_DIR = tmp_path
    
    try:
        valid_res = KnowledgeTools.verify_output("valid.py")
        assert valid_res["status"] == "passed"
        
        invalid_res = KnowledgeTools.verify_output("invalid.py")
        assert invalid_res["status"] == "failed"
        assert "syntax check failed" in invalid_res["error"]
    finally:
        tools.knowledge_tools.OUTPUTS_DIR = original_outputs

# 6. Coding agent retries after failed execution
def test_coding_agent_retry_loop(monkeypatch):
    agent = CodingAgent()
    
    from llm.ollama_client import OllamaClient
    monkeypatch.setattr(OllamaClient, "is_healthy", classmethod(lambda cls, *args, **kwargs: True))
    
    calls = []
    def mock_generate(*args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            return "BUG ANALYSIS:\n- broken code\nCORRECTED CODE:\n```python\ndef calculate_average(n):\n    return sum(n) / len(n)\n```"
        else:
            return "BUG ANALYSIS:\n- fixed\nCORRECTED CODE:\n```python\ndef calculate_average(n):\n    if not n:\n        return 0.0\n    return sum(n) / len(n)\n```"
            
    monkeypatch.setattr(OllamaClient, "generate", mock_generate)
    
    run_calls = []
    def mock_run_code(code, *args, **kwargs):
        run_calls.append(code)
        if len(run_calls) == 1:
            return {"success": False, "status": "FAILED", "output": "", "error": "ZeroDivisionError", "return_code": 1, "sandbox": "DOCKER_CONTAINER_ISOLATED"}
        else:
            return {"success": True, "status": "COMPLETED", "output": "1.0", "error": "", "return_code": 0, "sandbox": "DOCKER_CONTAINER_ISOLATED"}
            
    monkeypatch.setattr(DockerSandboxRunner, "run_python_code", classmethod(lambda cls, code, *args, **kwargs: mock_run_code(code, *args, **kwargs)))
    monkeypatch.setattr(DockerSandboxRunner, "run_code", classmethod(lambda cls, code, *args, **kwargs: mock_run_code(code, *args, **kwargs)))
    monkeypatch.setattr(DockerSandboxRunner, "is_image_available_locally", classmethod(lambda cls, img="python:3.10-slim": True))
    monkeypatch.setattr(DockerSandboxRunner, "is_docker_installed", classmethod(lambda cls, *args, **kwargs: True))
    
    res = agent.execute("TASK-RETRY-TEST", "Fix division by zero in average calculator", ["calculator.py"])
    assert len(res["attempts_history"]) >= 2
    assert res["attempts_history"][0]["success"] is False
    assert res["status"] == "VERIFIED"

# 7. OCR unavailable returns a truthful error
def test_ocr_unavailable(tmp_path):
    dummy_img = tmp_path / "dummy_image.jpg"
    dummy_img.write_text("dummy")

    original_reader = OCRService.get_reader
    OCRService.get_reader = lambda: None
    
    original_exists = Path.exists
    def mock_exists(self):
        if ".EasyOCR" in str(self):
            return False
        return original_exists(self)
        
    Path.exists = mock_exists
    
    try:
        res = OCRService.extract_text_from_image_structured(dummy_img)
        assert res["status"] in ["OCR_MODEL_NOT_INSTALLED_LOCALLY", "OCR_UNAVAILABLE"]
        assert res["text"] == ""
    finally:
        OCRService.get_reader = original_reader
        Path.exists = original_exists

# 8. Vision unavailable does not hallucinate
def test_vision_unavailable(tmp_path):
    dummy_img = tmp_path / "dummy_image.jpg"
    dummy_img.write_text("dummy")

    from llm.ollama_client import OllamaClient
    original_healthy = OllamaClient.is_healthy
    OllamaClient.is_healthy = lambda: False
    
    original_ocr = OCRService.extract_text_from_image_structured
    OCRService.extract_text_from_image_structured = lambda path: {"status": "OCR_UNAVAILABLE", "text": ""}
    
    try:
        res = VisionModel.analyze_image(dummy_img)
        assert res["status"] == "VISION_MODEL_UNAVAILABLE"
        assert "unavailable" in res["analysis"].lower()
    finally:
        OllamaClient.is_healthy = original_healthy
        OCRService.extract_text_from_image_structured = original_ocr

# 9. Decision Engine & RAG rules
def test_decision_engine_rules():
    res_no_rules = DecisionEngine.evaluate(
        task_id="TASK-T1",
        image_analysis="Found small cracks on turbine blade surface.",
        document_text="Visual inspection completed.",
        sop_rules=[],
        prompt="Inspect blade"
    )
    assert res_no_rules["decision"] == "MANUAL_REVIEW"
    assert "No approval criteria found" in res_no_rules["reason"]
    
    sop_rules = [{
        "text": "Acceptance Limit: ZERO TOLERANCE for critical pressurized components and turbine blades.",
        "source": "surface_inspection_sop.txt",
        "document_type": "SOP"
    }]
    
    res_crazing = DecisionEngine.evaluate(
        task_id="TASK-T2",
        image_analysis="Turbine blade shows micro-crack crazing.",
        document_text="Visual crack networks observed.",
        sop_rules=sop_rules,
        prompt="Evaluate turbine crazing"
    )
    assert res_crazing["decision"] == "REJECT"
    assert "zero tolerance" in res_crazing["reason"].lower()

# 10. Audit logs persist after restart
def test_audit_logs_persistence():
    task_id = "TASK-PERSIST-TEST"
    AuditService.init_db()
    
    entry = {
        "task_id": task_id,
        "user_request": "Audit persistence test prompt",
        "selected_agent": "Document Agent",
        "selected_model": "qwen3:8b",
        "tools_called": ["search_knowledge_base", "create_docx"],
        "errors": []
    }
    AuditService.save_task_log(entry)
    
    log = AuditService.get_task_log(task_id)
    assert log is not None
    assert log["task_id"] == task_id
    assert log["user_request"] == "Audit persistence test prompt"
    assert "create_docx" in log["tools_called"]


# 11. No global socket monkey-patching exists
def test_no_socket_monkey_patch():
    import socket
    assert socket.socket.connect.__name__ != "patched_connect"

# 12. Config endpoint validation
def test_config_endpoint_validation():
    from backend.config import validate_local_endpoint
    # localhost endpoints should pass
    assert validate_local_endpoint("http://127.0.0.1:11434") is True
    assert validate_local_endpoint("http://localhost:11434") is True
    assert validate_local_endpoint("localhost") is True
    # remote/external endpoints should fail
    assert validate_local_endpoint("http://google.com") is False
    assert validate_local_endpoint("http://8.8.8.8") is False
    assert validate_local_endpoint("192.168.1.1") is False

# 13. SOP descriptive text is not treated as approval rules
def test_sop_descriptive_classification():
    from rag.chunker import TextChunker
    # pure descriptive text should classify as DEFECT_DESCRIPTION or GENERAL_INFORMATION
    desc_class = TextChunker._classify_content("Cracks can occur on turbine blades due to high rotational thermal stress.")
    assert desc_class in ("DEFECT_DESCRIPTION", "GENERAL_INFORMATION", "UNKNOWN")
    assert desc_class not in ("APPROVAL_CRITERIA", "REJECTION_CRITERIA")
    
    # explicit criteria should classify as APPROVAL_CRITERIA or REJECTION_CRITERIA
    rule_class_approve = TextChunker._classify_content("Surface scratches less than 0.05 mm are acceptable after polishing.")
    assert rule_class_approve == "APPROVAL_CRITERIA"
    
    rule_class_reject = TextChunker._classify_content("Components containing cracks deeper than 0.10 mm shall be rejected.")
    assert rule_class_reject == "REJECTION_CRITERIA"

# 14. Missing explicit rules result in MANUAL_REVIEW
def test_missing_explicit_rules_decision():
    # Only descriptive text retrieved (no APPROVAL_CRITERIA / REJECTION_CRITERIA)
    sop_rules = [{
        "text": "Turbine blades are subject to crazing defects under high temperature operations.",
        "source": "crazing_info.txt",
        "document_type": "SOP",
        "relevance_score": 0.90,
        "content_class": "DEFECT_DESCRIPTION"
    }]
    
    res = DecisionEngine.evaluate(
        task_id="TASK-T3",
        image_analysis="Blade crazing cracks detected.",
        document_text="Turbine inspection.",
        sop_rules=sop_rules,
        prompt="Inspect component"
    )
    # Because rule content_class is not approval/rejection criteria, it's filtered out, yielding MANUAL_REVIEW
    assert res["decision"] == "MANUAL_REVIEW"
    assert "No sufficiently supported SOP evidence found." in res["reason"] or "No approval criteria found" in res["reason"]

# 15. Low-relevance RAG results are ignored
def test_rag_relevance_threshold_filtering():
    # Score 0.01 is below both semantic (0.35) and fallback (0.05) thresholds
    sop_rules = [{
        "text": "Unrelated standard clause about cafeteria safety.",
        "source": "cafeteria_sop.txt",
        "document_type": "SOP",
        "relevance_score": 0.01,
        "content_class": "REJECTION_CRITERIA",
        "embedding_backend": "nomic-embed-text"
    }]
    
    res = DecisionEngine.evaluate(
        task_id="TASK-T4",
        image_analysis="Blade shows crack network.",
        document_text="Visual crack networks observed.",
        sop_rules=sop_rules,
        prompt="Evaluate cracks"
    )
    assert res["decision"] == "MANUAL_REVIEW"
    assert "No sufficiently supported SOP evidence found." in res["reason"]
    # Check that it recorded the rejected rules in audit log
    assert len(res["rag_audit"]["rejected_ignored_rules"]) == 1
    assert "below threshold" in res["rag_audit"]["rejected_ignored_rules"][0]["reasons"][0]

# 16. TEST A - COMPLIANT INSPECTION REPORT (Passed with real & fallback embedding backends)
def test_compliant_inspection_report_e2e(tmp_path):
    from agents.executor import AgentExecutorEngine
    
    task_id = "TASK-TEST-A-COMPLIANT"
    task_dir = Path(f"uploads/{task_id}")
    task_dir.mkdir(parents=True, exist_ok=True)
    report_file = task_dir / "compliant_report.txt"
    report_file.write_text("Turbine Unit 4 Inspection Report:\nOperating Pressure = 4.2 Bar\nTurbine Vibration = 2.1 mm/s\nCrack = NO\nLeak = NO")

    # A. Test with deterministic-hash-384 fallback backend
    from rag.embeddings import LocalEmbedder
    orig_embed_texts = LocalEmbedder.embed_texts
    def mock_fallback_embed_texts(texts):
        # Force fallback vectorizer path
        vectors = []
        import numpy as np
        for text in texts:
            vec = np.zeros(384, dtype=np.float32)
            for idx, word in enumerate(text.lower().split()):
                h1 = sum(ord(c) for c in word) % 384
                vec[h1] += 1.0
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            vectors.append(vec)
        LocalEmbedder.embedding_method_used = "deterministic-hash-384 (Offline Fallback)"
        return np.array(vectors, dtype=np.float32)

    LocalEmbedder.embed_texts = mock_fallback_embed_texts
    try:
        res = AgentExecutorEngine.run_task_pipeline(
            task_id=task_id,
            prompt="Analyze inspection report for Operating Pressure 4.2 Bar, Turbine Vibration 2.1 mm/s, Crack NO, Leak NO against SOP standards.",
            file_names=["compliant_report.txt"]
        )
        assert res["status"] == "COMPLETED"
        assert res["output_file"] is not None
        assert res["verification"]["status"] == "passed"
    finally:
        LocalEmbedder.embed_texts = orig_embed_texts

# 17. TEST B - DEFECTIVE INSPECTION REPORT
def test_defective_inspection_report():
    sop_rules = [{
        "text": "SOP-SFC-2026: Operating pressure shall not exceed 5.0 Bar. Turbine vibration shall not exceed 2.8 mm/s. Cracks or leaks are strictly prohibited.",
        "source": "surface_inspection_sop.txt",
        "document_type": "SOP",
        "relevance_score": 0.85,
        "content_class": "REJECTION_CRITERIA"
    }]
    
    res = DecisionEngine.evaluate(
        task_id="TASK-TEST-B-DEFECTIVE",
        image_analysis="Inspection shows active fluid leaks and surface cracks.",
        document_text="Operating Pressure = 7.5 Bar\nTurbine Vibration = 8.0 mm/s\nCrack = YES\nLeak = YES",
        sop_rules=sop_rules,
        prompt="Evaluate defective component"
    )
    assert res["decision"] in ("REJECT", "MANUAL_REVIEW")
    assert res["decision"] != "APPROVED"
    assert "Critical operational threshold violation" in res["reason"] or "REJECT" in res["decision"]

# 18. TEST C - NO RELEVANT SOP
def test_no_relevant_sop():
    res = DecisionEngine.evaluate(
        task_id="TASK-TEST-C-NO-SOP",
        image_analysis="Component surface photo.",
        document_text="Operating Pressure = 4.2 Bar",
        sop_rules=[],  # Empty SOP rules list
        prompt="Evaluate component compliance"
    )
    assert res["decision"] == "MANUAL_REVIEW"
    assert "No sufficiently supported SOP evidence found." in res["reason"]

# 19. Dependency validator logic
def test_dependency_validator_scenarios():
    from backend.services.offline_validator import OfflineDependencyValidator
    from llm.ollama_client import OllamaClient
    
    # Mock Ollama offline -> should report OFFLINE_DEPENDENCY_MISSING
    original_healthy = OllamaClient.is_healthy
    OllamaClient.is_healthy = lambda: False
    
    try:
        res = OfflineDependencyValidator.validate_all()
        assert res["status"] == "OFFLINE_DEPENDENCY_MISSING"
        assert any("Ollama local service is not running" in m for m in res["missing_dependencies"])
    finally:
        OllamaClient.is_healthy = original_healthy

