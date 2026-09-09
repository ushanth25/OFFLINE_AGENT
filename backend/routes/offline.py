import backend.config as cfg
from fastapi import APIRouter
from backend.models import OfflineStatusResponse

router = APIRouter()

@router.get("/offline/status", response_model=OfflineStatusResponse)
@router.get("/api/offline/status", response_model=OfflineStatusResponse)
def get_offline_status():
    from backend.services.offline_validator import OfflineDependencyValidator
    from llm.ollama_client import OllamaClient
    from ocr.ocr_service import OCRService

    val = OfflineDependencyValidator.validate_all()
    net = val.get("network", {"internet": "DISCONNECTED"})

    ollama_ok = OllamaClient.is_healthy()
    ocr_ok = OCRService.get_reader() is not None

    from backend.services.network_tracker import NetworkRequestTracker
    tracked = NetworkRequestTracker.get_external_calls_count()

    return OfflineStatusResponse(
        backend="LOCAL ✓",
        llm="LOCAL (Ollama Ready) ✓" if ollama_ok else "NOT AVAILABLE (Ollama Service Offline)",
        embeddings="LOCAL (nomic-embed-text) ✓" if val["checks"].get("embedding_model") == "OK" else "NOT READY (Hash Fallback Active)",
        vector_db="LOCAL (FAISS Ready) ✓" if val["checks"].get("rag_index") == "OK" else "MISSING",
        ocr="LOCAL (EasyOCR Ready) ✓" if ocr_ok else "NOT READY",
        agents="LOCAL ✓",
        measured_external_api_calls=tracked,
        external_api_calls=tracked,
        internet=net["internet"]
    )


@router.get("/system/metrics")
@router.get("/api/system/metrics")
def get_system_metrics():
    from backend.services.system_service import SystemService
    return SystemService.get_system_metrics()

@router.get("/demo-files")
@router.get("/api/demo-files")
def get_demo_files():
    from backend.config import BASE_DIR
    demo_dir = BASE_DIR / "demo_files"
    defects_dir = demo_dir / "defects"
    
    samples = []
    if demo_dir.exists():
        for f in demo_dir.glob("*"):
            if f.is_file() and not f.name.startswith("."):
                samples.append({
                    "filename": f.name,
                    "type": "code" if f.suffix.lower() in [".py", ".sh"] else ("document" if f.suffix.lower() in [".pdf", ".txt", ".docx"] else "image"),
                    "size_kb": round(f.stat().st_size / 1024, 1),
                    "category": "General Demo"
                })
    if defects_dir.exists():
        for f in defects_dir.glob("*"):
            if f.is_file() and not f.name.startswith("."):
                cat_name = f.stem.replace("_sample", "").replace("_", " ").title()
                samples.append({
                    "filename": f"defects/{f.name}",
                    "type": "image",
                    "size_kb": round(f.stat().st_size / 1024, 1),
                    "category": f"Surface Defect ({cat_name})"
                })
    return {"samples": samples}

@router.get("/offline/readiness")
@router.get("/api/offline/readiness")
def get_offline_readiness():
    from backend.services.offline_validator import OfflineDependencyValidator
    return OfflineDependencyValidator.validate_all()

