from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class UploadResponse(BaseModel):
    task_id: str
    uploaded_files: List[str]
    message: str

class TaskRequest(BaseModel):
    task_id: str
    file_names: List[str] = []
    prompt: str
    workflow_type: Optional[str] = None

class TaskRoutingResponse(BaseModel):
    task_type: str
    selected_agent: str
    selected_model: str
    reason: str
    visual_detected: bool = False

class PlanStep(BaseModel):
    step_number: int
    title: str
    description: str
    status: str = "PENDING"  # PENDING, RUNNING, COMPLETED, FAILED
    result: Optional[str] = None

class ExecutionPlan(BaseModel):
    goal: str
    steps: List[PlanStep]

class RAGSource(BaseModel):
    filename: str
    page: int
    relevance_score: float
    snippet: str

class VerificationCheck(BaseModel):
    status: str  # passed / failed
    checks: List[str]
    details: Optional[Dict[str, Any]] = None

class TaskStatusResponse(BaseModel):
    task_id: str
    status: str  # PENDING, IN_PROGRESS, COMPLETED, FAILED
    prompt: str
    uploaded_files: List[str] = []
    routing: Optional[TaskRoutingResponse] = None
    plan: Optional[ExecutionPlan] = None
    rag_sources: List[RAGSource] = []
    output_file: Optional[str] = None
    verification: Optional[VerificationCheck] = None
    errors: List[str] = []

class OfflineStatusResponse(BaseModel):
    backend: str = "LOCAL ✓"
    llm: str = "LOCAL ✓"
    embeddings: str = "LOCAL ✓"
    vector_db: str = "LOCAL ✓"
    ocr: str = "LOCAL ✓"
    agents: str = "LOCAL ✓"
    measured_external_api_calls: int = 0
    external_api_calls: int = 0
    internet: str = "DISCONNECTED"

class RAGSearchRequest(BaseModel):
    query: str
    top_k: int = 5

class RAGSearchResponse(BaseModel):
    query: str
    results: List[RAGSource]

class AuditLogEntry(BaseModel):
    task_id: str
    timestamp: str
    user_request: str
    uploaded_files: List[str]
    selected_agent: str
    selected_model: str
    routing_reason: str
    execution_steps: List[Dict[str, Any]]
    rag_sources: List[Dict[str, Any]]
    tools_called: List[str]
    generated_files: List[str]
    verification_result: Dict[str, Any]
    errors: List[str]
