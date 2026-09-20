from typing import Dict, Any, List
from backend.config import (
    OLLAMA_TEXT_MODEL,
    OLLAMA_CODE_MODEL,
    OLLAMA_PLANNER_MODEL,
    OLLAMA_VISION_MODEL,
    OLLAMA_EMBED_MODEL
)
from llm.ollama_client import OllamaClient

class ModelRegistry:
    @classmethod
    def get_models_dict(cls) -> Dict[str, Dict[str, Any]]:
        is_ollama_up = OllamaClient.is_healthy()
        available_models = OllamaClient.list_models() if is_ollama_up else []

        def check_status(model_id: str) -> str:
            if not is_ollama_up:
                return "NOT AVAILABLE (Ollama Service Offline)"
            base_name = model_id.split(":")[0]
            if any(m == model_id or m.startswith(f"{base_name}:") or base_name in m for m in available_models):
                return "LOCAL READY (Ollama Connected ✓)"
            return f"NOT AVAILABLE (Model Not Downloaded - Run 'ollama pull {model_id}')"

        return {
            "text_model": {
                "id": OLLAMA_TEXT_MODEL,
                "name": f"Qwen 3 8B ({OLLAMA_TEXT_MODEL})",
                "role": "General Reasoning, Document Synthesis & QA",
                "type": "text/reasoning",
                "framework": "Ollama / GGUF Local",
                "status": check_status(OLLAMA_TEXT_MODEL),
                "parameters": "8.0B",
                "quantization": "Q4_K_M",
                "vram_mb": 5200
            },
            "code_model": {
                "id": OLLAMA_CODE_MODEL,
                "name": f"Qwen 2.5 Coder 7B ({OLLAMA_CODE_MODEL})",
                "role": "Code Generation, Refactoring & Sandboxed Execution",
                "type": "coding/execution",
                "framework": "Ollama / GGUF Local",
                "status": check_status(OLLAMA_CODE_MODEL),
                "parameters": "7.6B",
                "quantization": "Q4_K_M",
                "vram_mb": 4800
            },
            "planner_model": {
                "id": "deterministic_safety_planner",
                "name": "Deterministic Safety Planner",
                "role": "Deterministic Multi-Step Safety Planner & Bounded Tool Orchestrator",
                "type": "agent/planner",
                "framework": "Built-in Rule Engine",
                "status": "LOCAL READY (Deterministic Safety Engine ✓)",
                "parameters": "Rule-Based",
                "quantization": "N/A",
                "vram_mb": 0
            },
            "vision_model": {
                "id": OLLAMA_VISION_MODEL,
                "name": f"Qwen 2.5-VL 3B ({OLLAMA_VISION_MODEL})",
                "role": "Multimodal Visual Inspection & Defect Analysis",
                "type": "vision/multimodal",
                "framework": "Ollama Vision / Local OCR",
                "status": check_status(OLLAMA_VISION_MODEL),
                "parameters": "3.8B",
                "quantization": "Q4_K_M",
                "vram_mb": 3200
            },
            "embedding_model": {
                "id": OLLAMA_EMBED_MODEL,
                "name": f"nomic-embed-text ({OLLAMA_EMBED_MODEL})",
                "role": "Local RAG Vector Embeddings & Similarity Search",
                "type": "embedding",
                "framework": "Ollama Embed / Local FAISS",
                "status": check_status(OLLAMA_EMBED_MODEL),
                "parameters": "0.14B",
                "dim": 768
            }
        }

    @classmethod
    def list_models(cls) -> List[Dict[str, Any]]:
        return list(cls.get_models_dict().values())
