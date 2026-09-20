import os
import numpy as np
from typing import List
from llm.ollama_client import OllamaClient
from backend.config import OLLAMA_EMBED_MODEL

class LocalEmbedder:
    """
    Local Vectorizer for RAG & FAISS indexing.
    - Primary: Ollama nomic-embed-text (0.14B parameter dense model via 127.0.0.1:11434)
    - Air-Gapped Fallback: Fast deterministic semantic hash-vectorizer (dimension 384)
    """
    embedding_method_used = "nomic-embed-text (Ollama)"

    @classmethod
    def get_status(cls) -> dict:
        is_model_up = OllamaClient.is_healthy() and OllamaClient.is_model_available(OLLAMA_EMBED_MODEL)
        if is_model_up:
            return {
                "ready": True,
                "model": OLLAMA_EMBED_MODEL,
                "status": "nomic-embed-text (Ollama Connected ✓)",
                "is_fallback": False
            }
        return {
            "ready": False,
            "model": OLLAMA_EMBED_MODEL,
            "status": "Embedding model: ✗ NOT READY (Using degraded hash fallback)",
            "is_fallback": True
        }

    @classmethod
    def get_backend_info(cls) -> dict:
        is_model_up = OllamaClient.is_healthy() and OllamaClient.is_model_available(OLLAMA_EMBED_MODEL)
        if is_model_up:
            return {
                "backend": "nomic-embed-text",
                "is_fallback": False,
                "display_name": "nomic-embed-text (Ollama)"
            }
        return {
            "backend": "deterministic-hash-384",
            "is_fallback": True,
            "display_name": "deterministic-hash-384 (Offline Fallback)"
        }

    @classmethod
    def get_active_backend(cls) -> str:
        return cls.get_backend_info()["backend"]

    @classmethod
    def embed_texts(cls, texts: List[str]) -> np.ndarray:
        # 1. Try Ollama nomic-embed-text if healthy
        if OllamaClient.is_healthy() and OllamaClient.is_model_available(OLLAMA_EMBED_MODEL):
            ollama_embeds = OllamaClient.embed_texts(texts, model=OLLAMA_EMBED_MODEL)
            if ollama_embeds is not None and len(ollama_embeds) == len(texts):
                cls.embedding_method_used = "nomic-embed-text (Ollama)"
                return ollama_embeds

        # 2. Air-Gapped Fast Deterministic Vectorizer (dimension 384) - 100% Instant Offline
        cls.embedding_method_used = "deterministic-hash-384 (Offline Fallback)"
        import logging
        logger = logging.getLogger("rag_embeddings")
        logger.warning("Local embedding model 'nomic-embed-text' is unavailable in Ollama. Falling back to deterministic-hash-384 vectorizer.")

        vectors = []
        for text in texts:
            vec = np.zeros(384, dtype=np.float32)
            words = text.lower().split()
            for idx, word in enumerate(words):
                h1 = sum(ord(c) for c in word) % 384
                h2 = (sum((i + 1) * ord(c) for i, c in enumerate(word))) % 384
                vec[h1] += 1.0
                vec[h2] += 0.5
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec = vec / norm
            vectors.append(vec)
        return np.array(vectors, dtype=np.float32)

    @classmethod
    def embed_query(cls, query: str) -> np.ndarray:
        return cls.embed_texts([query])[0]

