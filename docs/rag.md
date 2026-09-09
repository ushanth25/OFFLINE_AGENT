# Local RAG Pipeline & Ingestion

## Pipeline Design

```
PDF / Text Documents ──► PyMuPDF Parser ──► Text Chunker ──► Local Embeddings ──► FAISS Index
                                                                                     │
User Task Prompt ──────► Local Embedder ──────────────────► Similarity Search ──────┘
                                                                 │
                                                                 ▼
                                                    Retrieved Evidence Chunks
```

## Features
- **Page Retention**: Every chunk tracks exact source filename and page number (`inspection_sop.pdf`, Page 4).
- **Local Embeddings**: Runs `sentence-transformers/all-MiniLM-L6-v2` locally (dimension 384).
- **FAISS Indexing**: Local vector search using inner product cosine similarity.
- **Evidence Safeguard**: If no evidence is found in RAG context, returns: *"Insufficient evidence in the local knowledge base."*
