import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"
KNOWLEDGE_BASE_DIR = BASE_DIR / "knowledge_base"
DOCUMENTS_DIR = KNOWLEDGE_BASE_DIR / "documents"
INDEX_DIR = KNOWLEDGE_BASE_DIR / "index"
LOGS_DIR = BASE_DIR / "logs"
DEFECT_TRAINING_DIR = BASE_DIR / "training_data"
DEFECT_MODEL_PATH = BASE_DIR / "llm" / "defect_model.npz"
AUDIT_DB_PATH = LOGS_DIR / "audit.db"

# Ensure directories exist
for folder in [UPLOADS_DIR, OUTPUTS_DIR, KNOWLEDGE_BASE_DIR, DOCUMENTS_DIR, INDEX_DIR, LOGS_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

# Application Parameters
APP_TITLE = "Sovereign On-Premise Agentic AI Workbench"
VERSION = "1.0.0"
MAX_AGENT_STEPS = 12
OFFLINE_MODE = True

from urllib.parse import urlparse

def validate_local_endpoint(url: str) -> bool:
    if not url:
        return False
    try:
        if "://" not in url:
            parsed = urlparse("http://" + url)
        else:
            parsed = urlparse(url)
        host = parsed.hostname
        if not host:
            return False
        if host.startswith('[') and host.endswith(']'):
            host = host[1:-1]
        if host.lower() in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            return True
        return False
    except Exception:
        return False

# Centralized Model Registry / Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")

# Security check: Ensure configured AI endpoints are local-only
if not validate_local_endpoint(OLLAMA_BASE_URL):
    raise ValueError(
        f"Security Policy Violation: Configured endpoint '{OLLAMA_BASE_URL}' is not local. "
        "All configured AI endpoints must be localhost-only (localhost, 127.0.0.1, or ::1)."
    )

# Security Settings
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".jpg", ".jpeg", ".png", ".bmp", ".webp", ".py", ".csv", ".xlsx", ".pptx", ".md"}

# RAG & Embedding Parameters
EMBEDDING_MODEL_NAME = "nomic-embed-text"
RAG_TOP_K = 5
RAG_SEMANTIC_RELEVANCE_SCORE = 0.35
RAG_FALLBACK_RELEVANCE_SCORE = 0.05
RAG_MIN_RELEVANCE_SCORE = 0.35
RAG_SIMILARITY_THRESHOLD = 0.35  # Keep for backward compatibility

OLLAMA_TEXT_MODEL = os.getenv("OLLAMA_TEXT_MODEL", "qwen3:8b")
OLLAMA_CODE_MODEL = os.getenv("OLLAMA_CODE_MODEL", "qwen2.5-coder:7b")
OLLAMA_PLANNER_MODEL = os.getenv("OLLAMA_PLANNER_MODEL", "qwen2.5-coder:7b")
OLLAMA_VISION_MODEL = os.getenv("OLLAMA_VISION_MODEL", "qwen2.5vl:3b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
USE_OLLAMA = os.getenv("USE_OLLAMA", "true").lower() in ("true", "1", "yes")
# The first request loads the model from disk, which alone can take over a minute
OLLAMA_REQUEST_TIMEOUT = float(os.getenv("OLLAMA_REQUEST_TIMEOUT", "300.0"))

