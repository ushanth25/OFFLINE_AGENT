# Sovereign On-Premise Agentic AI Workbench (SIH26117)

**A 100% Self-Hosted, Air-Gapped, Local Multi-Agent AI Workbench** built for industrial inspection, code debugging, and technical compliance synthesis.

---

## 1. System Architecture & Workflow

The workbench follows an **Understand → Plan → Act → Check → Complete** paradigm without any external cloud APIs:

```
[ User Task + Staged Files ]
            │
            ▼
     [ Task Router ] ───► Determines Task Type (Inspection, Coding, Doc, etc.)
            │
            ▼
    [ Model Router ] ───► Assigns Local Models (Qwen3 8B, Qwen2.5-Coder, Qwen2.5-VL, nomic-embed)
            │
            ▼
    [ Agent Planner ] ───► Generates Deterministic Multi-Step Execution Plan
            │
            ▼
    [ Agent Executor ]
     ├── Document Agent (PyMuPDF / docx / python-pptx / openpyxl)
     ├── Vision Agent (Qwen 2.5-VL 3B / Local OCR)
     ├── Coding Agent (Qwen 2.5-Coder 7B / Docker Sandbox)
     └── MCP Client (Sandboxed Local Tool Layer)
            │
            ├──► Local RAG (nomic-embed-text + FAISS Cosine Index)
            ├──► Mathematical Evaluator (Safe AST Arithmetic Engine)
            └──► Docker Sandbox (--network none, memory & cpu limits)
            │
            ▼
  [ Output Generation ] ───► Approval_Note.docx / Inspection_Analysis.xlsx / fixed_script.py
            │
            ▼
    [ Output Verifier ] ───► Validates Sections, File Integrity & RAG Grounding
            │
            ▼
  [ SQLite Audit DB ] ───► Persists Tamper-Evident Execution Logs to audit.db
```

---

## 2. Local Model Stack (Ollama)

All inference runs exclusively on the local host via Ollama daemon (`http://127.0.0.1:11434`):

| Model Role | Model ID | Parameter Size | Purpose |
| :--- | :--- | :--- | :--- |
| **General Reasoning / Document** | `qwen3:8b` | 8.0 Billion | Report parsing, compliance synthesis & approval drafting |
| **Coding & Agent Planner** | `qwen2.5-coder:7b` | 7.6 Billion | Code generation, bug fixing & multi-step tool planning |
| **Multimodal Vision** | `qwen2.5vl:3b` | 3.8 Billion | Industrial defect inspection, photo analysis & visual OCR |
| **RAG Embeddings** | `nomic-embed-text` | 0.14 Billion | Dense semantic vectorization & FAISS search |

---

## 3. Project Structure

