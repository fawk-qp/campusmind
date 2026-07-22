from dataclasses import dataclass
from typing import List
from app.db.models.domain import Message


@dataclass
class TextChunk:
    chunk_id: str
    text: str
    chat_id: str
    message_ids: List[str]


class TextChunker:
    """Сервис для объединения и нарезки сообщений на смысловые чанки."""

    def __init__(self, max_chunk_size: int = 500, overlap: int = 50) -> None:
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap

    def chunk_messages(self, messages: List[Message]) -> List[TextChunk]:
        """Группирует сообщения в чанки с учетом их авторов и содержания."""
        if not messages:
            return []

        chunks: List[TextChunk] = []
        current_text = ""
        current_msg_ids: List[str] = []
        chat_id = str(messages[0].chat_id)

        for msg in messages:
            formatted_msg = f"Message ID {msg.source_id}: {msg.content}\n"

            if len(current_text) + len(formatted_msg) > self.max_chunk_size and current_text:
                # Фиксируем сформированный чанк
                chunk_id = f"chunk_{chat_id}_{len(chunks)}"
                chunks.append(
                    TextChunk(
                        chunk_id=chunk_id,
                        text=current_text.strip(),
                        chat_id=chat_id,
                        message_ids=list(current_msg_ids),
                    )
                )

                # Оставляем перекрытие (overlap) для сохранения контекста
                overlap_text = current_text[-self.overlap :] if len(current_text) > self.overlap else ""
                current_text = overlap_text + formatted_msg
                current_msg_ids = [str(msg.id)]
            else:
                current_text += formatted_msg
                current_msg_ids.append(str(msg.id))

        if current_text.strip():
            chunk_id = f"chunk_{chat_id}_{len(chunks)}"
            chunks.append(
                TextChunk(
                    chunk_id=chunk_id,
                    text=current_text.strip(),
                    chat_id=chat_id,
                    message_ids=current_msg_ids,
                )
            )

        return chunks