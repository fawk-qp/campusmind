from datetime import UTC, datetime
from typing import List, Optional
from telethon import TelegramClient

from app.core.config import settings
from app.providers.interfaces import MessageProvider, ProviderMessage

class TelegramProvider(MessageProvider):
    """Реализация MessageProvider для Telegram через Telethon."""

    def __init__(self) -> None:
        if not settings.TELEGRAM_API_ID or not settings.TELEGRAM_API_HASH:
            raise ValueError("TELEGRAM_API_ID and TELEGRAM_API_HASH must be set in .env")

        self.client = TelegramClient(
            settings.TELEGRAM_SESSION_NAME,
            settings.TELEGRAM_API_ID,
            settings.TELEGRAM_API_HASH,
        )

    async def connect(self) -> None:
        if not self.client.is_connected():
            await self.client.connect()

    async def disconnect(self) -> None:
        if self.client.is_connected():
            await self.client.disconnect()  # type: ignore

    async def fetch_history(self, chat_id: str, limit: Optional[int] = None) -> List[ProviderMessage]:
        await self.connect()
        messages: List[ProviderMessage] = []

        # chat_id может быть юзернеймом (@group) или числовым ID
        target_chat = int(chat_id) if chat_id.lstrip("-").isdigit() else chat_id

        # Формируем параметры динамически, чтобы избежать конфликтов типов Pylance
        kwargs = {}
        if limit is not None:
            kwargs["limit"] = limit

        # Если kwargs пустой, Telethon выгрузит всю историю до конца
        async for msg in self.client.iter_messages(target_chat, **kwargs):
            if not msg.text:
                continue  # Игнорируем служебные сообщения и медиа без текста

            sender_id = str(msg.sender_id) if msg.sender_id else "unknown"
            
            # Приводим дату к UTC
            msg_date = msg.date
            if msg_date and msg_date.tzinfo is None:
                msg_date = msg_date.replace(tzinfo=UTC)

            provider_msg = ProviderMessage(
                source_id=str(msg.id),
                chat_source_id=str(chat_id),
                sender_source_id=sender_id,
                content=msg.text,
                created_at=msg_date or datetime.now(UTC),
            )
            messages.append(provider_msg)

        return messages