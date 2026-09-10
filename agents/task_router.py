from pathlib import Path
from typing import List, Dict, Any
from backend.config import (
    OLLAMA_TEXT_MODEL,
    OLLAMA_CODE_MODEL,
    OLLAMA_PLANNER_MODEL,
    OLLAMA_VISION_MODEL,
    OLLAMA_EMBED_MODEL
)
from agents.model_router import ModelRouter

class TaskRouter:
    @classmethod
    def route_task(cls, prompt: str, file_names: List[str]) -> Dict[str, Any]:
        """
        Inspects task prompt, file extensions, image presence, and document metadata
        to dynamically select the primary Agent, secondary Agents, and Model routing.
        """
        has_images = False
        has_docs = False
        has_code = False
        has_spreadsheet = False
        has_presentation = False
        has_calculation = False

        image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff"}
        doc_exts = {".pdf", ".txt", ".docx", ".doc", ".md"}
        code_exts = {
            ".py", ".sh", ".bash", ".js", ".jsx", ".ts", ".tsx",
            ".cpp", ".c", ".h", ".hpp", ".java", ".go", ".rs",
            ".rb", ".php", ".cs", ".sql", ".html", ".css", ".json", ".yaml", ".yml"
        }
        sheet_exts = {".xlsx", ".xls", ".csv"}
        ppt_exts = {".pptx", ".ppt"}

        for fname in file_names:
            ext = Path(fname).suffix.lower()
            if ext in code_exts:
                has_code = True
            elif ext in image_exts:
                has_images = True
            elif ext in doc_exts:
                has_docs = True
            elif ext in sheet_exts:
                has_spreadsheet = True
            elif ext in ppt_exts:
                has_presentation = True

        prompt_lower = prompt.lower()
        requested_vision = any(kw in prompt_lower for kw in ["photo", "image", "picture", "visual", "gauge photo", "crack", "corrosion", "pitting", "crazing", "inclusion", "defect"])
        if any(kw in prompt_lower for kw in ["code", "bug", "python", "fix", "debug", "test", "function", "syntax", "refactor", "correct", "error", "script", "program", "analyze the code", "analyse the code", "corrections", "factorial", "execute"]):
            has_code = True
        if any(kw in prompt_lower for kw in ["calculate", "formula", "arithmetic", "density", "compute"]):
            has_calculation = True
        if any(kw in prompt_lower for kw in ["excel", "xlsx", "spreadsheet", "table analysis", "sheet"]):
            has_spreadsheet = True
        if any(kw in prompt_lower for kw in ["presentation", "powerpoint", "pptx", "slide", "slides"]):
            has_presentation = True

        # Determine Task Type and Primary Agent
        if has_code:
            task_type = "coding_task"
            selected_agent = "Coding Agent"
            selected_model = f"Qwen 2.5 Coder 7B ({OLLAMA_CODE_MODEL})"
            reason = "Source code analysis & error correction task detected; activating Coding Agent with Qwen2.5-Coder and isolated sandbox runner."
            visual_detected = False
        elif has_spreadsheet:
            task_type = "spreadsheet_task"
            selected_agent = "Document Agent + Excel Tools"
            selected_model = f"Qwen 3 8B (Reasoning) + Python/openpyxl (Calculation)"
            reason = "Inspection data spreadsheet generation requested; document/reasoning via Qwen 3 where used, with deterministic calculation and XLSX generation via Python/openpyxl."
            visual_detected = has_images
        elif has_presentation:
            task_type = "presentation_task"
            selected_agent = "Document Agent + PPT Tools"
            selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + python-pptx"
            reason = "Executive presentation slide deck requested; activating Document Agent with python-pptx generator."
            visual_detected = has_images
        elif has_docs and has_images:
            task_type = "multi_modal_inspection"
            selected_agent = "Document Agent + Vision Agent"
            selected_model = f"Qwen 3 8B (Text) + Qwen 2.5-VL 3B (Vision) + nomic-embed-text (RAG)"
            reason = "PDF report and inspection image detected; activating multimodal visual extraction, SOP retrieval, and reasoning synthesis."
            visual_detected = True
        elif has_images or requested_vision:
            task_type = "vision_analysis"
            selected_agent = "Vision Agent"
            selected_model = f"Qwen 2.5-VL 3B ({OLLAMA_VISION_MODEL})"
            reason = "Visual inspection image task requested; activating vision model for defect detection and OCR extraction."
            visual_detected = has_images
        else:
            task_type = "document_analysis"
            selected_agent = "Document Agent"
            selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + nomic-embed-text (RAG)"
            reason = "Document analysis task detected; activating text parser, local RAG vector retrieval, and reasoning engine."
            visual_detected = False

        # Get detailed multi-stage model routing
        stages = ModelRouter.route_execution_stages(task_type, file_names, prompt)

        return {
            "task_type": task_type,
            "selected_agent": selected_agent,
            "selected_model": selected_model,
            "reason": reason,
            "visual_detected": visual_detected,
            "has_code": has_code,
            "has_calculation": has_calculation,
            "stages": stages
        }
