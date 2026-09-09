# SIH26117 — Offline Deployment Checklist

This document provides the mandatory step-by-step checklist to prepare, deploy, and verify the **Sovereign / Offline Agentic AI Workbench** for the SIH26117 demonstration under 100% physically disconnected / air-gapped conditions.

---

## 1. PRE-DEMO ONLINE PREPARATION (Before Disconnecting Internet)

Execute all steps below while connected to the Internet to pre-stage all required binaries, open-weight models, and dependencies locally.

### A. Python Environment & Dependencies
- [ ] Python 3.10+ installed and added to `PATH`.
- [ ] Dependencies installed via `requirements.txt`:
  ```bash
  pip install -r requirements.txt
  ```
- [ ] Verify core packages: `fastapi`, `uvicorn`, `python-docx`, `openpyxl`, `python-pptx`, `easyocr`, `pymupdf`, `faiss-cpu`, `requests`, `numpy`.

### B. Ollama Local Runtime & Open-Weight Models
- [ ] Install Ollama locally from [https://ollama.com](https://ollama.com).
- [ ] Verify Ollama service is running on `http://127.0.0.1:11434`.
- [ ] Download all 4 required open-weight models:
  ```bash
  ollama pull qwen3:8b
  ollama pull qwen2.5-coder:7b
  ollama pull qwen2.5vl:3b
  ollama pull nomic-embed-text
  ```
- [ ] Verify model installation:
  ```bash
  ollama list
  ```

### C. Local OCR Model Preloading
- [ ] Run EasyOCR initialization once online to download English model weights (`craft_mlt_25k.pth` and `english_g2.pth`) to `~/.EasyOCR/model/`.
- [ ] Confirm local model files exist:
  - Windows: `%USERPROFILE%\.EasyOCR\model\`
  - Linux/Mac: `~/.EasyOCR/model/`

### D. Docker Engine & Isolated Sandbox Image
- [ ] Install Docker Desktop (Windows/Mac) or Docker Engine (Linux).
- [ ] Ensure Docker daemon is active and accessible via CLI (`docker info`).
- [ ] Pre-pull the sandbox container image:
  ```bash
  docker pull python:3.10-slim
  ```
- [ ] Verify local image inspection:
  ```bash
  docker image inspect python:3.10-slim
  ```

### E. Knowledge Base & Local Vector Database Indexing
- [ ] Place SOP documents (PDF/TXT) into `knowledge_base/`.
- [ ] Generate FAISS index and metadata:
  ```bash
  python -c "from rag.ingestion import KnowledgeBaseIngestor; KnowledgeBaseIngestor.ingest_all()"
  ```
- [ ] Confirm index files exist in `rag/index/`:
  - `faiss.index`
  - `metadata.json`

---

## 2. AIR-GAPPED OFFLINE TEST (Physical Disconnection Verification)

Before starting the demo, physically disconnect all external network interfaces:
- [ ] Turn OFF Wi-Fi.
- [ ] Disconnect Ethernet cable.
- [ ] Disable cellular tethering / Bluetooth network share.

### Verification Matrix

| Component | Test Procedure | Expected Result | Pass / Fail |
| :--- | :--- | :--- | :--- |
| **Network Proof** | Run `/offline/status` endpoint | `internet: "DISCONNECTED"`, `external_tcp_connections: 0` | [ ] PASS |
| **Local Preflight** | Execute `run_workbench.bat` | Terminal shows `Status: READY_OFFLINE` with all checks OK | [ ] PASS |
| **Backend & UI** | Open `http://127.0.0.1:8000` | UI loads cleanly with zero external CDN / font requests | [ ] PASS |
| **Reasoning Model** | Run Document QA Task | Qwen 3 8B generates detailed compliance synthesis | [ ] PASS |
| **Coding Model** | Run Code Agent Task | Qwen 2.5-Coder 7B analyzes AST and generates code fix | [ ] PASS |
| **Vision Model** | Run Image Defect Task | Qwen 2.5-VL 3B performs multimodal surface defect inspection | [ ] PASS |
| **Embedding Model**| Search Knowledge Base | `nomic-embed-text` embeds query densely without network | [ ] PASS |
| **Local RAG** | Execute SOP Cross-Check | RAG retrieves top-k SOP chunks with citations | [ ] PASS |
| **Local OCR** | Scan inspection photo text | EasyOCR extracts text locally (`download_enabled=False`) | [ ] PASS |
| **MCP Tools** | Call calculation / doc tools | Fast local execution with zero network dependency | [ ] PASS |
| **DOCX Generation**| Generate Approval Note | `Approval_Note.docx` generated and verified | [ ] PASS |
| **XLSX Generation**| Generate Inspection Table| `Inspection_Analysis.xlsx` generated with openpyxl | [ ] PASS |
| **PPTX Generation**| Generate Slide Deck | `Inspection_Presentation.pptx` generated with slides | [ ] PASS |
| **Docker Sandbox** | Run Python script in sandbox| Docker executes container with `--network none` | [ ] PASS |
| **Host Protection**| Stop Docker daemon and test | Refuses execution cleanly: `Sandbox: UNAVAILABLE` | [ ] PASS |
| **Audit Logs** | Query `/logs` endpoint | SQLite `audit.db` stores truthful trace & network proof | [ ] PASS |

---

## 3. FINAL SECURITY AUDIT CHECKLIST

- [ ] **No External APIs**: Zero outbound calls to OpenAI, Anthropic, HuggingFace, or cloud LLMs.
- [ ] **No Frontend CDNs**: All HTML, CSS, JavaScript (`tailwind.js`), and font assets (`material-symbols.woff2`) are loaded from local disk.
- [ ] **No Remote Fonts**: No Google Fonts links in `index.html`.
- [ ] **Host Code Protection**: Arbitrary host execution fallback (`subprocess.run`) is completely removed. Missing Docker strictly returns `Sandbox: UNAVAILABLE`.
- [ ] **Filesystem Containment**: All file operations use `Path.is_relative_to()` to prevent path traversal and sibling-prefix attacks (`/workspace-secret`).
- [ ] **Truthful Reporting**: Offline badge, model availability, OCR readiness, and health checks reflect real runtime socket measurements.
