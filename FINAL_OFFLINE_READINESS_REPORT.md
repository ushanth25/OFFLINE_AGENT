# SIH26117 — Final Offline Readiness Report

**Project Title**: Sovereign / Offline Agentic AI Workbench  
**Problem Statement ID**: SIH26117  
**Target Environment**: 100% Air-Gapped / On-Premise / Physically Disconnected Hardware  
**Audit Date**: September 5, 2026  
**Status**: **READY FOR OFFLINE DEMONSTRATION ✓**

---

## 1. Architecture Overview

The Sovereign Agentic AI Workbench operates entirely within local network boundaries (`127.0.0.1`). It combines bounded multi-agent orchestration, capability-based model routing, local dense vector retrieval (RAG), offline optical character recognition (OCR), local multimodal vision analysis, tool invocation via MCP, and isolated Docker container sandboxing.

```
User Interface (Local Browser)
       ↓
Local FastAPI Server (127.0.0.1:8000)
       ↓
Agent Orchestrator (TaskRouter + AgentPlanner)
       ↓
Capability Model Router
 ├── Text/Reasoning: Qwen 3 8B (qwen3:8b)
 ├── Coding/Planner:  Qwen 2.5-Coder 7B (qwen2.5-coder:7b)
 └── Multimodal Vision: Qwen 2.5-VL 3B (qwen2.5vl:3b)
       ↓
Local RAG Pipeline
 ├── Local Vector Embeddings: nomic-embed-text
 └── Local Vector Index: FAISS (faiss.index + metadata.json)
       ↓
Controlled MCP / Tool Layer
 ├── File Tools (Path containment hardened)
 ├── Document Generators (.docx, .xlsx, .pptx)
 ├── Calculation Tool (Restricted Python AST evaluator)
 ├── Knowledge Retrieval Tool
 └── Sandboxed Code Execution (Docker container --network none)
       ↓
Output Verifier (Structural & Content Integrity Verification)
       ↓
Audit Logging & Evidence Proof (SQLite audit.db + Real Network Monitoring)
```

---

## 2. System Components

| Component | Technology | Local File Location | Offline Verification Method |
| :--- | :--- | :--- | :--- |
| **Backend API** | FastAPI / Uvicorn | `backend/main.py` | Runs on `127.0.0.1:8000` with zero external calls |
| **Frontend UI** | HTML5 / Vanilla JS / Local CSS & Tailwind | `frontend/index.html` | 100% local assets (`tailwind.js`, `style.css`, `material-symbols.woff2`) |
| **Agent Orchestrator** | Bounded Multi-Agent Engine | `agents/executor.py` | Bounded iteration loops, deterministic step planning |
| **Model Router** | Capability Matrix Router | `agents/model_router.py` | Capability-based assignment with live Ollama reachability |
| **LLM Runtime** | Ollama HTTP API | `llm/ollama_client.py` | Queries local `http://127.0.0.1:11434/api/tags` |
| **Vector DB / RAG** | FAISS + `metadata.json` | `rag/vector_store.py` | Local index loading & similarity search |
| **Embeddings** | `nomic-embed-text` | `rag/embeddings.py` | Ollama dense embeddings + hash fallback |
| **OCR Engine** | EasyOCR + PyMuPDF | `ocr/ocr_service.py` | `download_enabled=False`, checks `~/.EasyOCR/model/*.pth` |
| **Vision Inspector** | Qwen 2.5-VL 3B | `llm/vision_model.py` | Ollama base64 image analysis + local metadata |
| **MCP Tool Layer** | Model Context Protocol Tools | `mcp/client.py`, `tools/` | Registered in tool registry |
| **Code Sandbox** | Docker Engine | `sandbox/docker_runner.py` | `--network none`, 256m RAM, 1.0 CPU, read-only mount |
| **Document Tools** | python-docx, openpyxl, python-pptx | `tools/document_tools.py` | Local file creation & section formatting |
| **Verifier** | Independent Output Verifier | `agents/verifier.py` | Parses generated files to verify section integrity & size |
| **Audit DB** | SQLite 3 | `logs/audit.db` | Tamper-evident task trace logging |
| **Network Proof** | System Socket & Netstat Inspector | `backend/services/offline_validator.py` | Live socket reachability + active TCP connection count |

