import os
import sys
import pytest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from backend.main import app
from backend.services.storage_service import StorageService
from agents.task_router import TaskRouter
from agents.model_router import ModelRouter
from rag.parser import PDFParser
from ocr.ocr_service import OCRService
from rag.embeddings import LocalEmbedder
from rag.retriever import KnowledgeRetriever
from tools.document_tools import DocumentTools
from tools.knowledge_tools import KnowledgeTools
from tools.code_tools import CodeTools
from tools.registry import ToolRegistry
from mcp.client import MCPClient
from backend.services.audit_service import AuditService
from agents.executor import AgentExecutorEngine
from agents.verifier import OutputVerifier

client = TestClient(app)

# 1. Health & Offline System Checks
def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "offline" in data
    assert "ollama" in data
    assert "rag" in data
    assert "docker" in data
    assert data["external_api_calls"] == 0

def test_offline_status():
    response = client.get("/offline/status")
    assert response.status_code == 200
    data = response.json()
    assert data["backend"] == "LOCAL ✓"
    assert data["external_api_calls"] == 0
    assert data["internet"] in ["DISCONNECTED", "CONNECTED"]

# 2. Filesystem Security & Safe Path Traversal Protection
def test_path_traversal_protection():
    with pytest.raises(Exception):
        StorageService.validate_safe_path("../../etc/passwd", Path("C:/tmp"))

# 3. Task & Model Routing
def test_task_and_model_routing():
    # Document Task
    doc_route = TaskRouter.route_task("Analyze inspection report", ["inspection_report.pdf"])
    assert "Document Agent" in doc_route["selected_agent"]
    assert doc_route["task_type"] == "document_analysis"

    # Vision Task
    vis_route = TaskRouter.route_task("Inspect photo for crack", ["photo.jpg"])
    assert "Vision Agent" in vis_route["selected_agent"]
    assert vis_route["task_type"] == "vision_analysis"

    # Multi-Modal Task
    multi_route = TaskRouter.route_task("Analyze report and photo", ["report.pdf", "photo.jpg"])
    assert "Document Agent" in multi_route["selected_agent"]
    assert "Vision Agent" in multi_route["selected_agent"]
    assert multi_route["task_type"] == "multi_modal_inspection"

    # Coding Task
    code_route = TaskRouter.route_task("Fix bug in python script", ["script.py"])
    assert "Coding Agent" in code_route["selected_agent"]
    assert code_route["task_type"] == "coding_task"

    # Model Router capability checks
    text_model = ModelRouter.select_model_for_capability("document")
    assert "qwen3" in text_model["model_id"] or "qwen" in text_model["model_id"]

    code_model = ModelRouter.select_model_for_capability("code")
    assert "coder" in code_model["model_id"]

    vision_model = ModelRouter.select_model_for_capability("vision")
    assert "vl" in vision_model["model_id"]

# 4. File Upload
def test_file_upload(tmp_path):
    test_file = tmp_path / "test_doc.txt"
    test_file.write_text("Sample inspection report text")

    with open(test_file, "rb") as f:
        response = client.post("/upload", files={"files": ("test_doc.txt", f, "text/plain")})

    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert "test_doc.txt" in data["uploaded_files"]

# 5. PDF & Document Extraction
def test_document_extraction(tmp_path):
    txt_file = tmp_path / "sample.txt"
    txt_file.write_text("Turbine pressure 4.2 Bar normal")
    res = DocumentTools.extract_text(txt_file)
    assert "4.2 Bar" in res["text"]

# 6. Local RAG & Vector Embeddings
def test_local_embeddings_and_rag():
    vectors = LocalEmbedder.embed_texts(["Inspection SOP safety limits", "Turbine pressure guidelines"])
    assert len(vectors) == 2
    assert len(vectors[0]) > 0

    retriever = KnowledgeRetriever()
    results = retriever.search_knowledge("pressure SOP limit", top_k=3)
    assert isinstance(results, list)

# 7. MCP Tool Architecture & Tool Execution
def test_mcp_tool_layer():
    tools = MCPClient.list_tools()
    tool_names = [t["name"] for t in tools]
    assert "extract_text" in tool_names
    assert "create_docx" in tool_names
    assert "create_xlsx" in tool_names
    assert "create_pptx" in tool_names
    assert "calculate" in tool_names
    assert "run_python_sandboxed" in tool_names

    # Test safe calculation tool
    calc_res = MCPClient.call_tool("calculate", {"expression": "5.0 - 4.2"})
    assert calc_res["success"] is True
    assert round(calc_res["data"]["result"], 2) == 0.80

# 8. Document Generation (.docx, .xlsx, .pptx)
def test_document_generators(tmp_path):
    # DOCX
    docx_path = DocumentTools.generate_docx(
        task_id="TASK-TEST-DOCX",
        title="INSPECTION APPROVAL NOTE",
        subject="Test Inspection Note",
        background="Local test run",
        findings=["Finding: Pressure 4.2 Bar"],
        sop_requirements=["SOP-1: Max 5 Bar"],
        analysis="Analysis verified compliant",
        recommendation="APPROVED",
        supporting_sources=["inspection_sop.pdf"],
        verification_status="VERIFICATION PASSED ✓"
    )
    assert docx_path.exists()

    # XLSX
    xlsx_path = DocumentTools.generate_xlsx(
        task_id="TASK-TEST-XLSX",
        title="INSPECTION DATA ANALYSIS",
        output_filename="Test_Analysis.xlsx"
    )
    assert xlsx_path.exists()

    # PPTX
    pptx_path = DocumentTools.generate_pptx(
        task_id="TASK-TEST-PPTX",
        title="TECHNICAL PRESENTATION",
        output_filename="Test_Presentation.pptx"
    )
    assert pptx_path.exists()

# 9. Output Verifier
def test_output_verifier(tmp_path):
    test_document_generators(tmp_path)
    docx_verify = OutputVerifier.verify("TASK-TEST-DOCX/Approval_Note.docx", task_type="document_analysis", rag_sources=[{"source": "sop.pdf"}])
    assert docx_verify["status"] == "passed"
    assert len(docx_verify["checks"]) > 0

# 10. Full End-to-End Pipeline Integration Test
def test_full_pipeline_integration():
    task_id = "TASK-2026-E2E-TEST"
    task_dir = Path(f"uploads/{task_id}")
    task_dir.mkdir(parents=True, exist_ok=True)
    report_file = task_dir / "inspection_report.txt"
    report_file.write_text("Component A-102 inspection report. Operating pressure 4.2 Bar. Vibration RMS 2.1 mm/s.")

    result = AgentExecutorEngine.run_task_pipeline(
        task_id=task_id,
        prompt="Analyze inspection report, evaluate pressure and vibration against SOP limits, and prepare approval recommendation",
        file_names=["inspection_report.txt"]
    )

    assert result["status"] == "COMPLETED"
    assert result["output_file"] is not None
    assert result["verification"]["status"] == "passed"

    # Verify SQLite Audit DB record
    log = AuditService.get_task_log(task_id)
    assert log is not None
    assert log["task_id"] == task_id
    assert "create_docx" in log["tools_called"] or "generate_docx" in log["tools_called"]
