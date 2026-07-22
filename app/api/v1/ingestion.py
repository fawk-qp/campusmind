from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.api.deps import get_telegram_ingestion_service
from app.services.ingestion import IngestionService

router = APIRouter()


class SyncResponse(BaseModel):
    chat_id: str
    synced_messages: int
    status: str


@router.post("/telegram/sync", response_model=SyncResponse)
async def sync_telegram_chat(
    chat_id: str = Query(..., description="ID или username Telegram чата (@channel или -10012345)"),
    limit: int = Query(100, ge=1, le=1000, description="Количество сообщений для скачивания"),
    ingestion_service: IngestionService = Depends(get_telegram_ingestion_service),
) -> SyncResponse:
    """Запускает синк истории из Telegram чата в нашу базу данных."""
    try:
        synced_count = await ingestion_service.sync_chat_history(chat_id=chat_id, limit=limit)
        return SyncResponse(
            chat_id=chat_id,
            synced_messages=synced_count,
            status="success",
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to sync Telegram chat: {str(e)}"
        )