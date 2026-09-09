from fastapi import APIRouter
from llm.model_registry import ModelRegistry
from tools.registry import ToolRegistry

router = APIRouter()

@router.get("/models")
@router.get("/api/models")
def get_models():
    return ModelRegistry.list_models()

@router.get("/agents")
@router.get("/api/agents")
def get_agents():
    return [
        {
            "id": "document_agent",
            "name": "Document Agent",
            "type": "document_intelligence",
            "assigned_model": "Qwen 3 8B",
            "description": "Analyzes PDFs, reports, compliance documents, and approval notes.",
            "status": "AVAILABLE"
        },
        {
            "id": "vision_agent",
            "name": "Vision Agent",
            "type": "computer_vision",
            "assigned_model": "Qwen 2.5-VL 3B",
            "description": "Analyzes photographs, surface defects, and visual inspection media.",
            "status": "AVAILABLE"
        },
        {
            "id": "coding_agent",
            "name": "Coding Agent",
            "type": "code_intelligence",
            "assigned_model": "Qwen 2.5 Coder 7B",
            "description": "Detects bugs, writes code corrections, and validates in Docker sandbox.",
            "status": "AVAILABLE"
        }
    ]

@router.get("/workflows")
@router.get("/api/workflows")
def get_workflows():
    return [
        {
            "id": "multi_modal_inspection",
            "name": "Multi-Modal Industrial Inspection (Main Demo)",
            "description": "Understand -> Route -> Document & Photo Extract -> RAG Search -> Synthesis -> DOCX -> Verification"
        },
        {
            "id": "code_debug_sandbox",
            "name": "Python Code Debugging & Sandbox (Demo 2)",
            "description": "Understand -> AST Analyze -> Qwen2.5-Coder Fix -> Docker Sandbox Tests -> Verify"
        },
        {
            "id": "document_analysis",
            "name": "Document QA & Compliance Analysis",
            "description": "Read -> Extract -> Local RAG Search -> Synthesis -> Approval_Note.docx -> Verify"
        },
        {
            "id": "spreadsheet_generation",
            "name": "Inspection Analytics Table (.xlsx)",
            "description": "Extract -> Calculations Evaluated -> openpyxl Generation -> Verification"
        },
        {
            "id": "presentation_generation",
            "name": "Executive Slide Deck (.pptx)",
            "description": "Extract -> Synthesize Outline -> python-pptx Generation -> Verification"
        }
    ]

@router.get("/mcp/tools")
@router.get("/api/mcp/tools")
def get_mcp_tools():
    from mcp.client import MCPClient
    return {"tools": MCPClient.list_tools()}