```
SIH26117/
├── agents/
│   ├── base_agent.py          # Abstract Agent base class
│   ├── coding_agent.py        # Code debugging, fix generation & test harness agent
│   ├── document_agent.py      # PDF, DOCX, text parsing & compliance QA agent
│   ├── vision_agent.py        # Photometric & surface defect inspection agent
│   ├── model_router.py        # Multi-stage model capability router
│   ├── task_router.py         # Task classification & workflow router
│   ├── planner.py             # Bounded step-by-step execution planner
│   ├── executor.py            # Multi-agent workflow execution engine
│   └── verifier.py            # Multi-format output verifier
├── backend/
│   ├── config.py              # Centralized environment, paths & model settings
│   ├── main.py                # FastAPI application entry point
│   ├── models.py              # Pydantic schemas & response types
│   ├── routes/
│   │   ├── files.py           # Sandboxed file upload & download endpoints
│   │   ├── health.py          # Verified system health & air-gap verification
│   │   ├── logs.py            # SQLite audit log viewing endpoints
│   │   ├── models_route.py    # Registered models, agents & MCP tools endpoint
│   │   ├── offline.py         # Socket-level air-gap check & system metrics
│   │   ├── rag_route.py       # Knowledge retrieval endpoint
│   │   └── tasks.py           # Task creation & pipeline execution router
│   └── services/
│       ├── audit_service.py   # SQLite audit.db persistence & error logging
│       ├── storage_service.py # Path traversal protection & file staging
│       └── system_service.py  # Live RAM, CPU & database telemetry
├── demo_files/                # Sample test files for all 5 demo scenarios
│   ├── defects/               # Surface defect photographs (crazing, pitted, etc.)
│   ├── buggy_code.py          # Sample Python script with bugs for Demo 2
│   ├── inspection_photo.jpg   # Sample turbine component photo
│   └── inspection_report.pdf  # Sample boiler inspection report
├── frontend/
│   └── index.html             # Single-Page UI with Stepper, Health Modal & RAG Cards
├── knowledge_base/
│   ├── documents/             # Local SOP manuals (PDF & TXT)
│   └── index/                 # Local FAISS index (faiss.index + metadata.json)
├── llm/
│   ├── local_llm.py           # Synthesis runner with offline rule fallback
│   ├── model_registry.py      # Centralized model registry
│   ├── ollama_client.py       # Ollama HTTP client (127.0.0.1:11434)
│   └── vision_model.py        # Vision inference handler
├── mcp/
│   ├── __init__.py
│   └── client.py              # Sandboxed MCP-style tool mediator with audit logging
├── ocr/
│   └── ocr_service.py         # Offline OCR service & PyMuPDF page rasterizer
├── outputs/                   # Safe output directory for generated files
├── rag/
│   ├── chunker.py             # Sliding window text chunker
│   ├── embeddings.py          # nomic-embed-text & fast offline hash-vectorizer
│   ├── ingestion.py           # Knowledge base indexing pipeline
│   ├── parser.py              # PyMuPDF & text parser
│   ├── retriever.py           # Vector retrieval & similarity scorer
│   └── vector_store.py        # FAISS vector store & metadata manager
├── sandbox/
│   └── docker_runner.py       # Isolated container runner (--network none)
├── scripts/
│   └── setup_models.bat       # Pre-offline model download script
├── tests/
│   └── test_all.py            # Comprehensive 11-part test suite
├── tools/
│   ├── code_tools.py          # Sandboxed code execution & safe AST math
│   ├── document_tools.py      # DOCX, XLSX, PPTX generation & text extractor
│   ├── file_tools.py          # Sandboxed workspace reader & lister
│   ├── knowledge_tools.py     # RAG search & output validation tools
│   └── registry.py            # MCP Tool Registry
├── requirements.txt
└── run_workbench.bat          # 1-click startup script
```

---

## 4. Setup & Running Instructions

### Step 1: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Download Ollama Models (While Online)
Run the automated script or pull each model manually:
```bash
scripts\setup_models.bat
```
Or manually:
```bash
ollama pull qwen3:8b
ollama pull qwen2.5-coder:7b
ollama pull qwen2.5vl:3b
ollama pull nomic-embed-text
```

### Step 3: Disconnect Internet (100% Air-Gapped Operation)
Turn off Wi-Fi or unplug Ethernet. All inference, parsing, OCR, and RAG execute strictly locally on `127.0.0.1`.

### Step 4: Launch the Workbench
Double-click `run_workbench.bat` or run:
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
The browser will automatically open to `http://127.0.0.1:8000`.

---

## 5. Demo Scenarios & Workflows

