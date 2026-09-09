import pytest
from rag.embeddings import LocalEmbedder
from rag.retriever import KnowledgeRetriever
from rag.vector_store import VectorStore

def test_rag_embeddings():
    embeds = LocalEmbedder.embed_texts(["Safety threshold pressure", "Operating turbine speed"])
    assert len(embeds) == 2
    assert len(embeds[0]) > 0

def test_rag_search():
    retriever = KnowledgeRetriever()
    results = retriever.search_knowledge("pressure SOP limit", top_k=3)
    assert isinstance(results, list)
    assert len(results) > 0
    assert "relevance_score" in results[0]
    assert "source" in results[0]