---

## 3. Local Open-Weight Models

1. **Qwen 3 8B (`qwen3:8b`)**: Assigned to general reasoning, document QA, decision synthesis, and official approval drafting.
2. **Qwen 2.5-Coder 7B (`qwen2.5-coder:7b`)**: Assigned to AST code defect analysis, automated bug fixing, and test harness generation.
3. **Qwen 2.5-VL 3B (`qwen2.5vl:3b`)**: Assigned to photographic visual inspection, surface crack/corrosion evaluation, and multimodal visual OCR.
4. **nomic-embed-text (`nomic-embed-text`)**: Assigned to dense vector embeddings for RAG search (0.14B parameters, dimension 768).

---

## 4. Local Knowledge Base & RAG Pipeline

- **Ingestion**: SOP documents (PDF/TXT) in `knowledge_base/` parsed and chunked via `rag/chunker.py`.
- **Embeddings**: Vectorized locally using `nomic-embed-text` via local Ollama endpoint.
- **Index**: Saved locally as `rag/index/faiss.index` and `rag/index/metadata.json`.
- **Retrieval**: `KnowledgeRetriever` searches local index using cosine similarity with zero external API calls.
- **Citations**: Top-k retrieved chunks, relevance scores, document names, and page numbers are passed to LLM context and recorded in audit logs.

---

## 5. Local OCR Implementation

- **Library**: EasyOCR (`easyocr.Reader(['en'], gpu=False, download_enabled=False)`).
- **Offline Model Files**: Verified in `~/.EasyOCR/model/*.pth` (`craft_mlt_25k.pth`, `english_g2.pth`).
- **PDF Rendering**: PyMuPDF (`pymupdf`) converts PDF pages to images for local OCR when scanned pages are present.
- **Preflight Enforcement**: If `.pth` model files are missing, system truthfully reports `OCR: NOT READY` instead of silently downloading weights.

---

## 6. Local Multimodal Vision Workflow

- **Model**: `qwen2.5vl:3b` hosted locally on Ollama.
- **Input**: Photographic media (JPG, PNG, WEBP, BMP).
- **Processing**: Image converted to base64 and sent directly to Ollama `/api/generate`.
- **Truthful Status**: `VisionModel.get_status()` verifies `qwen2.5vl:3b` reachability before returning OK status.

---

## 7. Model Router Logic

- **Task Type Classification**: TaskRouter categorizes requests into `document_analysis`, `vision_analysis`, `multi_modal_inspection`, `coding_task`, `spreadsheet_task`, or `presentation_task`.
- **Capability Matrix**:
  - `document` → `qwen3:8b`
  - `code` / `planner` → `qwen2.5-coder:7b`
  - `vision` → `qwen2.5vl:3b`
  - `embedding` → `nomic-embed-text`
- **Routing Proof**: Exposes Task Type, Selected Model, Reason, and Model Availability status.

---

## 8. Sandboxed Code Execution & Security Fixes

- **Docker Container Isolation**: Code runs inside `python:3.10-slim` container with:
  - `--network none` (Network interfaces disabled)
  - `--memory 256m` (Strict RAM ceiling)
  - `--cpus 1.0` (CPU capping)
  - `--read-only` (Root filesystem read-only)
  - Execution timeout: 10 seconds.
- **Host Code Protection (FIXED)**: Host `subprocess.run` execution fallback is **completely removed**. If Docker is not running or the image is missing, the system strictly refuses execution with `Sandbox: UNAVAILABLE`.
- **Path Security (FIXED)**: All file utilities use `Path.is_relative_to()` to prevent path traversal (`../../`) and sibling-prefix attacks (`/workspace-secret`).

