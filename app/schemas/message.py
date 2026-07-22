import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class MessageBase(BaseModel):
    source_id: str
    content: str
    source_created_at: datetime


class MessageCreate(MessageBase):
    chat_id: uuid.UUID
    sender_id: uuid.UUID


class MessageRead(MessageBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    chat_id: uuid.UUID
    sender_id: uuid.UUID
    created_at: datetime