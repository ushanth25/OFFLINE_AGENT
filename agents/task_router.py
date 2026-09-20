from pathlib import Path
from typing import List, Dict, Any, Optional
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
    def route_task(cls, prompt: str, file_names: List[str], workflow_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Inspects explicit workflow choice, file extensions, image presence, and prompt keywords
        to dynamically select the primary Agent, secondary Agents, and Model routing.
        
        ROUTING PRIORITY ORDER:
        1. Explicitly selected workflow shortcut/button
        2. Explicit workflow identifier sent by frontend
        3. Uploaded file type validation
        4. User prompt intent validation
        5. Automatic keyword/model routing ONLY when no workflow is explicitly selected
        """
        image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff"}
        doc_exts = {".pdf", ".txt", ".docx", ".doc", ".md"}
        code_exts = {
            ".py", ".sh", ".bash", ".js", ".jsx", ".ts", ".tsx",
            ".cpp", ".c", ".h", ".hpp", ".java", ".go", ".rs",
            ".rb", ".php", ".cs", ".sql", ".html", ".css", ".json", ".yaml", ".yml"
        }
        sheet_exts = {".xlsx", ".xls", ".csv"}
        ppt_exts = {".pptx", ".ppt"}

        has_images = any(Path(fn).suffix.lower() in image_exts for fn in file_names)
        has_docs = any(Path(fn).suffix.lower() in doc_exts for fn in file_names)
        has_code_file = any(Path(fn).suffix.lower() in code_exts for fn in file_names)
        has_sheet_file = any(Path(fn).suffix.lower() in sheet_exts for fn in file_names)
        has_ppt_file = any(Path(fn).suffix.lower() in ppt_exts for fn in file_names)

        # Normalize explicit workflow choice
        wf_clean = (workflow_type or "").lower().strip()

        invalid_input = False
        invalid_reason = ""
        input_required = False
        required_reason = ""
        insufficient_evidence = False

        # PRIORITY 1 & 2: Explicit User Workflow Selection
        if wf_clean in ["main_demo_inspection", "main_inspection", "document_analysis", "document", "main_demo"]:
            task_type = "document_analysis"
            selected_agent = "Document Agent / Inspection Agent"
            selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + nomic-embed-text (RAG)"
            reason = "Explicit user selection: Activated Document / Inspection Agent for document & SOP compliance analysis."
            visual_detected = has_images
            has_code = False
            has_calculation = False
            if not file_names and not prompt.strip():
                insufficient_evidence = True
                reason = "Document Inspection requires an uploaded report, image, or inspection prompt evidence."

        elif wf_clean in ["code_agent", "code_debug", "coding_task", "coding", "code"]:
            task_type = "code_agent"
            selected_agent = "Coding Agent"
            selected_model = f"Qwen 2.5 Coder 7B ({OLLAMA_CODE_MODEL})"
            reason = "Explicit user selection: Activated Coding Agent with Qwen 2.5-Coder and isolated sandbox runner."
            visual_detected = False
            has_code = True
            has_calculation = False
            # If user uploaded files but none are code files, check if debugging existing file was requested
            if file_names and not has_code_file and any(kw in prompt.lower() for kw in ["debug", "fix", "correct"]):
                invalid_input = True
                invalid_reason = "Coding Agent debug task requires an uploaded code file (.py, .java, .cpp, .js)."

        elif wf_clean in ["multimodal_vision", "crazing_defect", "pitted_surface", "vision_analysis", "vision"]:
            task_type = "multimodal_vision"
            selected_agent = "Vision Agent"
            selected_model = f"Qwen 2.5-VL 3B ({OLLAMA_VISION_MODEL})"
            reason = "Explicit user selection: Activated Vision Agent for multi-modal surface defect inspection."
            visual_detected = True
            has_code = False
            has_calculation = False
            if file_names and not has_images:
                invalid_input = True
                invalid_reason = "Multi-Modal Vision workflow requires an uploaded image file (.jpg, .png, .webp). Incompatible file provided."
            elif not has_images:
                input_required = True
                required_reason = "Multi-Modal Vision workflow requires an uploaded image file (.jpg, .png, .webp)."

        elif wf_clean in ["excel_analytics", "excel_analysis", "spreadsheet_task", "spreadsheet"]:
            task_type = "excel_analytics"
            selected_agent = "Excel / Data Analytics Agent"
            selected_model = "pandas + openpyxl Data Engine"
            reason = "Explicit user selection: Activated Excel / Data Analytics Agent for CSV/XLSX analytics workbook generation."
            visual_detected = False
            has_code = False
            has_calculation = True
            if file_names and not has_sheet_file:
                invalid_input = True
                invalid_reason = "Excel Analytics workflow requires an uploaded CSV or XLSX dataset. Incompatible file provided."
            elif not has_sheet_file:
                input_required = True
                required_reason = "Excel Analytics workflow requires an uploaded CSV or XLSX dataset."

        elif wf_clean in ["slide_presentation", "ppt_presentation", "presentation_task", "presentation"]:
            task_type = "slide_presentation"
            selected_agent = "Presentation Agent"
            selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + python-pptx"
            reason = "Explicit user selection: Activated Presentation Agent for executive slide deck generation."
            visual_detected = has_images
            has_code = False
            has_calculation = False

        elif wf_clean in ["pitting_math_qa", "math_qa", "math_engineering", "pitted_math", "engineering_qa"]:
            task_type = "pitting_math_qa"
            selected_agent = "Math / Engineering QA Agent"
            selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + AST Math Evaluator"
            reason = "Explicit user selection: Activated Math & Engineering QA Agent for engineering calculations."
            visual_detected = has_images
            has_code = False
            has_calculation = True

        # PRIORITY 3, 4, 5: Automatic Routing ONLY when no workflow is explicitly selected
        else:
            prompt_lower = prompt.lower()
            requested_code = any(kw in prompt_lower for kw in ["code", "bug", "python", "java", "c++", "cpp", "javascript", "fix", "debug", "test", "function", "syntax", "refactor", "correct", "error", "script", "program", "execute", "factorial"])
            requested_math = any(kw in prompt_lower for kw in ["calculate", "formula", "arithmetic", "density", "compute", "pitting depth"])
            requested_sheet = any(kw in prompt_lower for kw in ["excel", "xlsx", "spreadsheet", "table analysis", "sheet", "csv"])
            requested_ppt = any(kw in prompt_lower for kw in ["presentation", "powerpoint", "pptx", "slide", "slides"])
            requested_vision = any(kw in prompt_lower for kw in ["photo", "image", "picture", "visual", "gauge photo", "crack", "corrosion", "pitting photo", "crazing", "inclusion", "defect photo"])

            # Priority 3: Uploaded File Type
            if has_code_file:
                task_type = "coding_task"
                selected_agent = "Coding Agent"
                selected_model = f"Qwen 2.5 Coder 7B ({OLLAMA_CODE_MODEL})"
                reason = "Uploaded source code file detected; activating Coding Agent."
                visual_detected = False
                has_code = True
                has_calculation = False
            elif has_sheet_file:
                task_type = "excel_analytics"
                selected_agent = "Excel / Data Analytics Agent"
                selected_model = "pandas + openpyxl Data Engine"
                reason = "Uploaded spreadsheet dataset detected; activating Excel / Data Analytics Agent."
                visual_detected = False
                has_code = False
                has_calculation = True
            elif has_ppt_file:
                task_type = "slide_presentation"
                selected_agent = "Presentation Agent"
                selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + python-pptx"
                reason = "Uploaded presentation file detected; activating Presentation Agent."
                visual_detected = False
                has_code = False
                has_calculation = False
            elif has_images and has_docs:
                task_type = "multi_modal_inspection"
                selected_agent = "Document Agent & Vision Agent"
                selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + Qwen 2.5-VL 3B ({OLLAMA_VISION_MODEL})"
                reason = "Uploaded document and inspection image detected; activating Multi-Modal Inspection workflow."
                visual_detected = True
                has_code = False
                has_calculation = False
            elif has_images:
                task_type = "vision_analysis"
                selected_agent = "Vision Agent"
                selected_model = f"Qwen 2.5-VL 3B ({OLLAMA_VISION_MODEL})"
                reason = "Uploaded image file detected; activating Vision Agent."
                visual_detected = True
                has_code = False
                has_calculation = False

            # Priority 4: User Prompt Intent
            elif requested_code:
                task_type = "coding_task"
                selected_agent = "Coding Agent"
                selected_model = f"Qwen 2.5 Coder 7B ({OLLAMA_CODE_MODEL})"
                reason = "Code generation / debugging request detected; activating Coding Agent."
                visual_detected = False
                has_code = True
                has_calculation = False
            elif requested_sheet:
                task_type = "excel_analytics"
                selected_agent = "Excel / Data Analytics Agent"
                selected_model = "pandas + openpyxl Data Engine"
                reason = "Spreadsheet analytics request detected; activating Excel / Data Analytics Agent."
                visual_detected = False
                has_code = False
                has_calculation = True
            elif requested_ppt:
                task_type = "slide_presentation"
                selected_agent = "Presentation Agent"
                selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + python-pptx"
                reason = "Slide presentation request detected; activating Presentation Agent."
                visual_detected = False
                has_code = False
                has_calculation = False
            elif requested_math:
                task_type = "pitting_math_qa"
                selected_agent = "Math / Engineering QA Agent"
                selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + AST Math Evaluator"
                reason = "Engineering calculation request detected; activating Math & Engineering QA Agent."
                visual_detected = False
                has_code = False
                has_calculation = True
            elif requested_vision:
                if has_docs:
                    task_type = "multi_modal_inspection"
                    selected_agent = "Document Agent & Vision Agent"
                else:
                    task_type = "vision_analysis"
                    selected_agent = "Vision Agent"
                selected_model = f"Qwen 2.5-VL 3B ({OLLAMA_VISION_MODEL})"
                reason = "Visual inspection request detected; activating Vision Agent."
                visual_detected = True
                has_code = False
                has_calculation = False
            else:
                task_type = "document_analysis"
                selected_agent = "Document Agent / Inspection Agent"
                selected_model = f"Qwen 3 8B ({OLLAMA_TEXT_MODEL}) + nomic-embed-text (RAG)"
                reason = "Document inspection task detected; activating Document / Inspection Agent."
                visual_detected = has_images
                has_code = False
                has_calculation = False

        stages = ModelRouter.route_execution_stages(task_type, file_names, prompt)

        return {
            "task_type": task_type,
            "selected_agent": selected_agent,
            "selected_model": selected_model,
            "reason": reason,
            "visual_detected": visual_detected,
            "has_code": has_code,
            "has_calculation": has_calculation,
            "invalid_input": invalid_input,
            "invalid_reason": invalid_reason,
            "input_required": input_required,
            "required_reason": required_reason,
            "insufficient_evidence": insufficient_evidence,
            "stages": stages
        }

