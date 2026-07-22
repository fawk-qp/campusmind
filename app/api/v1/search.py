import uuid
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.api.deps import get_rag_service
from app.services.rag import RAGService

router = APIRouter()

class IndexResponse(BaseModel):
    chat_id: str
    indexed_chunks: int
    status: str

class SearchResponse(BaseModel):
    query: str
    results: List[Dict[str, Any]]

class AskResponse(BaseModel):
    question: str
    answer: str

@router.post("/index/{chat_id}", response_model=IndexResponse)
async def index_chat(
    chat_id: uuid.UUID,
    rag_service: RAGService = Depends(get_rag_service),
) -> IndexResponse:
    """Запускает проиндексирование чата из PostgreSQL в векторную базу данных."""
    try:
        indexed_count = await rag_service.index_chat_history(chat_id)
        return IndexResponse(
            chat_id=str(chat_id),
            indexed_chunks=indexed_count,
            status="success",
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to index chat: {str(e)}"
        )

@router.get("/query", response_model=SearchResponse)
async def search_knowledge_base(
    q: str = Query(..., description="Текстовый вопрос к базе знаний"),
    limit: int = Query(3, ge=1, le=10),
    rag_service: RAGService = Depends(get_rag_service),
) -> SearchResponse:
    """Выполняет семантический векторный поиск по базе знаний."""
    results = await rag_service.search_relevant_context(query=q, limit=limit)
    return SearchResponse(query=q, results=results)

@router.post("/ask", response_model=AskResponse)
async def ask_ai_question(
    question: str = Query(..., description="Вопрос пользователя"),
    rag_service: RAGService = Depends(get_rag_service),
) -> AskResponse:
    """Задает вопрос ИИ, используя контекст из чата (RAG)."""
    try:
        answer = await rag_service.ask_question(question)
        return AskResponse(question=question, answer=answer)
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to generate answer: {str(e)}"
        )