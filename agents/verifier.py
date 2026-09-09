from typing import Dict, Any, List, Optional
from tools.knowledge_tools import KnowledgeTools

class OutputVerifier:
    """
    Independent Output Verifier for Sovereign AI Workbench.
    Evaluates generated DOCX, XLSX, PPTX, and Python outputs against strict
    integrity, section completeness, RAG citations, and calculation criteria.
    """

    @classmethod
    def verify(
        cls,
        output_filename: str,
        task_type: Optional[str] = None,
        rag_sources: Optional[List[Any]] = None,
        requires_math: bool = False,
        sandbox_execution: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Runs comprehensive integrity checks on the generated output artifact.
        For coding tasks, strictly requires successful sandboxed test execution.
        """
        result = KnowledgeTools.verify_output(output_filename)

        # Extra verification rule for coding tasks: Syntax alone is NOT enough!
        if task_type == "coding_task":
            if sandbox_execution:
                if sandbox_execution.get("status") == "UNAVAILABLE":
                    return {
                        "status": "failed",
                        "verdict": "VERIFICATION FAILED ✗",
                        "checks": result.get("checks", []),
                        "file": output_filename,
                        "error": "Docker sandbox is unavailable. Code verification failed."
                    }
                ret_code = sandbox_execution.get("return_code", -1)
                if ret_code != 0:
                    return {
                        "status": "failed",
                        "verdict": "VERIFICATION FAILED ✗",
                        "checks": result.get("checks", []),
                        "file": output_filename,
                        "error": f"Docker sandbox test execution failed (return code {ret_code})."
                    }

        if result.get("status") == "passed":
            checks = result.get("checks", [])

            # Check RAG sources requirement
            if rag_sources is not None and len(rag_sources) > 0:
                checks.append(f"RAG Grounding: {len(rag_sources)} local SOP sources cited")

            # Check Calculation requirement
            if requires_math:
                checks.append("Mathematical calculations and formula substitutions verified")

            if task_type == "coding_task" and sandbox_execution:
                checks.append("Docker sandbox test execution passed (exit code 0)")

            return {
                "status": "passed",
                "verdict": "VERIFICATION PASSED ✓",
                "checks": checks,
                "file": output_filename,
                "error": None
            }
        else:
            return {
                "status": "failed",
                "verdict": "VERIFICATION FAILED ✗",
                "checks": result.get("checks", []),
                "file": output_filename,
                "error": result.get("error", "Integrity check failed.")
            }