### Demo 1 (Main Demo): Industrial Multi-Modal Inspection
* **Task:** *"Analyze this inspection report and image, identify the defect, search the local knowledge base for the relevant procedure, and prepare an approval recommendation."*
* **Files:** `inspection_report.pdf`, `inspection_photo.jpg`
* **Workflow:**
  1. **Task Router:** Identifies `multi_modal_inspection`.
  2. **Model Router:** Assigns `qwen3:8b` (Text), `qwen2.5vl:3b` (Vision), `nomic-embed-text` (RAG).
  3. **Planner:** Generates 10-step execution graph.
  4. **Document Agent & Vision Agent:** Extract text via PyMuPDF and inspect photo via Qwen 2.5-VL.
  5. **RAG:** Retrieves standard limits from `surface_inspection_sop.pdf` via FAISS.
  6. **Synthesis:** Evaluates operating pressure (4.2 Bar < 5.0 Bar) and surface limits.
  7. **Generation:** Creates official 9-section `Approval_Note.docx`.
  8. **Verifier:** Validates required sections and passes document.

### Demo 2: Python Code Debugging & Docker Sandbox
* **Task:** *"Find and fix the error in this Python code and verify the corrected version in the Docker sandbox."*
* **Files:** `buggy_code.py`
* **Workflow:**
  1. **Task Router:** Identifies `coding_task`.
  2. **Coding Agent:** Qwen 2.5-Coder 7B inspects AST and generates bug fixes.
  3. **Docker Sandbox:** Runs test script inside `--network none` container.
  4. **Output:** Saves `fixed_script.py` and verifies output integrity.

### Demo 3: Excel Analytics Generation (.xlsx)
* **Task:** *"Analyze the inspection report measurements, calculate pressure and vibration margins, and generate an Inspection_Analysis.xlsx spreadsheet."*
* **Output:** Formatted Excel workbook with calculations, styled tables, and summary metrics.

### Demo 4: Presentation Slide Deck (.pptx)
* **Task:** *"Analyze the inspection report and image together and create an executive PowerPoint presentation summarizing compliance findings."*
* **Output:** Professional 3-slide PowerPoint deck `Inspection_Presentation.pptx`.

---

## 6. How Decisions Are Made

The verdict comes from explicit SOP rules in `agents/decision_engine.py`. The language model only writes the explanation.

| Decision | When |
| :--- | :--- |
| **APPROVED** | Pressure, vibration, crack and leak results are all present and all within SOP limits |
| **REJECT** | Any SOP limit is broken, or a crack or leak is reported |
| **MANUAL_REVIEW** | A result is missing, a defect has no measurement, or a photo is not recognised |
| **INSUFFICIENT_EVIDENCE** | No report or photo was uploaded |

Try `demo_inputs/documents/report_pass.txt` and `report_fail.txt` to see two different answers.

**Photo training data:** photos are classified by `llm/defect_classifier.py`, from the training file `llm/defect_model.npz`.
It was built from 1,746 real NEU-CLS defect photos (Northeastern University, China) and 631 real steel photos from the
Severstal Kaggle competition. To improve it, add photos to `training_data/<class>/`, run
`python scripts/train_defect_classifier.py` and restart. `training_data/` is not committed: check the datasets' terms before
sharing the photos. The pictures in `test_data/normal_reference*` are AI-generated and are never used for training.

---

## 7. Running Tests

Run the full automated test suite:
```bash
python -m pytest tests/
```
Covered tests:
- `test_health_endpoint` & `test_offline_status`
- `test_path_traversal_protection`
- `test_task_and_model_routing`
- `test_file_upload`
- `test_document_extraction`
- `test_local_embeddings_and_rag`
- `test_mcp_tool_layer` & `test_document_generators`
- `test_output_verifier`
- `test_full_pipeline_integration`

---

## 8. Security & Air-Gap Guarantees

1. **Zero External Sockets:** Outbound socket connections to non-loopback addresses are verified 0.
2. **Path Traversal Protection:** All uploads are sandboxed to `uploads/{task_id}/` and validated with `StorageService.validate_safe_path()`.
3. **Container Isolation:** Code execution uses Docker with `--network none`, memory limits, and read-only volume mounts.
4. **Tamper-Evident Audit Database:** Every prompt, tool invocation, model selection, and verification verdict is permanently recorded in SQLite `audit.db`.
