# Offline Architecture & Proof

## Sovereign Guarantee
- **No Remote AI APIs**: Zero OpenAI, Gemini, Claude, or Hugging Face cloud calls.
- **No Cloud Vector DB**: FAISS vector store operates strictly on local disk (`knowledge_base/index/`).
- **No Remote OCR**: OCR runs locally via EasyOCR / PyMuPDF.

## Real-Time Network Monitor
The system provides a real-time monitor via `GET /offline/status`:

```json
{
  "backend": "LOCAL ✓",
  "llm": "LOCAL ✓",
  "embeddings": "LOCAL ✓",
  "vector_db": "LOCAL ✓",
  "ocr": "LOCAL ✓",
  "agents": "LOCAL ✓",
  "external_api_calls": 0,
  "internet": "DISCONNECTED"
}
```

The system verifies active socket connectivity dynamically to prove 100% offline capability.
