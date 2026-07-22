import uuid
from datetime import datetime
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from app.api.deps import get_category_repository
from app.repositories.category import CategoryRepository

router = APIRouter(prefix="/categories", tags=["Categories"])


class CategoryResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None

    model_config = ConfigDict(from_attributes=True)


class MessageInFolderResponse(BaseModel):
    id: uuid.UUID
    content: str
    summary: str | None
    source_created_at: datetime

    model_config = ConfigDict(from_attributes=True)
@router.post("/sync")
async def trigger_sync(
    # Здесь можно передать сервис ингестии через Depends
):
    """Принудительный запуск скачивания и AI-анализа новых сообщений."""
    # Пример вызова твоей службы:
    # count = await ingestion_service.sync_chat_history("твои_чаты")
    return {"status": "success", "message": "Синхронизация завершена"}

@router.get("", response_model=list[CategoryResponse])
async def get_categories(
    category_repo: CategoryRepository = Depends(get_category_repository),
) -> list[CategoryResponse]:
    """Возвращает список всех папок, сформированных нейросетью."""
    categories = await category_repo.get_all()
    return [CategoryResponse.model_validate(c) for c in categories]


@router.get("/{category_id}/messages", response_model=list[MessageInFolderResponse])
async def get_category_messages(
    category_id: uuid.UUID,
    category_repo: CategoryRepository = Depends(get_category_repository),
) -> list[MessageInFolderResponse]:
    """Возвращает список полезных сообщений внутри выбранной папки."""
    messages = await category_repo.get_messages_by_category(category_id)
    return [MessageInFolderResponse.model_validate(m) for m in messages]