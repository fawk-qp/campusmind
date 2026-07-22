from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.api.deps import get_telegram_ingestion_service, get_chat_repository
from app.services.ingestion import IngestionService
from app.repositories.chat import ChatRepository

router = APIRouter()

class SyncResponse(BaseModel):
    chat_id: str             # Внешний ID (@channel)
    internal_chat_uuid: str  # Наш внутренний UUID из БД
    synced_messages: int
    status: str

@router.post("/telegram/sync", response_model=SyncResponse)
async def sync_telegram_chat(
    chat_id: str = Query(..., description="ID или username Telegram чата (@channel)"),
    limit: Optional[int] = Query(None, description="Количество сообщений. Если не указано — выгрузит всю историю."),
    ingestion_service: IngestionService = Depends(get_telegram_ingestion_service),
    chat_repo: ChatRepository = Depends(get_chat_repository),
) -> SyncResponse:
    """Запускает синк истории из Telegram чата в нашу базу данных."""
    try:
        synced_count = await ingestion_service.sync_chat_history(chat_id=chat_id, limit=limit)
        
        # Достаем созданный чат из БД, чтобы вернуть его внутренний UUID
        db_chat = await chat_repo.get_by_source("telegram", str(chat_id))
        uuid_str = str(db_chat.id) if db_chat else "not_found"

        return SyncResponse(
            chat_id=chat_id,
            internal_chat_uuid=uuid_str,
            synced_messages=synced_count,
            status="success",
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to sync Telegram chat: {str(e)}"
        )