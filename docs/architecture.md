# System Architecture

The Sovereign On-Premise Agentic AI Workbench follows a layered, modular micro-architecture:

```
                      [ User Interface ]
                             │
                             ▼
                    [ FastAPI Router ]
                             │
            ┌────────────────┴────────────────┐
            ▼                                 ▼
    [ Task Router ]                   [ Offline Monitor ]
            │                                 │
     ┌──────┴──────┐                          ▼
     ▼             ▼                 [ Socket Check: 0 External ]
Document Agent  Vision Agent
     │             │
     └──────┬──────┘
            ▼
     [ Agent Planner ]
            │
            ▼
 ┌─────────────────────┐
 │ Execution Steps     │
 ├─────────────────────┤
 │ 1. Read Document    │
 │ 2. Extract / OCR    │
 │ 3. RAG Search       │ ──► [ FAISS Index & Embeddings ]
 │ 4. LLM Synthesis    │ ──► [ Local Qwen2.5 Model ]
 │ 5. DOCX Generation  │ ──► [ python-docx ]
 │ 6. Verification     │ ──► [ Output Verifier ]
 └──────────┬──────────┘
            │
            ▼
    [ SQLite Audit DB ] ──► [ GET /logs/{task_id} ]
```

## Security & Path Isolation
- All uploads are stored inside `uploads/{task_id}/`.
- Paths are validated using `StorageService.validate_safe_path()` to ensure zero path traversal (`../../` or system directory access).
- Outputs are strictly restricted to `outputs/`.
