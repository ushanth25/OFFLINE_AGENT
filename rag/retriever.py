from typing import List, Dict, Any
from rag.embeddings import LocalEmbedder
from rag.vector_store import VectorStore
from backend.config import RAG_TOP_K, RAG_SIMILARITY_THRESHOLD

class KnowledgeRetriever:
    def __init__(self):
        self.vector_store = VectorStore()

    def search_knowledge(self, query: str, top_k: int = RAG_TOP_K) -> List[Dict[str, Any]]:
        if not query or not query.strip():
            return []

        if not self.vector_store.chunks:
            try:
                from rag.ingestion import DocumentIngestionPipeline
                DocumentIngestionPipeline().ingest_directory()
                self.vector_store._load_metadata()
            except Exception:
                pass

        query_vec = LocalEmbedder.embed_query(query)
        raw_results = []
        seen = set()
        # Each SOP is indexed as both .pdf and .txt, so drop the second copy of the same passage
        for r in self.vector_store.search(query_vec, top_k=top_k * 2):
            key = " ".join(r.get("text", "").split())[:150]
            if key not in seen:
                seen.add(key)
                raw_results.append(r)

        backend_info = LocalEmbedder.get_backend_info()
        formatted_results = []
        for r in raw_results:
            score = r.get("relevance_score", 0.0)
            formatted_results.append({
                "text": r.get("text", ""),
                "source": r.get("source", "Unknown"),
                "filename": r.get("filename") or r.get("source", "Unknown"),
                "page": r.get("page") or r.get("page_number", 1),
                "relevance_score": round(float(score), 4),
                "document_type": r.get("document_type", "GENERAL"),
                "document_name": r.get("document_name", "Unknown"),
                "page_number": r.get("page_number") or r.get("page", 1),
                "section": r.get("section", "GENERAL"),
                "rule_category": r.get("rule_category", "GENERAL"),
                "content_class": r.get("content_class", "UNKNOWN"),
                "embedding_backend": backend_info["backend"],
                "is_fallback": backend_info["is_fallback"]
            })

        # Prioritize SOP chunks first: Sort by document_type == 'SOP' first, then by score descending
        formatted_results.sort(key=lambda x: (0 if x["document_type"] == "SOP" else 1, -x["relevance_score"]))

        return formatted_results[:top_k]

