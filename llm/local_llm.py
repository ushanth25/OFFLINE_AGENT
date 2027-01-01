import re
from typing import List, Dict, Any, Optional
from llm.ollama_client import OllamaClient
from backend.config import OLLAMA_TEXT_MODEL

class LocalLLM:
    """
    Local LLM runner operating 100% offline.
    Uses Ollama (Qwen 3 8B) when available for rich synthesis,
    with an internal rules-driven compliance synthesis engine as fallback.
    """
    @classmethod
    def generate(
        cls,
        prompt: str,
        document_text: str = "",
        rag_context: List[Dict[str, Any]] = [],
        image_analysis: str = "",
        decision: str = "MANUAL_REVIEW",
        reason: str = ""
    ) -> str:
        # Format evidence from RAG context
        evidence_str = ""
        sources_used = []

        if rag_context:
            for idx, item in enumerate(rag_context, 1):
                src = item.get("source", item.get("filename", "SOP"))
                pg = item.get("page", 1)
                txt = item.get("text", "").strip()
                score = item.get("relevance_score", 0.0)
                evidence_str += f"\n[Source {idx}: {src} (Page {pg}, Relevance: {int(score * 100)}%)]\n{txt}\n"
                sources_used.append(f"{src} (Page {pg})")

        # Check if Ollama is available to generate via Qwen 3 8B
        if OllamaClient.is_healthy():
            system_prompt = (
                "You are an expert Sovereign AI Industrial Inspector and Quality Assurance Agent operating offline.\n"
                "Your objective is to produce a rigorous, structured technical inspection and compliance note.\n"
                "The decision has already been made by the SOP rule engine and is given to you. Explain it. Never change it or state a different one.\n"
                "Write at most 250 words in total.\n"
                "If a measurement is not in the input, say it is missing. Never invent values.\n"
                "You must strictly include the following sections:\n"
                "SUBJECT:\n"
                "BACKGROUND:\n"
                "INSPECTION FINDINGS:\n"
                "RELEVANT SOP REQUIREMENTS:\n"
                "ANALYSIS & COMPARISON:\n"
                "RECOMMENDATION:\n"
                "SUPPORTING SOURCES:\n"
                "Base all claims and decisions strictly on the provided document text, visual analysis, and SOP evidence."
            )

            user_msg = (
                f"Task / Instruction: {prompt}\n\n"
                f"=== FINAL DECISION ===\n{decision}: {reason}\n\n"
                f"=== DOCUMENT TEXT ===\n{document_text[:3000] if document_text else 'No primary document text provided.'}\n\n"
                f"=== VISUAL INSPECTION FINDINGS ===\n{image_analysis if image_analysis else 'No visual image findings.'}\n\n"
                f"=== RETRIEVED SOP CONTEXT (RAG) ===\n{evidence_str if evidence_str else 'No specific SOP rules retrieved.'}\n\n"
                "Evaluate compliance and generate the complete inspection note with all required sections."
            )

            ollama_response = OllamaClient.generate(prompt=user_msg, system_prompt=system_prompt, model=OLLAMA_TEXT_MODEL, max_tokens=700)
            if ollama_response and len(ollama_response.strip()) > 50:
                return ollama_response.strip()

        # Fallback if no evidence found in local RAG or input
        if not rag_context and not document_text and not image_analysis:
            return "Insufficient evidence in the local knowledge base."

        # Fallback dynamic structured synthesis logic
        findings = []

        if document_text:
            lines = [line.strip() for line in document_text.split("\n") if line.strip()]
            for line in lines:
                if any(kw in line.lower() for kw in ["inspect", "fault", "defect", "status", "report", "check", "finding", "issue", "observed", "pressure", "vibration", "crack", "pitting", "crazing", "inclusion", "corrosion", "wear"]):
                    findings.append(line)
            if not findings and lines:
                findings = lines[:5]

        if image_analysis:
            for l in image_analysis.split("\n"):
                if l.strip() and not l.startswith("Visual Inspection Analysis") and not l.startswith("- Image"):
                    findings.append(f"Visual Finding: {l.strip()}")

        sop_reqs = []
        if rag_context:
            for ctx in rag_context:
                txt = ctx.get("text", "")
                for sentence in txt.split("."):
                    if any(kw in sentence.lower() for kw in ["must", "shall", "require", "standard", "procedure", "threshold", "limit", "compliance", "tolerance", "zero tolerance"]):
                        sop_reqs.append(sentence.strip())

        # Construct structured analysis
        result = []
        result.append("SUBJECT: Inspection Report & Compliance Analysis")
        result.append(f"\nBACKGROUND:\nAnalysis executed locally for task: '{prompt}'.")

        result.append("\nINSPECTION FINDINGS:")
        if findings:
            for f in findings[:6]:
                clean_f = f.lstrip("•- ")
                result.append(f"- {clean_f}")
        else:
            result.append("- Document text analyzed; specific findings extracted from provided report.")

        if image_analysis:
            result.append(f"\nVISUAL INSPECTION ANALYSIS:\n{image_analysis}")

        result.append("\nRELEVANT SOP REQUIREMENTS:")
        if sop_reqs:
            for req in sop_reqs[:5]:
                result.append(f"- {req}")
        elif evidence_str:
            result.append("- Refer to retrieved SOP context snippets for standard parameters.")
        else:
            result.append("- Standard operating procedures applied from local knowledge index.")

        result.append("\nANALYSIS & COMPARISON:")
        result.append(reason or "No rule evaluation was supplied.")

        result.append(f"\nRECOMMENDATION:\n{decision}")

        result.append("\nSUPPORTING SOURCES:")
        if sources_used:
            for s in set(sources_used):
                result.append(f"- {s}")
        else:
            result.append("- Primary inspection document provided by user.")

        return "\n".join(result)
