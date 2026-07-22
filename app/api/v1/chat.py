from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import get_rag_service
from app.services.rag import RAGService

router = APIRouter()


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


@router.post("/ask", response_model=AskResponse)
async def ask_knowledge_base(
    request: AskRequest,
    rag_service: RAGService = Depends(get_rag_service),
) -> AskResponse:
    """Задает вопрос базе знаний (RAG) и возвращает сгенерированный нейросетью ответ."""
    answer = await rag_service.ask_question(request.question)
    return AskResponse(answer=answer)