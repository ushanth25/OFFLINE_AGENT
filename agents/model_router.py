from pathlib import Path
from typing import List, Dict, Any, Optional
from backend.config import (
    OLLAMA_TEXT_MODEL,
    OLLAMA_CODE_MODEL,
    OLLAMA_PLANNER_MODEL,
    OLLAMA_VISION_MODEL,
    OLLAMA_EMBED_MODEL
)

class ModelRouter:
    """
    Intelligent Model Router for the Sovereign AI Workbench.
    Inspects user goals, subtasks, and attached file types to assign the exact
    local model capability required for each stage of execution.

    Model Capabilities:
    - DOCUMENT/TEXT SYNTHESIS -> Qwen 3 8B (qwen3:8b)
    - VISION/IMAGE ANALYSIS   -> Qwen 2.5-VL 3B (qwen2.5vl:3b)
    - CODING/DEBUGGING/PLAN   -> Qwen 2.5-Coder 7B (qwen2.5-coder:7b)
    - RAG EMBEDDINGS          -> nomic-embed-text (0.14B)
    """

    @classmethod
    def select_model_for_capability(cls, capability: str) -> Dict[str, str]:
        capability_lower = capability.lower()
        if any(k in capability_lower for k in ["vision", "image", "photo", "defect", "visual"]):
            return {
                "model_id": OLLAMA_VISION_MODEL,
                "name": "Qwen 2.5-VL 3B",
                "capability": "multimodal_vision",
                "role": "Photographic inspection, surface defect identification, visual OCR"
            }
        elif any(k in capability_lower for k in ["code", "coding", "python", "script", "debug", "test", "program"]):
            return {
                "model_id": OLLAMA_CODE_MODEL,
                "name": "Qwen 2.5 Coder 7B",
                "capability": "code_intelligence",
                "role": "Code analysis, bug fixing, test harness creation, sandboxed verification"
            }
        elif any(k in capability_lower for k in ["embed", "embedding", "rag", "vector", "similarity"]):
            return {
                "model_id": OLLAMA_EMBED_MODEL,
                "name": "nomic-embed-text",
                "capability": "vector_embedding",
                "role": "Dense vector retrieval and semantic indexing"
            }
        elif any(k in capability_lower for k in ["plan", "planner", "orchestrat"]):
            return {
                "model_id": "deterministic_safety_planner",
                "name": "Deterministic Safety Planner",
                "capability": "step_planning",
                "role": "Deterministic step-by-step safety planning and tool orchestration"
            }
        else:
            return {
                "model_id": OLLAMA_TEXT_MODEL,
                "name": "Qwen 3 8B",
                "capability": "text_reasoning",
                "role": "Document analysis, compliance auditing, reasoning synthesis & approval drafting"
            }

    @classmethod
    def route_execution_stages(cls, task_type: str, file_names: List[str], prompt: str) -> List[Dict[str, Any]]:
        """
        Builds the complete multi-stage execution model mapping for combined workflows.
        """
        stages = []
        prompt_lower = prompt.lower()
        
        has_images = any(Path(f).suffix.lower() in [".jpg", ".jpeg", ".png", ".bmp", ".webp"] for f in file_names) or any(k in prompt_lower for k in ["image", "photo", "defect", "crack", "corrosion", "pitting", "crazing", "inclusion"])
        has_code = any(Path(f).suffix.lower() in [".py", ".sh", ".js", ".ts"] for f in file_names) or any(k in prompt_lower for k in ["code", "bug", "python", "error", "fix", "debug", "script"])
        has_math = any(k in prompt_lower for k in ["calculate", "formula", "arithmetic", "density", "compute", "numerical"])
        has_xlsx = any(k in prompt_lower for k in ["excel", "xlsx", "spreadsheet", "table analysis", "sheet"])
        has_pptx = any(k in prompt_lower for k in ["presentation", "powerpoint", "pptx", "slide", "slides"])

        # 1. Understanding & Planning
        stages.append({
            "stage": "task_understanding_and_planning",
            "agent": "Deterministic Safety Planner",
            "model": cls.select_model_for_capability("planner"),
            "description": "Deconstruct user request into bounded step-by-step tool actions via Deterministic Safety Planner."
        })

        # 2. Input Ingestion / Extraction
        if has_code:
            stages.append({
                "stage": "code_analysis",
                "agent": "Coding Agent",
                "model": cls.select_model_for_capability("code"),
                "description": "Inspect AST syntax, logic flow, and edge cases in source code."
            })
        else:
            stages.append({
                "stage": "document_analysis",
                "agent": "Document Agent",
                "model": cls.select_model_for_capability("document"),
                "description": "Extract text, tables, and parameters from input files."
            })

        # 3. Vision Analysis (if applicable)
        if has_images:
            stages.append({
                "stage": "vision_analysis",
                "agent": "Vision Agent",
                "model": cls.select_model_for_capability("vision"),
                "description": "Perform multimodal visual inspection and surface defect evaluation."
            })

        # 4. Knowledge Retrieval (RAG)
        if not has_code:
            stages.append({
                "stage": "knowledge_search",
                "agent": "RAG Retriever",
                "model": cls.select_model_for_capability("embedding"),
                "description": "Query local FAISS vector store for standard operating procedures (SOPs)."
            })

        # 5. Calculation / Numerical verification (if applicable)
        if has_math:
            stages.append({
                "stage": "mathematical_calculation",
                "agent": "Calculation Tool",
                "model": cls.select_model_for_capability("document"),
                "description": "Execute deterministic Python calculation for exact numerical results."
            })

        # 6. Sandboxed Execution (for coding tasks)
        if has_code:
            stages.append({
                "stage": "sandboxed_execution_and_tests",
                "agent": "Coding Agent",
                "model": cls.select_model_for_capability("code"),
                "description": "Execute test suite within isolated Docker sandbox."
            })

        # 7. Synthesis
        stages.append({
            "stage": "synthesis",
            "agent": "Document Agent" if not has_code else "Coding Agent",
            "model": cls.select_model_for_capability("document" if not has_code else "code"),
            "description": "Synthesize cross-modal findings into final structured technical output."
        })

        # 8. Output Generation
        gen_type = "pptx" if has_pptx else ("xlsx" if has_xlsx else ("code" if has_code else "docx"))
        stages.append({
            "stage": f"{gen_type}_generation",
            "agent": "MCP Document Tools",
            "model": None,
            "description": f"Generate official {gen_type.upper()} file in the safe outputs directory."
        })

        # 9. Verification
        stages.append({
            "stage": "verification",
            "agent": "Output Verifier",
            "model": None,
            "description": "Verify file integrity, schema adherence, RAG citations, and safety constraints."
        })

        return stages