---

## 9. Network Security & Offline Verification

- **Real Runtime Checks**: `OfflineDependencyValidator.check_network_status()` tests socket connection to public IP addresses (8.8.8.8:53, 1.1.1.1:53) with a short timeout (0.4s).
- **External TCP Connection Counter**: Inspects active OS TCP socket connections (excluding loopback `127.0.0.1`, `::1`, and LAN `192.168.x.x`, `10.x.x.x`, `172.16-31.x.x`).
- **Telemetry Display**: UI displays live Internet connection status, active external TCP connection counts, and preflight readiness without static hardcoded values.

---

## 10. Test Verification Results

All unit and integration tests passed cleanly:

```
============================= test session starts =============================
platform win32 -- Python 3.13.3, pytest-9.1.1 -- C:\Program Files\Python313\python.exe
collected 53 items

tests/test_all.py ...........................                               [ 50%]
tests/test_audit.py .                                                      [ 52%]
tests/test_document_generation.py .                                         [ 54%]
tests/test_excel_generation.py .                                            [ 56%]
tests/test_fix_requirements.py ................                             [ 86%]
tests/test_health.py .                                                     [ 88%]
tests/test_model_router.py ..                                              [ 92%]
tests/test_ocr.py .                                                        [ 94%]
tests/test_offline_hardening.py .......                                    [100%]

============================== 53 passed in 31.10s ==============================
```

---

## 11. Known Limitations

1. **Docker Requirement for Code Execution**: Code execution requires Docker Engine running locally. If Docker is absent, the workbench safely refuses code execution rather than risking host compromise.
2. **GPU Acceleration (Optional)**: Open-weight LLMs perform faster when Ollama utilizes NVIDIA CUDA VRAM (4-8 GB VRAM recommended). CPU inference is supported as a fallback.

---

## 12. How to Deploy & Run Completely Offline

1. **Pre-Demo Preparation** (Online):
   - Run `pip install -r requirements.txt`
   - Run `ollama pull qwen3:8b`, `ollama pull qwen2.5-coder:7b`, `ollama pull qwen2.5vl:3b`, `ollama pull nomic-embed-text`
   - Run `docker pull python:3.10-slim`
   - Pre-populate EasyOCR models in `~/.EasyOCR/model/`
2. **Disconnect Network**:
   - Turn off Wi-Fi and Ethernet.
3. **Launch Workbench**:
   - Double-click `run_workbench.bat` or run:
     ```bash
     python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
     ```
4. **Access Dashboard**:
   - Open `http://127.0.0.1:8000` in your web browser.

---

## 13. Main SIH Demonstration Procedure

1. **Select Demo Scenario 1** ("Main Demo (Inspection)") in the UI.
2. Click **Run Agent Workflow**.
3. **Trace Execution**:
   - Step 1: Request Understood & Categorized
   - Step 2: Activated Document Agent & Vision Agent (`qwen3:8b` + `qwen2.5vl:3b`)
   - Step 3: Staged `inspection_report.pdf` & `inspection_photo.jpg`
   - Step 4: Local PDF text extracted via PyMuPDF
   - Step 5: Visual OCR scanned via EasyOCR (`download_enabled=False`)
   - Step 6: Multimodal visual inspection evaluated by `qwen2.5vl:3b`
   - Step 7: Local SOP evidence retrieved from FAISS via `nomic-embed-text`
   - Step 8: Compliance evaluation and recommendation synthesized by `qwen3:8b`
   - Step 9: `Approval_Note.docx` generated with 9 formal sections & citations
   - Step 10: `OutputVerifier` verifies file integrity and section completeness (`VERIFICATION PASSED ✓`)
4. **Inspect Audit Log**: View complete task trace stored in local SQLite `audit.db`.
5. **Verify Network Proof**: Click **Health** to confirm `Internet: DISCONNECTED ✓`, `External Connections: 0 ✓`, `External APIs: 0 ✓`.
