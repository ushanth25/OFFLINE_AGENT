import sys
import threading
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import APP_TITLE, VERSION
from backend.routes import health, models_route, files, tasks, rag_route, logs, offline
from backend.services.audit_service import AuditService
from llm.ollama_client import OllamaClient

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    AuditService.init_db()
    # Loading the text model takes over a minute, so do it now instead of during the first task
    threading.Thread(target=OllamaClient.generate, args=("Reply OK",), kwargs={"max_tokens": 1}, daemon=True).start()
    yield

app = FastAPI(
    title=APP_TITLE,
    version=VERSION,
    description="Sovereign On-Premise Agentic AI Workbench - 100% Offline Multi-Agent System",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8080",
        "http://127.0.0.1:8080"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles

# Include Routers
app.include_router(health.router, tags=["Health"])
app.include_router(models_route.router, tags=["Models & Agents"])
app.include_router(files.router, tags=["Files"])
app.include_router(tasks.router, tags=["Tasks Engine"])
app.include_router(rag_route.router, tags=["Local RAG"])
app.include_router(logs.router, tags=["Audit Logs"])
app.include_router(offline.router, tags=["Offline Status"])

# Mount static frontend dashboard at /
frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
