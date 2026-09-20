from typing import List, Dict, Any

class AgentPlanner:
    @classmethod
    def create_plan(cls, goal: str, routing: Dict[str, Any]) -> Dict[str, Any]:
        """
        Creates a bounded, deterministic step-by-step execution plan based on routed task type.
        """
        task_type = routing.get("task_type", "document_analysis")
        visual_detected = routing.get("visual_detected", False)
        has_code = routing.get("has_code", False)
        has_calculation = routing.get("has_calculation", False)

        steps = []
        step_num = 1

        # Step 1: Task Understood
        steps.append({
            "step_number": step_num,
            "title": "Task understood",
            "description": "Analyze user prompt, parameters, and attached files",
            "status": "PENDING"
        })
        step_num += 1

        # Step 2: Agent & Model Routed
        steps.append({
            "step_number": step_num,
            "title": "Agent & Model selected",
            "description": f"Routed to {routing.get('selected_agent')} ({routing.get('selected_model')})",
            "status": "PENDING"
        })
        step_num += 1

        # Step 3: Workspace Loading (for document/media tasks or when files uploaded)
        if not has_code:
            steps.append({
                "step_number": step_num,
                "title": "Input files staged",
                "description": "Load input documents or media from safe uploads sandbox",
                "status": "PENDING"
            })
            step_num += 1

        # Branches based on task type
        if has_code:
            lang_name = "Java" if "java" in goal.lower() else ("Python" if "python" in goal.lower() or "factorial" in goal.lower() else ("C" if "c program" in goal.lower() else "Code"))
            steps.append({
                "step_number": step_num,
                "title": "Code generated",
                "description": f"Generate {lang_name} program using Qwen2.5-Coder 7B",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": f"{lang_name} code prepared",
                "description": f"Prepare standalone {lang_name} source file",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Docker sandbox execution attempted",
                "description": "Execute code inside network-isolated Docker sandbox container",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Output verified",
                "description": "Run output verification and integrity checks",
                "status": "PENDING"
            })

        elif task_type == "spreadsheet_task":
            steps.append({
                "step_number": step_num,
                "title": "Text & metrics parsed",
                "description": "Extract tabular parameters and measured variables from report",
                "status": "PENDING"
            })
            step_num += 1
            if visual_detected:
                steps.append({
                    "step_number": step_num,
                    "title": "Visual defect evaluated",
                    "description": "Run Qwen 2.5-VL 3B visual inspection on component photo",
                    "status": "PENDING"
                })
                step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "SOP limits cross-referenced",
                "description": "Retrieve standard tolerance limits from local SOP index",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Formulas & calculations computed",
                "description": "Compute margins and compliance status via math evaluator",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Inspection_Analysis.xlsx generated",
                "description": "Create styled Excel workbook with formatted sheets & formulas",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Output verified",
                "description": "Validate workbook structure and formula integrity",
                "status": "PENDING"
            })

        elif task_type in ["slide_presentation", "presentation_task"]:
            steps.append({
                "step_number": step_num,
                "title": "Text & media extracted",
                "description": "Parse input documentation and visual inspection files",
                "status": "PENDING"
            })
            step_num += 1
            if visual_detected:
                steps.append({
                    "step_number": step_num,
                    "title": "Image analyzed via Vision Agent",
                    "description": "Run Qwen 2.5-VL 3B inspection for defect classification",
                    "status": "PENDING"
                })
                step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Local knowledge searched",
                "description": "Execute FAISS vector search against local SOPs",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Slide outline synthesized",
                "description": "Structure executive presentation points via Qwen 3 8B",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Inspection_Presentation.pptx generated",
                "description": "Create formatted PowerPoint slide deck",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Output verified",
                "description": "Check presentation slide count and layout integrity",
                "status": "PENDING"
            })

        elif task_type in ["pitting_math_qa", "math_engineering"]:
            steps.append({
                "step_number": step_num,
                "title": "Numerical parameters & formula identified",
                "description": "Extract numerical values, units, and mathematical formulas from prompt",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Formulas & calculations computed",
                "description": "Execute deterministic calculation engine and unit validation",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Pitting_Math_QA_Report.pdf generated",
                "description": "Generate 10-section PDF calculation report with step-by-step verification",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Output verified",
                "description": "Verify PDF calculation report integrity and audit seal",
                "status": "PENDING"
            })

        else:
            # Default / Multi-Modal / Document Inspection Task
            steps.append({
                "step_number": step_num,
                "title": "Text extracted",
                "description": "Parse PDF pages and extract text content",
                "status": "PENDING"
            })
            step_num += 1
            steps.append({
                "step_number": step_num,
                "title": "Local OCR checked",
                "description": "Run OCR fallback on scanned pages or visual content",
                "status": "PENDING"
            })
            step_num += 1

            if visual_detected:
                steps.append({
                    "step_number": step_num,
                    "title": "Image analyzed via Qwen 2.5-VL",
                    "description": "Run local multimodal vision analysis on inspection photographs",
                    "status": "PENDING"
                })
                step_num += 1

            steps.append({
                "step_number": step_num,
                "title": "Local knowledge searched (RAG)",
                "description": "Execute vector search against local SOP knowledge base",
                "status": "PENDING"
            })
            step_num += 1

            if has_calculation:
                steps.append({
                    "step_number": step_num,
                    "title": "Calculations evaluated",
                    "description": "Execute deterministic Python calculation for exact numerical results",
                    "status": "PENDING"
                })
                step_num += 1

            steps.append({
                "step_number": step_num,
                "title": "Document synthesized via Qwen 3 8B",
                "description": "Cross-evaluate findings against SOP directives",
                "status": "PENDING"
            })
            step_num += 1

            steps.append({
                "step_number": step_num,
                "title": "Approval_Note.docx generated",
                "description": "Create official DOCX report with 9 formal sections",
                "status": "PENDING"
            })
            step_num += 1

            steps.append({
                "step_number": step_num,
                "title": "Output verified",
                "description": "Run document integrity and section verification checks",
                "status": "PENDING"
            })

        return {
            "goal": goal,
            "task_type": task_type,
            "steps": steps
        }
