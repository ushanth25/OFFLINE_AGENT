from fastapi import APIRouter
from backend.models import RAGSearchRequest, RAGSearchResponse, RAGSource
from tools.knowledge_tools import KnowledgeTools

router = APIRouter()

@router.post("/rag/search", response_model=RAGSearchResponse)
def search_rag(req: RAGSearchRequest):
    raw_results = KnowledgeTools.search_knowledge(req.query, top_k=req.top_k)
    formatted = [
        RAGSource(
            filename=r.get("source", r.get("filename", "SOP")),
            page=r.get("page", 1),
            relevance_score=r.get("relevance_score", 0.0),
            snippet=r.get("text", "")[:200]
        )
        for r in raw_results
    ]
    return RAGSearchResponse(query=req.query, results=formatted)
