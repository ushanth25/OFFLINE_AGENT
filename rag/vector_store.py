import os
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from backend.config import INDEX_DIR

class VectorStore:
    def __init__(self, index_dir: Path = INDEX_DIR):
        self.index_dir = index_dir
        self.index_file = self.index_dir / "faiss.index"
        self.metadata_file = self.index_dir / "metadata.json"
        self.chunks: List[Dict[str, Any]] = []
        self.index = None
        self._load_metadata()

    def _load_metadata(self):
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, "r", encoding="utf-8") as f:
                    self.chunks = json.load(f)
            except Exception:
                self.chunks = []

    def _save_metadata(self):
        self.index_dir.mkdir(parents=True, exist_ok=True)
        with open(self.metadata_file, "w", encoding="utf-8") as f:
            json.dump(self.chunks, f, indent=2)

    def rebuild(self, chunks: List[Dict[str, Any]], embeddings: np.ndarray):
        """
        Rebuilds the entire index and metadata from scratch.
        """
        self.chunks = list(chunks)
        self._save_metadata()

        try:
            import faiss
            dimension = embeddings.shape[1]
            self.index = faiss.IndexFlatIP(dimension)
            embed_copy = np.array(embeddings, dtype=np.float32, copy=True)
            faiss.normalize_L2(embed_copy)
            self.index.add(embed_copy)
            faiss.write_index(self.index, str(self.index_file))
        except Exception:
            pass

    def add_chunks(self, chunks: List[Dict[str, Any]], embeddings: np.ndarray):
        self.chunks.extend(chunks)
        self._save_metadata()

        try:
            import faiss
            dimension = embeddings.shape[1]
            if self.index is None:
                if self.index_file.exists():
                    self.index = faiss.read_index(str(self.index_file))
                else:
                    self.index = faiss.IndexFlatIP(dimension)

            embed_copy = np.array(embeddings, dtype=np.float32, copy=True)
            faiss.normalize_L2(embed_copy)
            self.index.add(embed_copy)
            faiss.write_index(self.index, str(self.index_file))
        except Exception:
            pass

    def search(self, query_vector: np.ndarray, top_k: int = 5) -> List[Dict[str, Any]]:
        if not self.chunks:
            return []

        results = []
        try:
            import faiss
            if self.index is None and self.index_file.exists():
                self.index = faiss.read_index(str(self.index_file))

            if self.index is not None and self.index.ntotal == len(self.chunks):
                q_vec = np.array([query_vector], dtype=np.float32, copy=True)
                faiss.normalize_L2(q_vec)
                k_search = min(top_k, len(self.chunks))
                scores, indices = self.index.search(q_vec, k_search)
                for score, idx in zip(scores[0], indices[0]):
                    if 0 <= idx < len(self.chunks):
                        chunk = dict(self.chunks[idx])
                        chunk["relevance_score"] = float(score)
                        results.append(chunk)
                return results
        except Exception:
            pass

        # Fallback exact cosine similarity with LocalEmbedder
        from rag.embeddings import LocalEmbedder
        chunk_texts = [c["text"] for c in self.chunks]
        c_embeds = LocalEmbedder.embed_texts(chunk_texts)
        
        q_norm = query_vector / (np.linalg.norm(query_vector) + 1e-10)
        c_norms = np.linalg.norm(c_embeds, axis=1, keepdims=True) + 1e-10
        c_embeds_norm = c_embeds / c_norms
        sims = np.dot(c_embeds_norm, q_norm)

        top_indices = np.argsort(sims)[::-1][:top_k]
        for idx in top_indices:
            chunk = dict(self.chunks[idx])
            chunk["relevance_score"] = float(sims[idx])
            results.append(chunk)
        return results
