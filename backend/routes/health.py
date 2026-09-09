from fastapi import APIRouter
import backend.config as cfg
from llm.ollama_client import OllamaClient
from sandbox.docker_runner import DockerSandboxRunner
from ocr.ocr_service import OCRService

router = APIRouter()

@router.get("/health")
@router.get("/api/health")
def health_check():
    ollama_up = OllamaClient.is_healthy()
    installed_models = OllamaClient.list_models() if ollama_up else []

    def is_mod_present(target: str, fallbacks: list = []) -> bool:
        if not ollama_up:
            return False
        for cand in [target] + fallbacks:
            base = cand.split(":")[0]
            if any(m == cand or m.startswith(f"{base}:") or base in m for m in installed_models):
                return True
        return False

    text_avail = is_mod_present(cfg.OLLAMA_TEXT_MODEL, ["qwen3:8b", "qwen2.5:7b"])
    code_avail = is_mod_present(cfg.OLLAMA_CODE_MODEL, ["qwen2.5-coder:7b"])
    vision_avail = is_mod_present(cfg.OLLAMA_VISION_MODEL, ["qwen2.5vl:3b", "qwen2.5-vl:3b"])
    embed_avail = is_mod_present(cfg.OLLAMA_EMBED_MODEL, ["nomic-embed-text"])
    rag_up = (cfg.INDEX_DIR / "faiss.index").exists()

    ocr_status = OCRService.get_status()
    ocr_up = (ocr_status.get("status") == "READY")
    docker_status = DockerSandboxRunner.get_detailed_status()
    docker_up = (docker_status.get("status") == "AVAILABLE")

    from backend.services.offline_validator import OfflineDependencyValidator
    net_status = OfflineDependencyValidator.check_network_status()

    return {
        "status": "healthy",
        "app": cfg.APP_TITLE,
        "version": cfg.VERSION,
        "offline_mode": cfg.OFFLINE_MODE,
        "ollama": ollama_up,
        "text_model": text_avail,
        "vision_model": vision_avail,
        "code_model": code_avail,
        "embedding_model": embed_avail,
        "rag": rag_up,
        "ocr": ocr_up,
        "ocr_message": ocr_status.get("message", ""),
        "docker": docker_up,
        "docker_status": docker_status.get("status"),
        "docker_message": docker_status.get("message"),
        "offline": net_status["is_offline"],
        "internet": net_status["internet"],
        "app_external_dependency": "NONE DETECTED ✓" if net_status["measured_external_api_calls"] == 0 else f"{net_status['measured_external_api_calls']} calls detected",
        "external_tcp_connections": net_status["external_tcp_connections"],
        "measured_external_api_calls": net_status["measured_external_api_calls"],
        "external_api_calls": net_status["measured_external_api_calls"]
    }

